"""Ingest official DTM variant PDFs: subject, variant, 30 questions, source map.

The 2019 DTM variants have a stable shape:

    <Fan nomi>
    <variant raqami>
    TEST VARIANTI RAQAMI: <variant>
    ...
    1. savol matni
    A) ... B) ... C) ... D) ...
    ...
    <Fan nomi>
    <variant>
    Test varianti “Test topshiriqlari to'plami 2019” asosida shakllantirilgan:
    1 – 41-bet 11        # savol -> to'plamdagi bet va savol raqami
    ...

No answer letters are printed, so an `answer` is never invented: the field stays
null and the question is marked `answer_missing`. What the file *does* prove —
subject, variant, options, and the collection page/number — is recorded.

Usage:
    python content/tools/dtm_ingest.py "path/to/pdf/folder" --out content/exams/dtm-2019
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from exam_extract import (  # noqa: E402
    extract_questions, guess_direction, guess_grade, guess_subject,
)

VARIANT = re.compile(r"TEST VARIANTI RAQAMI:\s*(\d+)")
SOURCE_ROW = re.compile(r"(?m)^\s*(\d{1,2})\s*[–-]\s*(\d+)\s*-bet\s+(\d+)\s*$")
INSTRUCTION = ("ushbu test varianti", "sizga omad", "javoblar varaqasiga",
               "test varianti raqamini")
SUBJECT_ALIASES = {
    "ona tili va adabiyot": "ona-tili",
    "ona tili": "ona-tili",
    "matematika": "matematika",
    "fizika": "fizika",
    "kimyo": "kimyo",
    "biologiya": "biologiya",
    "tarix": "tarix",
    "geografiya": "geografiya",
    "informatika": "informatika",
    "ingliz tili": "ingliz-tili",
    "rus tili": "rus-tili",
    "nemis tili": "nemis-tili",
    "fransuz tili": "fransuz-tili",
    "huquq": "huquq",
    "iqtisod": "iqtisod",
}

# Keyword -> topic, checked in order (first match wins). Coarse on purpose: the
# goal is a defensible bucket per question, not a second textbook taxonomy.
TOPIC_RULES: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "fizika": (
        ("gidrostatika", ("suyuqlik", "arximed", "shar bo'lagi", "ustun", "idish")),
        ("elektr", ("zaryad", "kuchlanish", "qarshilik", "tok ", "kondensator", "elektr")),
        ("magnit", ("magnit", "induksiya", "lorens", "amper")),
        ("optika", ("yorug", "linza", "foton", "fotoeffekt", "nur")),
        ("atom", ("atom", "yadro", "radioaktiv", "izotop")),
        ("molekulyar", ("gaz", "temperatur", "issiqlik", "molekula", "izotermik", "bug")),
        ("tebranish", ("tebranish", "chastota", "tovush", "to'lqin", "kontur")),
        ("mexanika", ("tezlik", "kuch", "massa", "tezlanish", "ishqalanish", "energiya")),
    ),
    "matematika": (
        ("geometriya", ("uchburchak", "aylana", "burchak", "yuzi", "hajmi", "vektor", "koordinata")),
        ("kombinatorika", ("ehtimollik", "kombinatsiya", "o'rinlashtirish", "tanlash")),
        ("algebra", ("tenglama", "funksiya", "logarifm", "progressiya", "ildiz", "tengsizlik")),
        ("sonlar", ("kasr", "foiz", "bo'lin", "qoldiq", "tub son", "natural")),
        ("masala", ("masofa", "tezlik", "ish ", "narx", "chegirma")),
    ),
    "kimyo": (
        ("organik", ("uglevodorod", "spirt", "kislota", "efir", "benzol")),
        ("elektroliz", ("elektroliz", "oksidlanish", "qaytarilish", "ion")),
        ("eritma", ("eritma", "konsentratsiya", "molyar", "massa ulushi")),
        ("reaksiya", ("reaksiya", "tenglama", "muvozanat", "katalizator")),
        ("tuzilish", ("atom", "molekula", "valentlik", "element", "davriy")),
    ),
    "biologiya": (
        ("genetika", ("gen", "irsiyat", "xromosoma", "duragay")),
        ("odam", ("odam", "organ", "qon", "nafas", "hujayra")),
        ("o'simlik", ("o'simlik", "barg", "ildiz", "fotosintez")),
        ("hayvon", ("hayvon", "baliq", "qush", "hasharot")),
        ("ekologiya", ("ekologiya", "biotsenoz", "populyatsiya", "zanjir")),
    ),
    "ona-tili": (
        ("adabiyot", ("asar", "shoir", "yozuvchi", "doston", "qissa", "she'r")),
        ("sintaksis", ("gap", "ega", "kesim", "undalma", "qo'shma")),
        ("morfologiya", ("fe'l", "ot ", "sifat", "ravish", "qo'shimcha", "nisbat")),
        ("imlo", ("imlo", "yoziladi", "harf", "tinish")),
        ("fonetika", ("tovush", "bo'g'in", "unli", "undosh")),
    ),
    "tarix": (
        ("mustaqillik", ("mustaqillik", "konstitutsiya", "prezident")),
        ("yangi", ("ikkinchi jahon", "sovet", "1917", "xIX", "xX")),
        ("o'rta_asrlar", ("temur", "buxoro", "xivа", "xonlik", "asr")),
        ("qadimgi", ("qadimgi", "baqtriya", "sug'd", "topa")),
        ("shaxslar", ("hukmdor", "sarkarda", "alloma", "shoir")),
    ),
    "geografiya": (
        ("iqlim", ("iqlim", "harorat", "yog'in", "shamol")),
        ("suv", ("daryo", "ko'l", "okean", "dengiz", "suv")),
        ("aholi", ("aholi", "populyatsiya", "migratsiya", "shahar")),
        ("xo'jalik", ("sanoat", "qishloq xo'jaligi", "transport", "eksport")),
        ("relyef", ("relyef", "tog'", "tekislik", "materik")),
    ),
    "informatika": (
        ("algoritm", ("algoritm", "sikl", "shart", "blok-sxema")),
        ("tarmoq", ("tarmoq", "internet", "protokol", "ip")),
        ("dasturlash", ("dastur", "operator", "massiv", "funksiya")),
        ("tizim", ("protsessor", "xotira", "bayt", "fayl", "operatsion")),
    ),
    "ingliz-tili": (
        ("grammar", ("tense", "passive", "choose", "complete", "verb")),
        ("vocabulary", ("word", "means", "synonym", "opposite")),
        ("reading", ("text", "passage", "according", "paragraph")),
    ),
}
TOPIC_RULES["nemis-tili"] = TOPIC_RULES["ingliz-tili"]
TOPIC_RULES["fransuz-tili"] = TOPIC_RULES["ingliz-tili"]


def classify_topic(subject: str, question: str) -> str:
    lowered = question.lower()
    for topic, keywords in TOPIC_RULES.get(subject, ()):
        if any(keyword in lowered for keyword in keywords):
            return topic
    return "boshqa"



def read_pages(path: Path) -> list[str]:
    import fitz

    with fitz.open(path) as doc:
        return [page.get_text() for page in doc]


def detect_subject(pages: list[str], filename: str) -> tuple[str, str]:
    """(subject code, printed title) from the header line of the paper."""
    for text in pages[:1]:
        for line in text.splitlines()[:6]:
            cleaned = " ".join(line.split())
            alias = SUBJECT_ALIASES.get(cleaned.lower())
            if alias:
                return alias, cleaned
    guessed = guess_subject(filename, pages[0] if pages else "")
    return guessed, ""


def _clean_paper(text: str, noise: set[str]) -> str:
    """Drop page furniture (watermarks, digit grids, repeated headers)."""
    kept: list[str] = []
    for line in text.splitlines():
        stripped = " ".join(line.split())
        if not stripped:
            continue
        lowered = stripped.lower()
        if any(marker in lowered for marker in INSTRUCTION):
            continue
        if "davlat test markazi" in lowered:
            continue
        if stripped in noise:
            continue
        if re.fullmatch(r"[\d\s]+", stripped):
            continue
        if re.fullmatch(r"\d{5,7}\s*\d?", stripped):
            continue
        kept.append(line)
    return "\n".join(kept)


def parse_variant(path: Path) -> dict:
    pages = read_pages(path)
    full = "\n".join(pages)
    variant_match = VARIANT.search(full)
    subject, title = detect_subject(pages, path.name)
    source_rows = {int(match.group(1)): {"page": int(match.group(2)),
                                         "number": int(match.group(3))}
                   for match in SOURCE_ROW.finditer(full)}
    noise = {title, str(variant_match.group(1)) if variant_match else ""}
    body = _clean_paper("\n".join(pages), {item for item in noise if item})
    # A DTM variant is the graduation-year paper unless the file says otherwise.
    grade = guess_grade(path.name, full) or 11
    questions = []
    for row in extract_questions(body, allow_paren=False):
        row["subject"] = subject
        row["grade"] = grade
        row["topic"] = classify_topic(subject, row["question"])
        row["direction"] = guess_direction(row["question"])
        row["answer"] = None
        row["answer_missing"] = True
        row["source"] = source_rows.get(row["id"])
        questions.append(row)
    return {
        "file": path.name,
        "subject": subject,
        "subject_title": title,
        "variant": int(variant_match.group(1)) if variant_match else None,
        "grade": grade,
        "questions": questions,
        "questions_count": len(questions),
        "with_source_map": len(source_rows),
        "answered": 0,
    }


def _write_report(path: Path, report: dict) -> None:
    """Markdown analysis: what the real corpus is made of, and how it maps to us."""
    coverage = {
        "matematika": "30 native + 3 ko'p bosqichli",
        "fizika": "29 native + 9 imtihon oilasi",
        "kimyo": "22 native",
        "biologiya": "20 native",
        "geografiya": "20 native",
        "ona-tili": "yo'q (faqat topics/matching)",
        "tarix": "yo'q — tarix arxivi tegilmagan",
        "ingliz-tili": "yo'q (faqat topics/matching)",
        "nemis-tili": "yo'q (faqat topics/matching)",
        "fransuz-tili": "yo'q (faqat topics/matching)",
    }
    lines = [
        "# DTM 2019 variantlari — tuzilish tahlili",
        "",
        f"Manba: **{report['files']} PDF**, **{report['questions']} savol** "
        f"({report['four_options']} tasi 4 variantli, {report['with_source_map']} tasida "
        "to'plam sahifasi ko'rsatilgan).",
        "",
        "## Fanlar kesimi",
        "",
        "| fan | savol | variant | yo'nalishlar | eng katta mavzular |",
        "|---|---|---|---|---|",
    ]
    for subject, stats in report["analysis"].items():
        dirs = ", ".join(f"{name}:{count}" for name, count in stats["directions"].items())
        tops = ", ".join(f"{name}:{count}" for name, count in list(stats["topics"].items())[:3])
        lines.append(f"| {subject} | {stats['questions']} | {stats['variants']} | {dirs} | {tops} |")
    lines += [
        "",
        "## Testlar qanday tuzilgan (algoritm asosi)",
        "",
        "- **CALCULATION** — qiymat beriladi, formula tanlanadi, javob hisoblanadi. "
        "Buni formula oilasi bilan cheksiz variantga aylantirish mumkin.",
        "- **CONCEPT** — ta'rif/qoida bilimi (matn, termin, qonun). Cloze/topic qatlami "
        "bilan qoplanadi, lekin savol matni o'zbekcha bo'lishi shart.",
        "- **DIAGRAM / GRAPH** — rasm, sxema yoki grafik talab qiladi; matn shabloni "
        "buni to'liq qoplamaydi, rasm generatori kerak.",
        "- **FORMULA_SELECT / MULTI_SELECT / COMPARISON** — formula tanlash, bir nechta "
        "to'g'ri javob, taqqoslash; alohida shablon talab qiladi.",
        "",
        "## Bizning bank bilan qamrov",
        "",
        "| fan | real savollar | bizning algoritmlar | holat |",
        "|---|---|---|---|",
    ]
    for subject, stats in report["analysis"].items():
        ours = coverage.get(subject, "yo'q")
        lines.append(f"| {subject} | {stats['questions']} | {ours} | "
                     f"{'qisman' if 'native' in ours else 'bo\'shliq'} |")
    lines += [
        "",
        "## Cheklovlar (halol ro'yxat)",
        "",
        "- PDFlarda **javob kaliti chop etilmagan**: `answer = null`. Javoblar o'ylab "
        "topilmaydi; kalit alohida manbadan yoki mustaqil yechimdan olinadi.",
        "- `topic` — kalit so'z qoidasi bo'yicha taxmin (`boshqa` ulushi qoladi).",
        "- `direction` — savol matnidagi belgilar bo'yicha taxmin.",
        "- Mualliflik huquqi: DTM materiallaridan foydalanish huquqini foydalanuvchi tekshiradi.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(folder: Path, out_dir: Path) -> dict:
    files = sorted(folder.glob("*.pdf"))
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = Counter()
    by_subject: dict[str, int] = {}
    variants = []
    collected: dict[str, list[dict]] = {}
    for path in files:
        variant = parse_variant(path)
        subject = variant["subject"] or "unknown"
        target = out_dir / subject / f"{path.stem}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(variant, ensure_ascii=False, indent=1), encoding="utf-8")
        summary["files"] += 1
        summary["questions"] += variant["questions_count"]
        summary["with_source_map"] += variant["with_source_map"]
        summary["four_options"] += sum(1 for row in variant["questions"]
                                      if len(row["options"]) == 4)
        by_subject[subject] = by_subject.get(subject, 0) + variant["questions_count"]
        for row in variant["questions"]:
            collected.setdefault(subject, []).append(
                {**row, "variant": variant["variant"], "file": path.name})
        variants.append({"file": path.name, "subject": subject,
                         "variant": variant["variant"],
                         "questions": variant["questions_count"]})

    analysis: dict[str, dict] = {}
    for subject, rows in sorted(collected.items()):
        topics = Counter(row["topic"] for row in rows)
        directions = Counter(row["direction"] for row in rows)
        analysis[subject] = {
            "questions": len(rows),
            "variants": len({row["variant"] for row in rows}),
            "topics": dict(sorted(topics.items(), key=lambda item: -item[1])),
            "directions": dict(sorted(directions.items(), key=lambda item: -item[1])),
            "with_source": sum(1 for row in rows if row.get("source")),
            "four_options": sum(1 for row in rows if len(row["options"]) == 4),
        }
        for topic in topics:
            subset = [row for row in rows if row["topic"] == topic]
            _write_group(out_dir / subject / "by-topic" / f"{topic}.json", subject,
                         "topic", topic, subset)
        for direction in directions:
            subset = [row for row in rows if row["direction"] == direction]
            _write_group(out_dir / subject / "by-direction" / f"{direction}.json", subject,
                         "direction", direction, subset)

    report = {"files": summary["files"], "questions": summary["questions"],
              "with_source_map": summary["with_source_map"],
              "four_options": summary["four_options"],
              "by_subject": dict(sorted(by_subject.items(), key=lambda item: -item[1])),
              "variants": variants, "analysis": analysis}
    (out_dir / "index.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    _write_report(out_dir / "ANALYSIS.md", report)
    return report


def _write_group(path: Path, subject: str, kind: str, value: str,
                 rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"subject": subject, kind: value, "count": len(rows),
                                "questions": rows}, ensure_ascii=False, indent=1),
                    encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", help="PDF papkasi")
    parser.add_argument("--out", default="content/exams/dtm-2019")
    args = parser.parse_args(argv)
    folder = Path(args.folder)
    if not folder.is_dir():
        parser.error(f"papka topilmadi: {folder}")
    report = run(folder, Path(args.out))
    print(json.dumps({key: report[key] for key in ("files", "questions", "with_source_map",
                                                   "four_options", "by_subject")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
