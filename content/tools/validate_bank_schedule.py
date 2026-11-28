"""Validate the 30 x 100,000 offline production plan.

Run: python content/tools/validate_bank_schedule.py
Does not manufacture or count any test questions.
"""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]


def validate(targets: dict, schedule: dict) -> dict:
    expected = {t["code"]: t["target"] for t in targets["tracks"]}
    actual = Counter()
    batches = schedule.get("round_plan", [])
    if len(batches) != 30 or schedule.get("rounds") != 30:
        raise ValueError("Exactly 30 production rounds are required")
    for number, batch in enumerate(batches, 1):
        if batch.get("round") != number:
            raise ValueError(f"Round order mismatch at {number}")
        if batch.get("target") != 100_000:
            raise ValueError(f"Round {number} not equal to 100,000")
        allocations = batch.get("allocation", [])
        if sum(item["quantity"] for item in allocations) != 100_000:
            raise ValueError(f"Round {number} allocation sum mismatch")
        if batch.get("shards") != 20 or sum(item["shards"] for item in allocations) != 20:
            raise ValueError(f"Round {number} shards invalid")
        for item in allocations:
            if item["track"] not in expected:
                raise ValueError(f"Unknown track {item['track']}")
            if item["quantity"] <= 0 or item["quantity"] % 5_000:
                raise ValueError(f"Invalid shard quantity for {item['track']}")
            if item["shards"] * 5_000 != item["quantity"]:
                raise ValueError(f"Shard total mismatch for {item['track']}")
            actual[item["track"]] += item["quantity"]
    if dict(actual) != expected:
        raise ValueError(f"Totals do not match target plan: actual={dict(actual)}, expected={expected}")
    return {
        "rounds": len(batches), "questions_each": 100_000,
        "total_target": sum(actual.values()), "shards": 600,
        "per_track": dict(actual), "already_generated": False,
        "note": "This checks plan arithmetic only; production and QA remain separate."
    }


def main() -> None:
    plan = json.loads((CONTENT / "bank_targets_3m.json").read_text(encoding="utf-8"))
    schedule = json.loads((CONTENT / "bank_schedule_30.json").read_text(encoding="utf-8"))
    print(json.dumps(validate(plan, schedule), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
