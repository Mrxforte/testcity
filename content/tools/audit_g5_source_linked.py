"""Offline independent audit of source-linked Grade 5 math pilot v2.

Usage:
  python content/tools/audit_g5_source_linked.py \
    --input content/matematika/banks/g5-source-linked-v2-candidates.jsonl

Validates mathematical answers independently by parsing the question text,
source-object provenance and subject-specific topic/direction filters.
No SQL, network, Django ORM or user credentials are needed.

Mechanical correctness is NOT editorial verification. Every item stays
CANDIDATE until an independent subject expert evaluates it.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from itemgen.premium_quality import audit as premium_audit
from itemgen.source_integrity import validate_school_filters

BANK = Path(__file__).resolve().parents[1] / "matematika/banks/g5-source-linked-v2-candidates.jsonl"


def calculate(question: str, skill: str) -> int:
    """Separate deterministic solver per family — no answer_index trusted."""
    if skill == "equation":
        m = re.search(r"x \+ (\d+) = (\d+)", question)
        if not m:
            raise ValueError("Cannot parse addition equation")
        return int(m[2]) - int(m[1])
    if skill == "missing_addend":
        m = re.search(r"yig‘indisi (\d+)\. Ulardan biri (\d+)", question)
        if not m:
            raise ValueError("Cannot parse missing-addend problem")
        return int(m[1]) - int(m[2])
    if skill in ("dm_cm", "cm_mm", "ha_ar"):
        m = re.search(r"\d+", question)
        if not m:
            raise ValueError("Cannot parse conversion")
        return int(m.group(0)) * (100 if skill == "ha_ar" else 10)
    if skill == "volume":
        m = re.search(r"bo‘yi (\d+) cm, eni (\d+) cm, balandligi (\d+) cm", question)
        if not m:
            raise ValueError("Cannot parse volume")
        a, b, c = map(int, m.groups())
        return a * b * c
    if skill == "vol_missing":
        m = re.search(r"Hajmi (\d+) cm³, bo‘yi (\d+) cm va eni (\d+) cm", question)
        if not m:
            raise ValueError("Cannot parse missing dimension")
        v, a, b = map(int, m.groups())
        if v % (a * b):
            raise ValueError("Noninteger missing dimension")
        return v // (a * b)
    if skill == "surface":
        m = re.search(r"Qirralari (\d+) cm, (\d+) cm va (\d+) cm", question)
        if not m:
            raise ValueError("Cannot parse surface area")
        a, b, c = map(int, m.groups())
        return 2 * (a*b + b*c + a*c)
    raise ValueError(f"Unrecognized mathematical competency: {skill}")


def audit_file(path: Path) -> dict:
    problems, warnings, skills, directions, topics = (
        Counter(), Counter(), Counter(), Counter(), Counter()
    )
    total = 0
    seen = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        total += 1
        try:
            row = json.loads(line)
            skill = row["competency"]
            skills[skill] += 1
            directions[row.get("direction_code", "MISSING")] += 1
            topics[row.get("topic", "MISSING")] += 1
            if row["subject"] != "matematika" or row["grade"] != 5:
                problems["wrong_subject_or_grade"] += 1
            if row.get("review_status") != "CANDIDATE":
                problems["incorrect_review_status"] += 1
            key = (row.get("subject"), row.get("grade"),
                   str(row["question"]).strip().casefold())
            if key in seen:
                problems["duplicate_question"] += 1
            seen.add(key)
            check = premium_audit(row)
            problems.update({f"premium_{e}": 1 for e in check["errors"]})
            warnings.update(check["warnings"])
            for err in validate_school_filters(row):
                problems["source_" + err] += 1
            answer = calculate(row["question"], skill)
            choices = row["options"]
            numeric = [int(re.match(r"^\d+", v).group(0)) for v in choices]
            if answer != numeric[row["answer_index"]]:
                problems["incorrect_answer"] += 1
            if numeric.count(answer) != 1:
                problems["multiple_correct_answers"] += 1
            explain = row.get("distractor_analysis") or {}
            if set(explain) != {v for i,v in enumerate(choices) if i != row["answer_index"]}:
                problems["unexplained_wrong_option"] += 1
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, json.JSONDecodeError):
            problems["invalid_or_unparseable_record"] += 1
    return {
        "records":total,"distinct_question_texts":len(seen),
        "algorithms":dict(skills),"directions":dict(directions),
        "topics":dict(topics),"blocking_error_counts":dict(problems),
        "review_warning_counts":dict(warnings),
        "mechanical_pass":not bool(problems),
        "verified_count":0,"status":"CANDIDATE",
        "qa_notice":"Mechanical validation is not factual/editorial certification."
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=BANK)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit_file(args.input)
    report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        if args.output.exists():
            raise FileExistsError("Never overwrite an existing audit report")
        args.output.write_text(report, encoding="utf-8")
    print(report)
    if not result["mechanical_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
