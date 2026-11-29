"""Generic fact-cloze items: every subject with a facts layer can produce items."""
from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]
TOOLS = BASE_DIR / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio  # noqa: E402
from itemgen import facts  # noqa: E402
from itemgen.contracts import ItemError, validate_item  # noqa: E402
from itemgen.rng import rng_for  # noqa: E402

GOOD = ("Oila to'g'risidagi qonun hujjatlari oila a'zolarining huquqlarini belgilaydi "
        "va ularni himoya qiladi.")


class FactFilterTests(SimpleTestCase):
    def _load(self, rows) -> list:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "concept.json"
            jsonio.write_json(path, {"kind": "concept", "items": rows})
            return facts._facts_from(path, "huquq")

    def test_usable_fact_keeps_name_statement_book_and_page(self):
        loaded = self._load([{"name": "qonun", "statement": GOOD, "book": "11-sinf-huquq",
                              "page": 8, "grade": 11, "kind": "concept"}])

        self.assertEqual(1, len(loaded))
        self.assertEqual("qonun", loaded[0].name)
        self.assertEqual(11, loaded[0].grade)

    def test_noisy_facts_are_rejected(self):
        rows = [
            {"name": "qonun", "statement": "Файл/Сохрани/ть — ______ nomi", "book": "b", "page": 1},
            {"name": "qonun", "statement": "Juda qisqa gap.", "book": "b", "page": 1},
            {"name": "", "statement": GOOD, "book": "b", "page": 1},
            {"name": "qonun", "statement": GOOD, "book": "", "page": 1},
            {"name": "qonun", "statement": GOOD, "book": "b", "page": 0},
        ]

        self.assertEqual([], self._load(rows))

    def test_name_must_appear_in_the_statement(self):
        loaded = self._load([{"name": "konstitutsiya", "statement": GOOD, "book": "b", "page": 3}])

        self.assertEqual([], loaded)


class FactItemTests(SimpleTestCase):
    def _fact(self):
        return facts.Fact(subject="huquq", kind="concept", name="qonun", statement=GOOD,
                          book="11-sinf-davlat-va-huquq", page=8, grade=11)

    def test_cloze_blanks_the_term(self):
        blanked = facts.cloze_statement(self._fact())

        self.assertIn("______", blanked)
        self.assertNotIn("qonun", blanked)

    def test_item_has_four_options_and_true_option_proven_by_quote(self):
        item = facts.build_item(self._fact(), ["burch", "modda", "majburiyat"],
                                rng_for("t", "huquq", "huquq-facts", "", {}))

        validate_item(item, recompute=lambda entry: entry.tags[0].split("=", 1)[1])
        self.assertEqual(4, len(item.options))
        self.assertEqual("qonun", item.answer)
        self.assertIn("qonun", item.evidence.quote)

    def test_three_distractors_are_required(self):
        with self.assertRaises(ItemError):
            facts.build_item(self._fact(), ["burch"], rng_for("t", "huquq", "huquq-facts", "", {}))

    def test_options_are_unique_case_insensitively(self):
        with self.assertRaises(ItemError):
            facts.build_item(self._fact(), ["burch", "Burch", "modda", "Modda"],
                             rng_for("t", "huquq", "huquq-facts", "", {}))

        item = facts.build_item(self._fact(), ["burch", "Burch", "modda", "majburiyat"],
                                rng_for("t", "huquq", "huquq-facts", "", {}))
        lowered = [option.lower() for option in item.options]
        self.assertEqual(len(lowered), len(set(lowered)))
        self.assertEqual(4, len(item.options))

