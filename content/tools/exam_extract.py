"""Extract question drafts from a real exam file (text-layer PDF / DOCX / TXT).

This is the step between "file downloaded from a channel" and "algorithm spec":
nothing is invented, every field is either read from the paper or left empty for
a human to fill.

It produces `<stem>.draft.json`:

    {"file": "...", "subject_guess": "fizika", "grade_guess": 11,
     "questions": [{"id": 1, "question": "...", "options": [...],
                    "direction_guess": "CALCULATION", "answer": null}]}

Questions whose options could not be parsed are kept with `"needs_review": true`
instead of being dropped, so the gap is visible.

Usage:
    python content/tools/exam_extract.py path/to/exam.pdf
    python content/tools/exam_extract.py content/exams/_inbox --recursive
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

SUBJECT_KEYWORDS = {
    "fizika": ("fizika", "tezlik", "kuch", "bosim", "zaryad", "kuchlanish", "molekula", "foton"),
    "matematika": ("matematika", "tenglama", "funksiya", "kasr", "yuzi", "hajmi", "vektor",
                   "logarifm", "algebra", "geometriya", "integral", "hosila"),
    "kimyo": ("kimyo", "ximiya", "modda", "reaksiya", "mol", "oksid", "kislota", "tuz", "eritma"),
    "biologiya": ("biologiya", "hujayra", "organizm", "o'simlik", "hayvon", "gen", "ferment"),
    "ona-tili": ("ona tili", "ona-tili", "gap", "so'z", "bo'g'in", "fe'l", "ega", "kesim"),
    "tarix": ("tarix", "sanalar", "davlat", "urush", "hukmdor", "asr", "davlati"),
    "geografiya": ("geografiya", "iqlim", "materik", "okean", "daryo", "koordinata", "mintaqa"),
    "informatika": ("informatika", "algoritm", "dastur", "bayt", "protsessor", "tarmoq", "fayl"),
    "ingliz-tili": ("ingliz", "english", "choose", "complete", "passive", "tense", "underline"),
    "fransuz-tili": ("fransuz", "français", "francais", "grammaire", "conjugaison",
                     "verbe", "lexique", "texte", "exercice"),
    "nemis-tili": ("nemis", "deutsch", "aufgabe", "wählen", "grammatik"),
    "rus-tili": ("rus tili", "ruscha", "русск", "задание", "выберите", "предложение"),
}

NUMBERED = re.compile(r"(?m)^\s*(\d{1,2})[.)]\s+")
NUMBERED_DOT = re.compile(r"(?m)^\s*(\d{1,2})\.\s+")
OPTION = re.compile(r"(?m)^\s*([A-DА-В])\s*[).]\s*(.+?)\s*$")
INLINE_OPTION = re.compile(r"([A-DА-В])\s*[).]\s*(.+?)(?=\s+[A-DА-В]\s*[).]|$)", re.S)
GRADE = re.compile(r"(\d{1,2})\s*-?\s*sinf")


def _parse_block(block: str) -> tuple[str, list[str]]:
    """Stem and option texts; handles one-per-line and `A) .. B) .. C) ..` layouts."""
    line_options = list(OPTION.finditer(block))
    if len(line_options) >= 2:
        stem = block[:line_options[0].start()]
        return " ".join(stem.split()), [" ".join(m.group(2).split()) for m in line_options]
    first = INLINE_OPTION.search(block)
    if first is None:
        return " ".join(block.split()), []
    stem = block[:first.start()]
    options = [" ".join(match.group(2).split())
               for match in INLINE_OPTION.finditer(block[first.start():])]
    return " ".join(stem.split()), options


def extract_questions(text: str, *, allow_paren: bool = True) -> list[dict]:
    """Split a paper into questions.

    `allow_paren=False` accepts only `12.` numbering: DTM papers use `1)` for
    inline answer lists inside a question, which would otherwise become bogus items.
    """
    pattern = NUMBERED if allow_paren else NUMBERED_DOT
    marks = list(pattern.finditer(text))
    questions: list[dict] = []
    for index, mark in enumerate(marks):
        stop = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        block = text[mark.end():stop].strip()
        if len(block) < 20:
            continue
        stem, options = _parse_block(block)
        questions.append({
            "id": int(mark.group(1)),
            "question": stem[:400],
            "options": options,
            "answer": None,
            "needs_review": len(options) not in (4, 5),
        })
    return questions


def guess_subject(filename: str, text: str) -> str:
    """Subject from the file name first (weighted), then from the first pages.

    A file called "Fransuz tili DTM 2022.pdf" is French even when the body is
    mostly Uzbek instructions; counting body words alone used to answer "ona-tili".
    """
    name = filename.lower()
    body = text[:4000].lower()
    from_name = {subject: sum(name.count(word) for word in words)
                 for subject, words in SUBJECT_KEYWORDS.items()}
    best_from_name = max(from_name, key=lambda subject: from_name[subject])
    if from_name[best_from_name]:
        return best_from_name
    scored = {subject: sum(body.count(word) for word in words)
              for subject, words in SUBJECT_KEYWORDS.items()}
    best = max(scored, key=lambda subject: scored[subject])
    return best if scored[best] else ""


def guess_grade(filename: str, text: str) -> int | None:
    match = GRADE.search(filename) or GRADE.search(text[:2000])
    if match:
        grade = int(match.group(1))
        if 1 <= grade <= 11:
            return grade
    return None


NUMBER_IN_TEXT = re.compile(r"\d")
UNIT_HINT = re.compile(r"(m/s|km/h|km/s|kg\b|N\b|J\b|W\b|V\b|A\b|Ω|Om\b|Pa\b|kPa|Hz|mol\b|μm|sm\b|m³|%|°)")


def guess_direction(question: str) -> str:
    lowered = question.lower()
    if any(word in lowered for word in ("qaysilari", "qaysi fikrlar", "to'g'ri javoblarni")):
        return "MULTI_SELECT"
    if any(word in lowered for word in ("grafik", "diagramma")):
        return "GRAPH"
    if any(word in lowered for word in ("rasmda", "sxemada", "chizmada")):
        return "DIAGRAM"
    if any(word in lowered for word in ("ifodasini", "formulani", "qonuniyatni ko'rsating")):
        return "FORMULA_SELECT"
    if any(word in lowered for word in ("necha marta", "qancha farq", "qaysi biri katta")):
        return "COMPARISON"
    if (NUMBER_IN_TEXT.search(question) and UNIT_HINT.search(question)) or any(
            word in lowered for word in ("toping", "hisoblang", "aniqlang", "necha", "qancha")):
        return "CALCULATION"
    return "CONCEPT"


def read_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import fitz

        try:
            with fitz.open(path) as doc:
                return "\n".join(page.get_text() for page in doc)
        except Exception as exc:  # damaged/encrypted PDF must not stop the whole batch
            raise ValueError(f"{path.name}: PDF o'qilmadi ({type(exc).__name__}: {exc})") from exc
    if suffix == ".docx":
        import docx

        try:
            return "\n".join(paragraph.text for paragraph in docx.Document(str(path)).paragraphs)
        except Exception as exc:
            raise ValueError(f"{path.name}: DOCX o'qilmadi ({type(exc).__name__})") from exc
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"{path.name}: qo'llab-quvvatlanmaydigan format")


def extract_file(path: Path) -> dict:
    text = read_text(path)
    questions = extract_questions(text)
    return {
        "file": path.name,
        "subject_guess": guess_subject(path.name, text),
        "grade_guess": guess_grade(path.name, text),
        "text_layer": len(text.strip()) >= 200,
        "questions": questions,
        "needs_review": sum(1 for row in questions if row["needs_review"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="file or folder")
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--out", default="", help="output folder (default: next to the file)")
    parser.add_argument("--summary", default="",
                        help="jamlanma hisobotni shu JSON faylga yozish")
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        parser.error(f"topilmadi: {root}")
    files = [root] if root.is_file() else sorted(
        path for path in root.rglob("*") if path.suffix.lower() in (".pdf", ".docx", ".txt"))
    if root.is_dir() and not args.recursive:
        files = sorted(path for path in root.glob("*") if path.suffix.lower() in (".pdf", ".docx", ".txt"))
    total = 0
    summary: list[dict] = []
    for path in files:
        try:
            draft = extract_file(path)
        except Exception as exc:  # one bad file must not abort 400 others
            print(f"SKIP {path.name}: {exc}")
            summary.append({"file": path.name, "skipped": str(exc)})
            continue
        summary.append({
            "file": path.name,
            "questions": len(draft["questions"]),
            "needs_review": draft["needs_review"],
            "text_layer": draft["text_layer"],
            "subject_guess": draft["subject_guess"],
            "grade_guess": draft["grade_guess"],
            "draft": f"{path.stem}.draft.json",
        })
        target_dir = Path(args.out) if args.out else path.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{path.stem}.draft.json"
        target.write_text(json.dumps(draft, ensure_ascii=False, indent=1), encoding="utf-8")
        total += len(draft["questions"])
        if not draft["text_layer"]:
            print(f"{path.name}: matn qatlami yo'q (skaner) -> OCR kerak, {target.name}")
            continue
        print(f"{path.name}: {len(draft['questions'])} savol, "
              f"review={draft['needs_review']}, fan={draft['subject_guess']}, "
              f"sinf={draft['grade_guess']} -> {target.name}")
    print(f"JAMI: {total} savol")
    if args.summary:
        from collections import Counter

        subjects = Counter(row.get("subject_guess") or "-" for row in summary if "questions" in row)
        payload = {
            "files": len(summary),
            "with_questions": sum(1 for row in summary if row.get("questions")),
            "without_text_layer": sum(1 for row in summary
                                      if row.get("text_layer") is False),
            "questions": total,
            "needs_review": sum(row.get("needs_review", 0) for row in summary),
            "subjects": dict(subjects.most_common()),
            "files_detail": summary,
        }
        Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary).write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
        print(f"hisobot: {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
