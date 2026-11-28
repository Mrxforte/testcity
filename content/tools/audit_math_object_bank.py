"""Recompute grade-5 pilot answers and check exact structured-object provenance.

SQL-free. Run:
  python content/tools/audit_math_object_bank.py \
      --input content/matematika/banks/g5-object-pilot-v1.jsonl \
      --out content/matematika/banks/g5-object-pilot-v1.qa.json

Independent arithmetic verification is NOT the same as an editorial/DTM-quality
review. The output therefore never upgrades the CANDIDATE status to VERIFIED.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def independently_solve(item: dict) -> int:
    name = item["algorithm"].removeprefix("matematika-object-")
    question = item["question"]
    if name == "addition-equation":
        numbers = re.search(r"x \+ (\d+) = (\d+)", question)
        return int(numbers[2]) - int(numbers[1])
    if name == "combine-like-terms":
        numbers = re.search(r"x \+ x \+ (\d+) = (\d+)", question)
        numerator = int(numbers[2]) - int(numbers[1])
        if numerator % 2:
            raise ValueError("nonintegral stated answer")
        return numerator // 2
    if name in ("square-perimeter", "square-area"):
        match = re.search(r"Tomoni (\d+) cm", question)
        a = int(match[1])
        return 4*a if name == "square-perimeter" else a*a
    if name == "distance":
        match = re.search(r"Transport (\d+) km/soat tezlikda (\d+) soat", question)
        return int(match[1]) * int(match[2])
    if name in ("dm-to-cm", "cm-to-mm", "ha-to-ar"):
        match = re.match(r"(\d+) (dm|cm|gektar)", question)
        return int(match[1]) * (100 if name == "ha-to-ar" else 10)
    if name in ("rectangular-volume", "rectangular-surface"):
        match = re.search(r"(\d+) cm, (\d+) cm va (\d+) cm", question)
        a, b, c = map(int, match.groups())
        return a*b*c if name == "rectangular-volume" else 2*(a*b+b*c+a*c)
    raise ValueError("Unknown skill or unparseable question: " + name)


def audit(bank: Path) -> dict:
    source_cache = {}
    problems = Counter()
    skills = Counter()
    seen = set()
    count = 0
    for line_no, raw in enumerate(bank.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        count += 1
        try:
            row = json.loads(raw)
            skills[row["algorithm"]] += 1
            if row["grade"] != 5 or row["subject"] != "matematika":
                problems["out_of_scope"] += 1
            if row.get("review_status") != "CANDIDATE":
                problems["inappropriate_review_status"] += 1
            opts = row["options"]
            if len(opts) != 4 or len(set(opts)) != 4:
                problems["bad_choices"] += 1
                continue
            number = independently_solve(row)
            numeric_options = [int(re.match(r"^(-?\d+)", text)[1]) for text in opts]
            if numeric_options[row["answer_index"]] != number:
                problems["incorrect_answer"] += 1
            if sum(x == number for x in numeric_options) != 1:
                problems["multiple_or_missing_answers"] += 1
            object_id = row["source_object"]["id"].split("/")
            if len(object_id) != 3 or object_id[1] != "formula":
                problems["invalid_object_id"] += 1
                continue
            book, _, index = object_id
            if book not in source_cache:
                path = ROOT / "matematika" / "books" / book / "facts" / "formula.json"
                source_cache[book] = json.loads(path.read_text(encoding="utf-8"))["items"]
            source = source_cache[book][int(index)]
            if (source["page"] != row["evidence"]["page"]
                or source["evidence"] != row["evidence"]["quote"]
                or row["evidence"]["book"] != book):
                problems["incorrect_object_provenance"] += 1
            key = re.sub(r"\s+", " ", row["question"].lower()).strip()
            if key in seen:
                problems["duplicate_question"] += 1
            seen.add(key)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError) as exc:
            problems["unparseable_or_invalid"] += 1
    return {
        "subject": "matematika", "grade": 5, "total_rows": count,
        "distinct_questions": len(seen), "question_families": dict(skills),
        "errors": dict(problems), "mechanical_checks_pass": not bool(problems),
        "editorial_review_pass": False, "status": "CANDIDATE",
        "notes": [
            "Checks arithmetic and real textbook formula-object provenance.",
            "Does not establish cognitive difficulty, quality of distractors, or full topic coverage.",
            "Only a separate editorial/distractor audit can promote bank records to VERIFIED.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.input)
    formatted = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(formatted, encoding="utf-8")
    print(formatted)
    if not result["mechanical_checks_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
