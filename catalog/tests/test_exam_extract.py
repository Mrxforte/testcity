"""Exam extraction: real paper text -> question drafts with guessed metadata."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from content.tools import exam_extract  # noqa: E402

INLINE = """FIZIKA 9-sinf
1. O'tkazgichdan 4 minut ichida 360 C zaryad o'tdi. Qarshiligi 40 Om bo'lsa kuchlanishni toping.
A) 40 B) 60 C) 86 D) 90

2. Yashil shisha orqali qizil harflar qanday rangda ko'rinadi?
A) qora B) qizil C) yashil D) jigarrang
"""

STACKED = """MATEMATIKA
1. Tenglamani yeching: 3x + 5 = 11.
A) 1
B) 2
C) 3
D) 4
"""


class ExtractQuestionsTests(SimpleTestCase):
    def test_inline_options_on_one_line_are_split(self):
        questions = exam_extract.extract_questions(INLINE)

        self.assertEqual(2, len(questions))
        self.assertEqual(["40", "60", "86", "90"], questions[0]["options"])
        self.assertFalse(questions[0]["needs_review"])
        self.assertIn("kuchlanishni toping", questions[0]["question"])

    def test_one_option_per_line_is_supported(self):
        questions = exam_extract.extract_questions(STACKED)

        self.assertEqual(["1", "2", "3", "4"], questions[0]["options"])

    def test_question_without_options_is_flagged_for_review(self):
        questions = exam_extract.extract_questions("1. Faqat savol matni, variantlar yo'q va uzun.")

        self.assertTrue(questions[0]["needs_review"])
        self.assertEqual([], questions[0]["options"])


class MetadataGuessTests(SimpleTestCase):
    def test_subject_and_grade_are_guessed_from_the_paper(self):
        self.assertEqual("fizika", exam_extract.guess_subject("fizika.pdf", INLINE))
        self.assertEqual(9, exam_extract.guess_grade("fizika 9-sinf.pdf", INLINE))

    def test_direction_follows_the_question_stem(self):
        self.assertEqual("CALCULATION", exam_extract.guess_direction("Tezlikni toping."))
        self.assertEqual("CONCEPT", exam_extract.guess_direction("Qaysi rangda ko'rinadi?"))
        self.assertEqual("GRAPH", exam_extract.guess_direction("Grafikdan foydalanib toping."))
        self.assertEqual("MULTI_SELECT",
                         exam_extract.guess_direction("Qaysilari to'g'ri?"))
