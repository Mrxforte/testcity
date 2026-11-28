"""Independent no-SQL solver for Grade 5 fraction/decimal candidate banks.

Run: python content/tools/audit_g5_fraction_decimal.py
Question answers are reconstructed from question text, never from answer_index.
This verifies calculations, not pedagogic/editorial quality.
"""
import json
import re
from collections import Counter
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / "matematika/banks/g5-fractions-decimals-v1-candidates.jsonl"


def money_text(hundredths: int) -> str:
    return f"{hundredths // 100},{hundredths % 100:02d}"


def solve(item: dict) -> str:
    question = item["question"]
    skill = item["competency"]
    if skill in ("fraction_add", "fraction_sub"):
        match = re.search(r"(\d+)/(\d+) ([+−]) (\d+)/(\d+)", question)
        if not match or match[2] != match[5]:
            raise ValueError("Bad same-denominator fraction expression")
        a, den, other = int(match[1]), int(match[2]), int(match[4])
        return f"{a + other if skill == 'fraction_add' else a - other}/{den}"
    if skill == "fraction_compare":
        values = re.findall(r"(\d+)/(\d+)", question)
        if len(values) != 4:
            raise ValueError("Exactly four fractions required")
        fractions = [(int(n), int(d)) for n, d in values]
        best = fractions[0]
        for value in fractions[1:]:
            if value[0] * best[1] > best[0] * value[1]:
                best = value
        if sum(a * best[1] == best[0] * b for a,b in fractions) != 1:
            raise ValueError("Tied greatest fraction")
        return f"{best[0]}/{best[1]}"
    if skill in ("decimal_add", "decimal_sub"):
        match = re.search(r"(\d+),(\d{2}) ([+−]) (\d+),(\d{2})", question)
        if not match:
            raise ValueError("Malformed decimal arithmetic")
        left = 100 * int(match[1]) + int(match[2])
        right = 100 * int(match[4]) + int(match[5])
        return money_text(left + right if skill == "decimal_add" else left - right)
    if skill == "rounding":
        match = re.search(r"(\d+),(\d{3})", question)
        if not match:
            raise ValueError("Malformed decimal rounding")
        thousandths = int(match[1])*1000 + int(match[2])
        return money_text((thousandths + 5) // 10)
    if skill == "decimal_compare":
        matches = re.findall(r"(\d+),(\d{2})", question)
        if len(matches) != 4:
            raise ValueError("Exactly four decimal choices required")
        values = [100*int(w) + int(f) for w,f in matches]
        if values.count(max(values)) != 1:
            raise ValueError("Tied greatest decimal")
        return money_text(max(values))
    raise ValueError("Unsupported competency")


def inspect(path: Path = BANK) -> dict:
    errors, skills, seen = Counter(), Counter(), set()
    total = 0
    for lineno,line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        total += 1
        try:
            item = json.loads(line)
            skills[item["competency"]] += 1
            key = (item["subject"],item["grade"],item["question"].strip().casefold())
            if key in seen:
                errors["duplicate_question"] += 1
            seen.add(key)
            correct = solve(item)
            opts = item["options"]
            if len(opts) != 4 or len(set(opts)) != 4:
                errors["duplicate_or_missing_options"] += 1
            if opts[item["answer_index"]] != correct or opts.count(correct) != 1:
                errors["incorrect_or_ambiguous_answer"] += 1
            reasons = item.get("distractor_analysis") or {}
            if set(reasons) != {value for ix,value in enumerate(opts) if ix != item["answer_index"]}:
                errors["incomplete_wrong_option_explanations"] += 1
            if item.get("review_status") != "CANDIDATE":
                errors["inappropriate_verified_claim"] += 1
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            errors["invalid_item"] += 1
    return {"total":total,"distinct":len(seen),"competencies":dict(skills),
            "arithmetic_failures":dict(errors),"math_check_pass":not bool(errors),
            "editorial_verified":0}


if __name__ == "__main__":
    print(json.dumps(inspect(), ensure_ascii=False, indent=2))
