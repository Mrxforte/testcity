"""DTM solving: number parsing, option matching, and no-answer-without-proof."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from dtm_solve import match_option, parse_number, solve_question  # noqa: E402


class NumberParsingTests(SimpleTestCase):
    def test_decimal_comma_and_minus_sign(self):
        self.assertEqual(1.5, parse_number("1,5"))
        self.assertEqual(-6.0, parse_number("−6"))

    def test_scientific_notation_with_lost_superscript(self):
        self.assertAlmostEqual(5e19, parse_number("5 · 1019"))
        self.assertAlmostEqual(50e17, parse_number("50 · 1017"))

    def test_fraction(self):
        self.assertAlmostEqual(1.5, parse_number("3/2"))

    def test_non_numeric_option_returns_none(self):
        self.assertIsNone(parse_number("olmos"))


class OptionMatchTests(SimpleTestCase):
    def test_exactly_one_option_matches(self):
        values = [parse_number("57,6"), parse_number("70,4"),
                  parse_number("38,4"), parse_number("40,8")]

        self.assertEqual([2], match_option(values, 38.4))

    def test_ambiguous_or_missing_match_is_not_accepted(self):
        self.assertEqual([], match_option([1.0, 2.0, 3.0, 4.0], 5.0))
        self.assertEqual([0, 1], match_option([2.0, 2.0, 3.0, 4.0], 2.0))


class SolveQuestionTests(SimpleTestCase):
    def test_reasoned_answer_requires_a_single_option_match(self):
        row = {"subject": "fizika", "topic": "molekulyar",
               "question": "Ideal gazning ichki energiyasi 144 kJ ga ortishi uchun gazga "
                           "izoxorik ravishda qancha issiqlik miqdori (kJ) berilishi kerak?",
               "options": ["288", "144", "360", "240"]}

        result = solve_question(row)

        self.assertEqual("B", result["answer"])
        self.assertEqual("computed", result["answer_source"])

    def test_question_without_a_solver_stays_unanswered(self):
        row = {"subject": "tarix", "topic": "shaxslar",
               "question": "Qaysi hukmdor ...?", "options": ["a", "b", "c", "d"]}

        self.assertIsNone(solve_question(row))
