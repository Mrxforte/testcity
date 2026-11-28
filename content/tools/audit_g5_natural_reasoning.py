"""Offline independent answer audit for Grade-5 natural/reasoning bank.

No SQL or database access. Parse each question and independently reconstruct
the answer, checking three objectively wrong numeric alternatives.
Usage: python content/tools/audit_g5_natural_reasoning.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "matematika/banks/g5-natural-reasoning-v1-candidates.jsonl"


def require(pattern: str, question: str):
    found = re.search(pattern, question)
    if not found:
        raise ValueError(f"Unparseable question for pattern: {pattern}")
    return [int(x) for x in found.groups()]


def solve(q: str, skill: str) -> int:
    if skill == "compare":
        return max(require(r"(\d+), (\d+), (\d+), (\d+)\.", q))
    if skill == "add":
        return sum(require(r"(\d+), (\d+), (\d+) ta kitob", q))
    if skill == "divide":
        a, d = require(r"(\d+) ta qalam (\d+) o‘quvchiga", q)
        if a % d:
            raise ValueError("Expected whole-number distribution")
        return a // d
    if skill == "remainder":
        a, d = require(r"(\d+) ta olma (\d+) tadan", q)
        return a % d
    if skill == "distributive":
        a, b, c = require(r"(\d+) × \((\d+) \+ (\d+)\)", q)
        return a * (b + c)
    if skill == "movement":
        a, b, hours = require(r"(\d+) va (\d+) km/soat.*?(\d+) soatdan", q)
        return (a + b) * hours
    if skill == "perimeter":
        return sum(require(r"(\d+), (\d+), (\d+), (\d+) cm", q))
    if skill == "purchase":
        price, kilograms, paid = require(
            r"Narxi (\d+) so‘m/kg.*?(\d+) kg.*?(\d+) so‘m berdi", q
        )
        return paid - price * kilograms
    raise ValueError(f"Unknown topic solver: {skill}")


def inspect(path: Path = BANK) -> dict:
    errors, competencies = Counter(), Counter()
    seen = set()
    checked = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        checked += 1
        try:
            record = json.loads(raw)
            skill = record["competency"]
            competencies[skill] += 1
            key = (record["subject"], record["grade"], record["question"].strip().casefold())
            if key in seen:
                errors["duplicate_question"] += 1
            seen.add(key)
            actual = solve(record["question"], skill)
            options = record["options"]
            correct = int(re.match(r"^\d+", options[record["answer_index"]]).group())
            if correct != actual or sum(int(re.match(r"^\d+", x).group()) == actual for x in options) != 1:
                errors["wrong_or_multiple_correct_answers"] += 1
            if len(options) != 4 or len(set(options)) != 4:
                errors["invalid_options"] += 1
            expected_wrong = {x for ix, x in enumerate(options) if ix != record["answer_index"]}
            if set(record.get("distractor_analysis", {})) != expected_wrong:
                errors["missing_distractor_reason"] += 1
            if record.get("review_status") != "CANDIDATE":
                errors["invalid_review_status"] += 1
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            errors["invalid_record"] += 1
    return {
        "records": checked,
        "unique_question_texts": len(seen),
        "competencies": dict(competencies),
        "errors": dict(errors),
        "arithmetically_consistent": not bool(errors),
        "editorially_verified": 0,
        "quality_level": "CANDIDATE",
    }


if __name__ == "__main__":
    print(json.dumps(inspect(), ensure_ascii=False, indent=2))
