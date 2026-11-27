"""Formula families: registration, determinism and independent recompute."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import contracts, formula, registry, rng as item_rng  # noqa: E402

FORMULA_SUBJECTS = ("fizika", "kimyo", "astronomiya", "geografiya", "biologiya")


def make_item(tags, answer, algorithm="fizika-10"):
    return contracts.Item(
        subject="fizika", algorithm=algorithm, grade=7,
        question="F = 50 N, S = 2,5 m² bo'lsa bosim qancha?",
        options=("20", "125", "22.5", "0.05"), answer_index=0,
        explanation="Bosim = F / S = 50 / 2,5 = 20 Pa.",
        evidence=contracts.Evidence(book="7-sinf_Fizika", page=98, quote="Bosim kuchning yuzaga nisbatiga teng."),
        tags=tags)


class FormulaRegistryTests(SimpleTestCase):
    def test_every_formula_subject_has_twenty_validated_algorithms(self):
        for subject in FORMULA_SUBJECTS:
            with self.subTest(subject=subject):
                registry.load_subject(subject)
                entries = registry.algorithms_for(subject)

                self.assertGreaterEqual(len(entries), 20)
                self.assertEqual([f"{subject}-{index:02d}" for index in range(1, 21)],
                                 [entry.code for entry in entries][:20])
                for entry in entries:
                    self.assertIsNotNone(entry.validator, entry.code)

    def test_builder_is_deterministic_per_seed(self):
        registry.load_subject("fizika")
        entry = registry.algorithms_for("fizika")[0]
        first = entry.builder(item_rng.rng_for("t", "fizika", entry.code, "", {}))
        second = entry.builder(item_rng.rng_for("t", "fizika", entry.code, "", {}))

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_generated_items_pass_contract_and_recompute(self):
        for subject in FORMULA_SUBJECTS:
            registry.load_subject(subject)
            for entry in registry.algorithms_for(subject):
                item = entry.builder(item_rng.rng_for("check", subject, entry.code, "", {}))
                contracts.validate_item(item, recompute=entry.validator)
                self.assertEqual(4, len(set(item.options)), entry.code)
                self.assertEqual(4, len(item.options), entry.code)
                self.assertGreaterEqual(item.evidence.page, 1)
                self.assertNotIn("  ", item.question)


class FormulaValidatorTests(SimpleTestCase):
    def test_fraction_symbol_values_are_accepted(self):
        item = make_item(("fx=F/S", "vals=F=50,S=2.5"), "20")

        self.assertEqual("20", formula.validate_family_item(item))

    def test_wrong_answer_is_caught(self):
        item = make_item(("fx=F/S", "vals=F=50,S=5"), "20")

        with self.assertRaises(contracts.ItemError):
            contracts.validate_item(item, recompute=formula.validate_family_item)

    def test_missing_formula_tag_is_rejected(self):
        with self.assertRaises(contracts.ItemError):
            formula.validate_family_item(make_item(("vals=F=50,S=5"), "10"))

    def test_unknown_symbol_is_rejected(self):
        with self.assertRaises(contracts.ItemError):
            formula.validate_family_item(make_item(("fx=F/S", "vals=F=50"), "10"))
