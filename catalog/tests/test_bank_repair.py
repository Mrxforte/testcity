"""Bank repair: the text fixes must never change the answer, the gate must explain."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import repair_bank  # noqa: E402


def item(**overrides):
    row = {
        "subject": "matematika",
        "algorithm": "matematika-22",
        "grade": 5,
        "question": "Ikki to'g'ri chiziq o'tkazildi. Ular orasidagi burchakni toping.",
        "options": ["15", "30", "45", "60"],
        "answer_index": 1,
        "explanation": "Burchaklar yig'indisi 30 ga teng, shuning uchun javob 30.",
        "evidence": {"book": "5-sinf-matematika-1-qism", "page": 12, "quote": "Burchak"},
    }
    row.update(overrides)
    return row


class RepairTextTests(SimpleTestCase):
    def test_apostrophe_artifact_is_repaired_but_formulas_survive(self):
        self.assertEqual("ikki to'g'ri chiziq", repair_bank.repair_text("ikki to4g4ri chiziq"))
        self.assertEqual("KMnO4", repair_bank.repair_text("KMnO4"))
        self.assertEqual("sin8x", repair_bank.repair_text("sin8x"))

    def test_leftover_zero_and_one_terms_are_removed(self):
        self.assertEqual("4x +5 = 3x tenglamani yeching",
                         repair_bank.repair_text("4(x +0) +5 = 3x tenglamani yeching"))
        self.assertEqual("5 - 3 = 2", repair_bank.repair_text("5*1 - 3 = 2"))

    def test_option_letter_prefix_is_stripped(self):
        self.assertEqual("20", repair_bank.repair_option("A) 20"))
        self.assertEqual("oniy tezlik moduli", repair_bank.repair_option("B. oniy tezlik moduli"))

    def test_repair_keeps_the_answer_text_and_index(self):
        row = item(options=["A) 15", "B) 30", "C) 45", "D) 60"])
        fixed, _changes = repair_bank.repair_row(row)
        self.assertEqual(["15", "30", "45", "60"], fixed["options"])
        self.assertEqual(1, fixed["answer_index"])
        self.assertEqual("30", fixed["options"][fixed["answer_index"]])


class GateTests(SimpleTestCase):
    def test_readable_item_passes(self):
        self.assertEqual([], repair_bank.gate_row(item()))

    def test_unrepaired_text_is_caught_by_the_gate(self):
        row = item(question="Ikki to4g4ri chiziq orasidagi burchak 30 ga teng bo'lsa, uni toping.")
        self.assertIn("unreadable_text", repair_bank.gate_row(row))

    def test_grade_outside_the_scope_is_the_only_reason(self):
        self.assertEqual(["grade_out_of_scope"], repair_bank.gate_row(item(grade=2)))

    def test_impossible_subtraction_is_rejected(self):
        row = item(question="25 - 72 ni hisoblang.", options=["-47", "47", "37", "57"])
        self.assertIn("impossible_subtraction", repair_bank.gate_row(row))
        worded = item(question="25 dan 44 ni olib tashlang.", options=["19", "29", "39", "49"])
        self.assertIn("impossible_subtraction", repair_bank.gate_row(worded))

    def test_picture_reference_without_picture_is_rejected(self):
        row = item(question="15-rasmda tasvirlangan barcha nurlarni ayting va yozing.")
        self.assertIn("needs_image", repair_bank.gate_row(row))
        self.assertEqual([], repair_bank.gate_row(row, allow_image_ref=True))


class DistractorRebuildTests(SimpleTestCase):
    def test_wide_numeric_spread_is_rebuilt_without_touching_the_answer(self):
        row = item(question="100 km/soat tezlik bilan 3 soat yurgan avtomobil qancha masofa bosib o'tadi?",
                   options=["103", "3", "300", "100"], answer_index=2)
        fixed, changes = repair_bank.repair_row(row)
        self.assertIn("distractors", changes)
        self.assertEqual("300", fixed["options"][fixed["answer_index"]])
        values = sorted(float(value.replace(",", ".")) for value in fixed["options"])
        self.assertLessEqual(values[-1] / values[0], repair_bank.MAX_NUMERIC_RATIO)
        self.assertEqual(3, len({value for value in fixed["options"] if value != "300"}))
        self.assertEqual("rebuilt_near_miss", fixed["distractor_source"])
        self.assertEqual(3, len(fixed["distractor_analysis"]))
        self.assertFalse([tag for tag in fixed["tags"] if str(tag).startswith("d1=")])

    def test_negative_algebra_options_are_left_alone(self):
        row = item(question="7(x +9) +9 = 3x tenglamani yeching.",
                   options=["-1", "-16", "-10", "-18"], answer_index=3)
        fixed, changes = repair_bank.repair_row(row)
        self.assertNotIn("distractors", changes)
        self.assertEqual(["-1", "-16", "-10", "-18"], fixed["options"])
