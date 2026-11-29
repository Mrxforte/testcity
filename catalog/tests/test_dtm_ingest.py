"""DTM variant ingestion: cleaning, numbering and topic classification."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from dtm_ingest import _clean_paper, classify_topic  # noqa: E402
from exam_extract import extract_questions  # noqa: E402


class CleanPaperTests(SimpleTestCase):
    def test_page_furniture_is_removed(self):
        text = "\n".join([
            "Fizika", "1900891", "1 9 0 0 8 9 1", "9 8 7 6 5 4 3 2 1 0",
            "c⃝Davlat test markazi, 2019",
            "1. Tezlikni toping.", "A) 2 B) 3 C) 4 D) 5",
        ])

        cleaned = _clean_paper(text, {"Fizika", "1900891"})

        self.assertNotIn("Davlat test markazi", cleaned)
        self.assertNotIn("1 9 0 0 8 9 1", cleaned)
        self.assertIn("1. Tezlikni toping.", cleaned)


class NumberingTests(SimpleTestCase):
    def test_parenthesised_lists_inside_a_question_are_not_new_questions(self):
        text = ("1. Quyidagilardan qaysilari to'g'ri?\n"
                "1) chehra; 2) saxna; 3) xovuz\n"
                "A) 1,2 B) 2,3 C) 1,3 D) faqat 1\n"
                "2. Ikkinchi savol matni yetarlicha uzun bo'lsin.\n"
                "A) a B) b C) c D) d\n")

        questions = extract_questions(text, allow_paren=False)

        self.assertEqual([1, 2], [row["id"] for row in questions])
        self.assertEqual(["1,2", "2,3", "1,3", "faqat 1"], questions[0]["options"])


class TopicRuleTests(SimpleTestCase):
    def test_physics_keywords_pick_the_expected_bucket(self):
        self.assertEqual("elektr", classify_topic("fizika", "zaryad va kuchlanish toping"))
        self.assertEqual("optika", classify_topic("fizika", "yorug'lik nuri linzadan o'tdi"))
        self.assertEqual("boshqa", classify_topic("fizika", "umuman boshqa matn"))

    def test_unknown_subject_has_no_rules(self):
        self.assertEqual("boshqa", classify_topic("huquq", "zaryad va kuchlanish"))
