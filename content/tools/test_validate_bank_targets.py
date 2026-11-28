"""Offline: python -m unittest discover -s content/tools -p test_validate_bank_targets.py"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from validate_bank_targets import PLAN, audit_manifests, validate_plan


class BankTargetTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_text(encoding="utf-8"))

    def test_quotas_and_shards(self):
        result = validate_plan(self.plan)
        self.assertEqual(result["goal"], 3_000_000)
        self.assertEqual(result["batches_at_default_size"], 60)
        self.assertEqual(result["shards"], 600)

    def test_rejects_overshot_quota(self):
        plan = json.loads(json.dumps(self.plan))
        plan["tracks"][0]["target"] += 5000
        with self.assertRaises(ValueError):
            validate_plan(plan)

    def test_rejects_history(self):
        plan = json.loads(json.dumps(self.plan))
        plan["exclude_subjects"] = []
        with self.assertRaises(ValueError):
            validate_plan(plan)

    def test_proves_unique_verified_ids_not_just_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "candidate.manifest.json").write_text(json.dumps({
                "qa": "CANDIDATE", "track": "school", "verified_count": 1,
                "verified_item_ids": ["f" * 64]}))
            (root / "verified.manifest.json").write_text(json.dumps({
                "status": "VERIFIED", "track": "school", "verified_count": 2,
                "verified_item_ids": ["a" * 64, "b" * 64]}))
            (root / "repeated.manifest.json").write_text(json.dumps({
                "status": "VERIFIED", "track": "ielts", "verified_count": 1,
                "verified_item_ids": ["a" * 64]}))
            report = audit_manifests(root, {"school", "ielts"})
            self.assertEqual(report["proven_unique_verified"], 2)
            self.assertEqual(report["excluded_manifest_count"], 1)


if __name__ == "__main__":
    unittest.main()
