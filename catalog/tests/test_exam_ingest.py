"""Exam ingestion: metadata, directions and specs derived from a real paper."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from content.tools import exam_ingest  # noqa: E402

EXAM = {
    "exam": "test-exam",
    "subject": "fizika",
    "grade_band": [10, 11],
    "implemented": {"om_qonuni": "fizika-31"},
    "questions": [
        {"id": 1, "topic": "elektr", "subtopic": "om_qonuni", "direction": "CALCULATION",
         "question": "R=40 bo'lsa U ni toping", "options": ["a", "b", "c", "d"], "answer": "B"},
        {"id": 2, "topic": "elektr", "subtopic": "kondensator", "direction": "DIAGRAM",
         "question": "Rasmda ...", "options": ["a", "b", "c", "d"], "answer": None},
        {"id": 3, "topic": "mexanika", "subtopic": "tezlanish", "direction": "CALCULATION",
         "question": "a ni toping", "options": ["a", "b", "c", "d"], "answer": "A"},
    ],
}


class ExamIngestTests(SimpleTestCase):
    def test_valid_exam_has_no_problems(self):
        self.assertEqual([], exam_ingest.validate(EXAM))

    def test_missing_fields_and_unknown_direction_are_reported(self):
        broken = {"questions": [{"id": 1, "topic": "elektr", "direction": "NOPE"}]}

        problems = exam_ingest.validate(broken)

        self.assertTrue(any("yo'q" in problem for problem in problems))
        self.assertTrue(any("yo'nalish" in problem for problem in problems))

    def test_analysis_counts_topics_directions_and_answer_coverage(self):
        analysis = exam_ingest.analyse(EXAM)

        self.assertEqual(3, analysis["questions"])
        self.assertEqual({"elektr": 2, "mexanika": 1}, analysis["topics"])
        self.assertEqual(2, analysis["answer_coverage"])
        self.assertEqual(1, analysis["needs_image"])

    def test_specs_group_by_subtopic_and_mark_implementation(self):
        specs = {spec["key"]: spec for spec in exam_ingest.derive_specs(EXAM)}

        self.assertEqual(["CALCULATION"], specs["elektr.om_qonuni"]["directions"])
        self.assertEqual("fizika-31", specs["elektr.om_qonuni"]["implemented_as"])
        self.assertTrue(specs["elektr.kondensator"]["requires_image"])
        self.assertEqual("", specs["mexanika.tezlanish"]["implemented_as"])
