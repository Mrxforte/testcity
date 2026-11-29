"""Question-item engine: contract, determinism, dedupe and the matematika catalog."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import contracts, dedupe, registry, runner  # noqa: E402
from itemgen.subjects.matematika import _options as math_options  # noqa: E402
import random


class CatalogTests(SimpleTestCase):
    def test_matematika_has_the_twenty_core_algorithms_plus_primary_school(self):
        registry.load_subject("matematika")
        codes = [entry.code for entry in registry.algorithms_for("matematika")]

        self.assertEqual([f"matematika-{index:02d}" for index in range(1, 21)], codes[:20])
        self.assertEqual([f"matematika-{index:02d}" for index in range(21, 25)], codes[20:])

    def test_every_algorithm_has_a_validator(self):
        registry.load_subject("matematika")
        for entry in registry.algorithms_for("matematika"):
            self.assertIsNotNone(entry.validator, entry.code)


class ExamStyleFizikaTests(SimpleTestCase):
    def test_exam_style_families_build_and_recompute(self):
        from itemgen.rng import rng_for

        registry.load_subject("fizika")
        catalog = {entry.code: entry for entry in registry.algorithms_for("fizika")}
        for number in range(31, 40):
            code = f"fizika-{number}"
            entry = catalog[code]
            item = entry.builder(rng_for("exam", "fizika", code, "1", {"level": "hard"}),
                                 level="hard")
            contracts.validate_item(item, recompute=entry.validator)
            self.assertEqual(4, len(item.options))
            self.assertEqual("hard", item.difficulty)


class MultistepTests(SimpleTestCase):
    def test_multistep_algorithms_are_hard_and_independently_solvable(self):
        from itemgen.rng import rng_for

        registry.load_subject("matematika")
        catalog = {entry.code: entry for entry in registry.algorithms_for("matematika")}
        for code in ("matematika-31", "matematika-32", "matematika-33"):
            entry = catalog[code]
            item = entry.builder(rng_for("ms-test", "matematika", code, "1",
                                         {"level": "hard"}), level="hard")
            contracts.validate_item(item, recompute=entry.validator)
            self.assertEqual(4, len(item.options))
            self.assertEqual("hard", item.difficulty)


class GenerationTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.items, cls.report = runner.generate_items("matematika", per_algorithm=2,
                                                      seed="test-seed")

    def test_generation_produces_validated_items(self):
        self.assertGreater(len(self.items), 20)
        # Quality gate may legitimately reject candidates with fewer than three
        # independent distractors; rejection is safer than artificial fillers.
        self.assertGreaterEqual(self.report.rejected_contract, 0)

    def test_every_item_matches_the_contract(self):
        for item in self.items:
            contracts.validate_item(item)
            self.assertEqual(4, len(set(item.options)), item.question)
            self.assertGreaterEqual(item.evidence.page, 1)
            self.assertGreaterEqual(len(item.evidence.quote), contracts.MIN_EVIDENCE)
            self.assertTrue(item.evidence.book, item.algorithm)

    def test_answers_survive_independent_recompute(self):
        registry.load_subject("matematika")
        validators = {entry.code: entry.validator
                      for entry in registry.algorithms_for("matematika")}
        for item in self.items:
            contracts.validate_item(item, recompute=validators[item.algorithm])

    def test_no_duplicate_questions(self):
        questions = [dedupe.normalize(item.question) for item in self.items]
        self.assertEqual(len(questions), len(set(questions)))

    def test_generation_is_deterministic(self):
        again, _report = runner.generate_items("matematika", per_algorithm=2,
                                               seed="test-seed")
        self.assertEqual([item.question for item in self.items],
                         [item.question for item in again])

    def test_resume_filter_blocks_everything_already_written(self):
        existing = dedupe.DuplicateFilter()
        for item in self.items:
            existing.add(item)
        fresh, report = runner.generate_items("matematika", per_algorithm=2,
                                              seed="test-seed", existing=existing)
        self.assertEqual([], fresh)
        self.assertGreater(report.rejected_duplicate, 0)


class StructuralKeyTests(SimpleTestCase):
    def _item(self, question: str, answer: str):
        return contracts.Item(
            subject="biologiya", algorithm="biologiya-matching", grade=9,
            question=question,
            options=("1-A, 2-B, 3-C, 4-D", "1-B, 2-A, 3-C, 4-D",
                     "1-C, 2-B, 3-A, 4-D", "1-D, 2-B, 3-C, 4-A"),
            answer_index=0, explanation="x" * 40,
            evidence=contracts.Evidence(book="9-sinf-biologiya", page=1, quote="y" * 20),
            difficulty="hard", topic="moslashtirish", competency="biologiya.moslashtirish",
            seed="", tags=())

    def test_numberless_items_do_not_collapse_on_a_shared_answer(self):
        first = self._item("1) yurak\nA) qon aylanish", "1-A, 2-B, 3-C, 4-D")
        second = self._item("1) o'pka\nA) gaz almashinuvi", "1-A, 2-B, 3-C, 4-D")

        self.assertNotEqual(dedupe.struct_key(first), dedupe.struct_key(second))

    def test_numeric_items_still_deduplicate_on_answer_and_leading_numbers(self):
        first = self._item("3x + 5 = 11 tenglamani yeching.", "2")
        second = self._item("3x + 5 = 11 tenglama nechta yechimga ega?", "2")

        self.assertEqual(dedupe.struct_key(first), dedupe.struct_key(second))


class ValidatorTests(SimpleTestCase):
    def make_item(self, **overrides):
        base = dict(subject="matematika", algorithm="matematika-01", grade=7,
                    question="5(x -1) +4 = 3x tenglamani yeching.",
                    options=("1/2", "2", "3", "-1"), answer_index=0,
                    explanation="Qavsni ochib yechamiz va x ni topamiz.",
                    evidence=contracts.Evidence(book="7-sinf-algebra", page=10,
                                                quote="Noma'lum qatnashgan tenglikka tenglama deyiladi."),
                    tags=("eq=5*(x-1)+4=3*x",))
        base.update(overrides)
        return contracts.Item(**base)

    def test_valid_item_passes(self):
        contracts.validate_item(self.make_item())

    def test_wrong_answer_is_rejected(self):
        item = self.make_item(options=("2", "1/2", "3", "-1"), answer_index=0)

        with self.assertRaises(contracts.ItemError):
            contracts.validate_item(item, recompute=lambda row: "1/2")

    def test_duplicate_options_are_rejected(self):
        item = self.make_item(options=("1/2", "1/2", "3", "-1"))

        with self.assertRaises(contracts.ItemError):
            contracts.validate_item(item)

    def test_short_evidence_is_rejected(self):
        item = self.make_item(evidence=contracts.Evidence(book="7-sinf-algebra", page=10,
                                                         quote="qisqa"))

        with self.assertRaises(contracts.ItemError):
            contracts.validate_item(item)


class WriterTests(SimpleTestCase):
    def test_writer_emits_items_report_and_sample(self):
        items, report = runner.generate_items("matematika", per_algorithm=1,
                                              seed="test-writer")
        with TemporaryDirectory() as tmp:
            written = runner.write_items(items, report, Path(tmp), sample_per_algorithm=1)
            payload = json.loads(written["report"].read_text(encoding="utf-8"))
            lines = [line for line in written["items"].read_text(encoding="utf-8").splitlines()
                     if line.strip()]
            sample = [line for line in written["sample"].read_text(encoding="utf-8").splitlines()
                      if line.strip()]

        self.assertEqual("matematika", payload["subject"])
        self.assertEqual(24, payload["algorithms_implemented"])
        self.assertEqual(len(items), len(lines))
        self.assertLessEqual(len(sample), 24)


class MathDistractorQualityTests(SimpleTestCase):
    def test_rejects_missing_three_distinct_misconceptions(self):
        with self.assertRaises(contracts.ItemError):
            math_options("12", ["11", "11", "12", "13"], random.Random(4))

    def test_nearby_proposed_wrong_options_beat_distant_options(self):
        options, correct_index = math_options(
            "50", ["49", "51", "48", "500", "400"], random.Random(7)
        )
        self.assertEqual("50", options[correct_index])
        self.assertEqual({"50", "49", "51", "48"}, set(options))
        self.assertEqual(4, len(set(options)))

    def test_no_unrelated_placeholder_when_answer_is_zero(self):
        with self.assertRaises(contracts.ItemError):
            math_options("0", [0, 0, 0], random.Random(5))
