"""Filterable question bank: one item set, three test shapes.

The same generated items must serve a topic quiz, a textbook test and an exam-shaped
blueprint without duplicating data — these tests pin that contract down.
"""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from application.assessment import question_filter as qf  # noqa: E402


def item(subject="matematika", grade=9, algorithm="matematika-01", topic="5-sinf-matematika-2-qism",
         book="5-sinf-matematika-2-qism", difficulty="medium", competency="algebra.linear", index=0):
    return {
        "subject": subject, "grade": grade, "algorithm": algorithm, "topic": topic,
        "difficulty": difficulty, "competency": competency,
        "question": f"{subject} {index} + 1 ni hisoblang.", "options": ["1", "2", "3", "4"],
        "answer_index": 0, "explanation": "Yig'indi hisoblanadi.",
        "evidence": {"book": book, "page": 10 + index, "quote": "Sonlarni qo'shishni o'rganamiz."},
        "tags": [],
    }


def bank(size: int = 40) -> list[dict]:
    rows = []
    for index in range(size):
        algorithm = f"matematika-{index % 4 + 1:02d}"
        rows.append(item(algorithm=algorithm, index=index,
                         topic="kasrlar" if index % 3 == 0 else "chiziqli tenglama"))
    return rows


class QuestionFilterTests(SimpleTestCase):
    def test_filters_by_subject_grade_and_topic(self):
        rows = bank() + [item(subject="fizika", grade=7, book="7-sinf_Fizika")]

        self.assertEqual(41, len(qf.QuestionFilter().apply(rows)))
        self.assertEqual(40, len(qf.QuestionFilter(subjects=("matematika",)).apply(rows)))
        self.assertEqual(1, len(qf.QuestionFilter(grades=(7,)).apply(rows)))
        self.assertTrue(all(row["topic"] == "kasrlar"
                            for row in qf.QuestionFilter(topics=("kasr",)).apply(rows)))

    def test_evidence_is_required_by_default(self):
        broken = item()
        broken["evidence"] = {"book": "", "page": 0, "quote": ""}

        self.assertEqual([], qf.QuestionFilter().apply([broken]))
        self.assertEqual(1, len(qf.QuestionFilter(require_evidence=False).apply([broken])))


class TestAssemblyTests(SimpleTestCase):
    def test_topic_test_is_capped_and_spread_over_algorithms(self):
        test = qf.topic_test(bank(), "kasrlar", per_test=6)

        self.assertEqual(6, len(test.items))
        self.assertEqual(4, len({row["algorithm"] for row in test.items}))
        self.assertTrue(all(row["topic"] == "kasrlar" for row in test.items))

    def test_topic_test_reports_shortage_honestly(self):
        test = qf.topic_test(bank(4), "kasrlar", per_test=10)

        self.assertEqual(2, len(test.items))
        self.assertEqual(10, test.meta["requested"])
        self.assertEqual(2, test.meta["available"])

    def test_book_test_pulls_from_one_book_only(self):
        test = qf.book_test(bank(), "5-sinf-matematika-2-qism", per_topic=3, max_topics=2)

        self.assertTrue(test.items)
        self.assertTrue(all(row["evidence"]["book"] == "5-sinf-matematika-2-qism"
                            for row in test.items))
        self.assertLessEqual(len(test.items), 6)

    def test_dtm_exam_test_follows_the_blueprint_weights(self):
        rows = ([item(grade=10, algorithm=f"matematika-{index % 20 + 1:02d}", index=index)
                 for index in range(80)]
                + [item(subject="ona-tili", grade=10, algorithm=f"ona-tili-{index % 20 + 1:02d}",
                        book="6-sinf-ona-tili", index=index) for index in range(20)])

        test = qf.exam_test(rows, "DTM", main_subject="matematika", second_subject="matematika")

        counts = {(section["name"], section["subject"]): section["count"]
                  for section in test.meta["sections"]}
        self.assertEqual(10, counts[("majburiy", "matematika")])
        self.assertEqual(10, counts[("majburiy", "ona-tili")])
        self.assertEqual(0, counts[("majburiy", "tarix")])
        self.assertEqual(30, counts[("asosiy", "matematika")])
        self.assertEqual(30, counts[("ikkinchi", "matematika")])
        self.assertEqual([{"subject": "tarix", "requested": 10, "found": 0}], test.meta["missing"])
        self.assertEqual(178.0, test.meta["max_score"])
        self.assertEqual(80, len(test.items))
        self.assertEqual(80, len({row["question"] for row in test.items}))

    def test_unknown_exam_blueprint_is_rejected(self):
        with self.assertRaises(ValueError):
            qf.exam_test(bank(), "Milliy sertifikat")

    def test_exam_profiles_follow_grade_and_subject(self):
        self.assertEqual(["Maktab CHSB"], qf.exam_profiles_for("matematika", 5))
        self.assertIn("DTM", qf.exam_profiles_for("matematika", 11))
        self.assertIn("IELTS", qf.exam_profiles_for("ingliz-tili", 11))
        self.assertNotIn("IELTS", qf.exam_profiles_for("fizika", 11))
