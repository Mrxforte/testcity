"""Tests for structured data extraction from physics textbook text."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOL_PATH = Path(__file__).resolve().parents[1] / "content" / "tools" / "extract_physics_facts.py"

SAMPLE = """<<<PAGE 1>>>
Tezlik deb ataladi: jismning vaqt birligi ichida bosib o'tgan yo'liga son jihatdan teng bo'lgan
kattalikka chiziqli tezlik deyiladi.
Nyutonning ikkinchi qonuni quyidagicha yoziladi.
F = ma
Erkin tushish tezlanishi g = 9,8 m/s² ga teng.
Ishning SI dagi birligi Joul (J).
   = + t + um .
1.3-rasm. Jismning vertikal harakati
1-jadval. Kuchlarning turlari
Laboratoriya ishi: Mayatnik yordamida tezlanishni aniqlash
<<<PAGE 2>>>
1-masala. Jism 5 m yo'lni 2 s da bosib o'tdi. Tezligini toping.
Berilgan: s = 5 m
Javob: 2,5 m/s
1820-yilda daniyalik olim Ersted tokning magnit ta'sirini aniqladi.
Amaliy topshiriq: Kitobingizning bir varag'i qalinligini aniqlang.
1. Magnit oqimining birligini ko'rsating. A) Tesla; B) Veber; C) Amper; D) Ersted.
"""


def load_tool():
    spec = importlib.util.spec_from_file_location("content_extract_physics", TOOL_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PhysicsFactsTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tool = load_tool()
        cls.tmp = TemporaryDirectory()
        src = Path(cls.tmp.name) / "Fizika.txt"
        src.write_text(SAMPLE, encoding="utf-8")
        cls.records = cls.tool.build(cls.tool.load_pages(src), "test-book")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def kinds(self, kind: str) -> list[dict]:
        return self.records.get(kind, [])

    def test_definitions_carry_term_and_evidence(self):
        items = self.kinds("definition")

        self.assertTrue(items)
        self.assertIn("chiziqli tezlik", [item["term"] for item in items])
        for item in items:
            self.assertIn(item["evidence"], self.tool.clean(SAMPLE))

    def test_quantities_are_derived_from_definitions(self):
        names = [item["name"] for item in self.kinds("quantity")]

        self.assertIn("chiziqli tezlik", names)

    def test_symbolic_formula_kept_and_broken_line_dropped(self):
        expressions = [item["expression"] for item in self.kinds("formula")]

        self.assertIn("F = ma", expressions)
        self.assertFalse([expr for expr in expressions if expr.startswith("=") or "+ t +" in expr])

    def test_constant_law_unit_figure_table_and_lab(self):
        self.assertEqual(self.kinds("constant")[0]["symbol"], "g")
        self.assertEqual(self.kinds("constant")[0]["value"], "9,8")
        self.assertTrue(any("Nyuton" in item["name"] for item in self.kinds("law")))
        self.assertTrue(any(item["name"] == "Joul" for item in self.kinds("unit")))
        self.assertEqual(self.kinds("figure")[0]["number"], "1.3")
        self.assertEqual(self.kinds("table")[0]["number"], "1")
        self.assertIn("Mayatnik", self.kinds("lab_work")[0]["title"])

    def test_problem_keeps_statement_and_answer(self):
        problem = self.kinds("problem")[0]

        self.assertEqual(problem["number"], "1")
        self.assertIn("Tezligini toping", problem["statement"])
        self.assertIn("2,5 m/s", problem["answer"])

    def test_book_test_question_and_options(self):
        mcq = self.kinds("mcq")[0]

        self.assertIn("birligini ko'rsating", mcq["question"])
        self.assertEqual(len(mcq["options"]), 4)
        self.assertTrue(mcq["options"][0].startswith("A) "))

    def test_history_year_and_task(self):
        self.assertEqual(self.kinds("history")[0]["year"], "1820")
        self.assertIn("qalinligini aniqlang", self.kinds("task")[0]["task"])

    def test_every_record_has_page_and_evidence(self):
        for kind, items in self.records.items():
            for item in items:
                self.assertEqual(item["kind"], kind)
                self.assertIn("page", item)
                self.assertTrue(item["evidence"])
