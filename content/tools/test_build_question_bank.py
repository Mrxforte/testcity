"""Run offline: python -m unittest discover -s content/tools -p 'test_build_question_bank.py'"""
from __future__ import annotations

import json
import lzma
import tempfile
import unittest
from pathlib import Path

from build_question_bank import build, validate


def sample(grade=7, algorithm="matematika-01"):
    return {
        "subject": "matematika", "grade": grade,
        "algorithm": algorithm, "question": "3x + 7 = 19 tenglamani yeching.",
        "options": ["3", "4", "5", "6"], "answer_index": 1,
        "explanation": "3x = 12; ikkala tomonni uchga bo'lamiz va x = 4.",
        "difficulty": "medium", "topic": "Chiziqli tenglamalar",
        "item_format": "mcq4", "evidence": {
            "book": "7-sinf-algebra", "page": 20,
            "quote": "Chiziqli tenglamani yechishda teng kuchli almashtirishlardan foydalaniladi.",
        },
    }


class BankTests(unittest.TestCase):
    def test_rejects_early_grades(self):
        self.assertEqual(validate(sample(4), "matematika"), "grade_not_5_to_11")
        self.assertIsNone(validate(sample(5), "matematika"))

    def test_matching_permutations(self):
        row = sample(11, "matematika-matching")
        row["question"] = "Quyidagi to'rtta formulani tegishli ifoda bilan moslang: 1,2,3,4."
        row["options"] = [
            "1-C, 2-A, 3-D, 4-B", "1-A, 2-B, 3-C, 4-D",
            "1-B, 2-C, 3-D, 4-A", "1-D, 2-A, 3-B, 4-C",
        ]
        self.assertIsNone(validate(row, "matematika"))
        row["options"][0] = "1-C, 2-C, 3-D, 4-B"
        self.assertEqual(validate(row, "matematika"), "matching_non_bijective")

    def test_file_bank_partitions_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "items.jsonl"
            rows = [sample(), sample(4), dict(sample(), question="Yangi savol: 5x = 25 ning yechimi?")]
            source.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                              encoding="utf-8")
            out = root / "banks"
            result = build("matematika", source, out, batch_size=1)
            self.assertEqual(result["accepted"], 2)
            self.assertEqual(result["rejected"]["grade_not_5_to_11"], 1)
            self.assertEqual(len(result["archives"]), 2)
            for archive in result["archives"]:
                with lzma.open(out / archive["archive"], "rt", encoding="utf-8") as stream:
                    payloads = [json.loads(line) for line in stream]
                self.assertEqual(len(payloads), 1)
                self.assertEqual(payloads[0]["grade"], 7)
            with self.assertRaises(FileExistsError):
                build("matematika", source, out, batch_size=1)

    def test_rejects_duplicate_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "items.jsonl"
            row = sample()
            source.write_text("".join(json.dumps(row) + "\n" for _ in range(3)),
                              encoding="utf-8")
            result = build("matematika", source, root / "banks")
            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["rejected"]["duplicate"], 2)


if __name__ == "__main__":
    unittest.main()
