"""Offline QA tests: python -m unittest discover -s content/tools -p 'test_bank_quality.py'"""
import unittest

from itemgen.bank_quality import (
    date_option_values, date_range_values, matching_permutation,
    near_numeric_distractors, quality_issues,
)


class BankQualityTests(unittest.TestCase):
    def test_valid_matching_options(self):
        row = {
            "algorithm": "matematika-matching", "answer_index": 0,
            "options": [
                "1-C, 2-A, 3-D, 4-B",
                "1-A, 2-C, 3-D, 4-B",
                "1-C, 2-D, 3-A, 4-B",
                "1-B, 2-A, 3-D, 4-C",
            ],
        }
        self.assertEqual(quality_issues(row), [])

    def test_matching_duplicate_target_rejected(self):
        self.assertIsNone(matching_permutation("1-C, 2-C, 3-A, 4-B"))

    def test_near_numbers_exclude_correct_and_distant(self):
        self.assertEqual(near_numeric_distractors(1535, [1510, 1533, 1537, 1600, 1535], max_distance=5),
                         [1533, 1537])

    def test_distant_year_warnings_in_strict_mode(self):
        row = {"answer_index": 0, "options": ["1535-yil", "1536-yil", "1538-yil", "1789-yil"]}
        self.assertIn("implausibly_distant_year_distractor",
                      quality_issues(row, strict_numeric=True))

    def test_date_precision_mismatch(self):
        row = {"answer_index": 0, "options": [
            "mil. avv. 540", "539-yil", "mil. avv. 542", "mil. avv. 538"
        ]}
        self.assertIn("mixed_bce_ce_precision", quality_issues(row))

    def test_date_range_consistent_width(self):
        self.assertEqual(date_range_values(["1900–1910", "1901–1911",
                                             "1898–1908", "1899–1909"]),
                         [(1900, 1910), (1901, 1911), (1898, 1908), (1899, 1909)])
        row = {"answer_index": 0, "options": ["1900–1910", "1901–1911", "1898–1911", "1899–1909"]}
        self.assertIn("inconsistent_range_width", quality_issues(row))

    def test_short_numeric_options_not_penalized_by_length(self):
        self.assertEqual(quality_issues({
            "answer_index": 1, "options": ["12", "13", "14", "15"]
        }), [])


if __name__ == "__main__":
    unittest.main()
