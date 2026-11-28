"""Offline object-generation test suite.

Run: python -m unittest discover -s content/tools -p 'test_generate_from_objects.py'
"""
import random
import unittest
from pathlib import Path

from generate_from_objects import formula_question, valid_source


class ObjectBankTests(unittest.TestCase):
    def test_supported_equation_has_valid_provenance(self):
        book = Path("5-sinf-matematika-1-qism")
        row = {
            "kind": "formula", "grade": 5, "book": book.name,
            "page": 34, "expression": "X + 200 = 500",
            "evidence": "X + 200 = 500",
        }
        # An exact equation from a structured formula object is an accepted
        # 12+ character source (separate solver and OCR checks still apply).
        self.assertTrue(valid_source(row, 5, book))

    def test_clear_equation_from_longer_quote_still_needs_independent_review(self):
        book = Path("5-sinf-matematika-1-qism")
        row = {
            "kind": "formula", "grade": 5, "book": book.name,
            "page": 34, "expression": "X + 200 = 500",
            "evidence": "X + 200 = 500",
        }
        item = formula_question("matematika", book, row, random.Random(11))
        self.assertIsNotNone(item)
        self.assertEqual(item["options"][item["answer_index"]], "300")
        self.assertNotIn("300", [o for n, o in enumerate(item["options"])
                                  if n != item["answer_index"]])

    def test_invalid_expression_not_solved(self):
        book = Path("5-sinf-matematika-1-qism")
        row = {
            "kind": "formula", "grade": 5, "book": book.name,
            "page": 11, "expression": "0 * AB = MK. AB < MK",
            "evidence": "0 * AB = MK. AB < MK",
        }
        self.assertIsNone(formula_question("matematika", book, row, random.Random(11)))

    def test_no_early_grades(self):
        book = Path("4-sinf-matematika")
        row = {"grade": 4, "book": book.name, "page": 5, "evidence": "A long enough evidence quote here."}
        self.assertFalse(valid_source(row, 5, book))


if __name__ == "__main__":
    unittest.main()
