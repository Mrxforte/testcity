"""Guardrails: 30 non-History subjects, 600 honest specs and one quality policy each."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from django.test import SimpleTestCase

CONTENT = Path(__file__).resolve().parents[2] / "content"
TOOLS = CONTENT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen.subject_quality import (  # noqa: E402
    NON_HISTORY_SUBJECTS, POLICIES, audit_subject_item, can_promote_to_verified,
)
from application.assessment.subject_tickets import NON_HISTORY as TICKET_SUBJECTS


class AllNonHistorySubjectsTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.inventory = json.loads((CONTENT / "non_history_subject_inventory.json").read_text())
        cls.specs = json.loads((CONTENT / "subject_algorithm_specs.json").read_text())

    def test_every_content_subject_is_covered_but_history_is_not(self):
        subjects = {entry["code"] for entry in self.inventory["subjects"]}
        self.assertEqual(30, len(subjects))
        self.assertNotIn("tarix", subjects)
        self.assertEqual(subjects, set(NON_HISTORY_SUBJECTS))
        self.assertEqual(subjects, set(POLICIES))
        self.assertEqual(subjects, set(TICKET_SUBJECTS))

    def test_every_subject_has_20_unique_specs_not_pretend_builders(self):
        counts = Counter(row["subject"] for row in self.specs["algorithms"])
        self.assertEqual(600, len(self.specs["algorithms"]))
        self.assertTrue(all(count == 20 for count in counts.values()))
        self.assertEqual(set(NON_HISTORY_SUBJECTS), set(counts))
        codes = [row["code"] for row in self.specs["algorithms"]]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(all(row["status"] == "SPEC_ONLY"
                            for row in self.specs["algorithms"]))

    def test_history_cannot_be_promoted_by_the_generic_gate(self):
        self.assertEqual(["unsupported_or_history_subject"],
                         audit_subject_item({"subject": "tarix", "options": ["A", "B", "C", "D"]}))
        self.assertFalse(can_promote_to_verified({"subject": "tarix"}))

    def test_no_candidate_is_auto_verified_without_independent_review(self):
        example = {
            "subject": "iqtisod", "algorithm": "iqtisod-01", "competency": "demand",
            "grade": 9, "topic": "Talab va taklif", "question": "Talab egri chizig'i",
            "evidence": {"book": "Iqtisod-9", "page": 17,
                         "quote": "Talab va taklif bozordagi narxga ta'sir qiladi."},
            "options": ["100", "101", "102", "103"], "answer_index": 0,
            "explanation": "Birinchi natija to'g'ri bo'lganining hisoblangan sababi.",
        }
        self.assertFalse(can_promote_to_verified(example))
