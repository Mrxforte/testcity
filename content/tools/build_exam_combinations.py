"""Emit the "20 combinations per subject" evidence table required by the protocol.

For every registered algorithm of a subject we take ONE generated item and record:
original question, answer, explanation, distractor logic, exam-profile refs,
applicable grades and the validation method. The output is data
(`content/exams/combinations/<subject>.json`) plus a markdown table, so the audit
report can be regenerated at any time.

    python content/tools/build_exam_combinations.py --subject matematika
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import jsonio, paths  # noqa: E402
from itemgen import registry, rng as item_rng  # noqa: E402

OUT_DIR = paths.CONTENT / "exams" / "combinations"

UPPER = (9, 10, 11)


def exam_profiles(subject: str, grade: int) -> list[str]:
    """Which verified exam profiles a combination can serve (see content/exams)."""
    profiles = ["Maktab CHSB"]
    if grade in UPPER or grade == 0:
        profiles.extend(["DTM", "Milliy sertifikat"])
        if subject in ("matematika", "ona-tili", "ingliz-tili"):
            profiles.append("SAT")
        if subject in ("ingliz-tili",):
            profiles.extend(["IELTS", "TOEFL iBT", "Cambridge B2 First"])
        if subject in ("nemis-tili",):
            profiles.append("Goethe B1")
        if subject in ("fransuz-tili",):
            profiles.extend(["DELF B2", "DALF C1"])
    return profiles


def distractor_logic(subject: str, item) -> str:
    known = {
        "matematika": "algoritm ichidagi xato variantlar (teskari amal, ishora/kasr xatosi) + dublikat filtri",
        "fizika": "teskari formula (s*t, t/s), unit slip va koeffitsiyent xatosi",
        "kimyo": "formulani teskari qo'llash (m*M, V/22.4 xatosi) va birlik almashtirish",
        "astronomiya": "teskari formula, o'nlik xato (3.26 â†” /3.26) va masshtab xatosi",
        "geografiya": "masshtabni teskari qo'llash, foizni noto'g'ri bazaga hisoblash",
        "biologiya": "3:1 va 9:16 nisbatlarini almashtirish, 10 % o'rniga 100 % qo'llash",
    }
    return known.get(subject, "error-pattern variantlar")


def build(subject: str) -> dict:
    registry.load_subject(subject)
    combinations = []
    for entry in registry.algorithms_for(subject):
        item = entry.builder(item_rng.rng_for("audit", subject, entry.code, "", {}))
        combinations.append({
            "algorithm": entry.code,
            "title": entry.name,
            "difficulty": entry.difficulty,
            "competence": entry.competence,
            "grades": [item.grade],
            "sample_question": item.question,
            "options": list(item.options),
            "correct_answer": item.answer,
            "explanation": item.explanation,
            "distractor_logic": distractor_logic(subject, item),
            "exam_profiles": exam_profiles(subject, item.grade),
            "evidence": item.evidence.to_dict(),
            "validation_method": f"{subject} validator: `tags`dan mustaqil qayta hisoblash ({', '.join(item.tags)})",
        })
    return {
        "subject": subject,
        "combinations": len(combinations),
        "note": "TestCity original savollari; rasmiy imtihon savoli emas. Imtihon profillari faqat strategiya manbasi.",
        "items": combinations,
    }


def to_markdown(payload: dict) -> str:
    lines = [f"### {payload['subject']} â€” {payload['combinations']} kombinatsiya", "",
             "| # | Algoritm | Savol (namuna) | To'g'ri javob | Izoh | Chalg'ituvchi mantiqi | Sinf | Imtihon profillari | Tasdiqlash |",
             "|---|---|---|---|---|---|---|---|---|"]
    for index, row in enumerate(payload["items"], 1):
        question = row["sample_question"].replace("|", "/")
        explanation = row["explanation"].replace("|", "/")
        lines.append(
            f"| {index} | `{row['algorithm']}` {row['title']} | {question} | "
            f"{row['correct_answer']} | {explanation} | {row['distractor_logic']} | "
            f"{'/'.join(str(grade) for grade in row['grades'])} | "
            f"{', '.join(row['exam_profiles'])} | {row['validation_method']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build exam combination tables")
    parser.add_argument("--subject", required=True)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    payload = build(args.subject)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUT_DIR / f"{args.subject}.json"
    md_path = OUT_DIR / f"{args.subject}.md"
    jsonio.write_json(json_path, payload)
    md_path.write_text(to_markdown(payload), encoding="utf-8")
    print(json.dumps({"subject": args.subject, "combinations": payload["combinations"],
                      "json": str(json_path), "md": str(md_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
