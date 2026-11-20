"""Tests for the physics knowledge graph builder."""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOL_PATH = Path(__file__).resolve().parents[1] / "content" / "tools" / "build_knowledge_graph.py"

SOURCE = """<<<PAGE 1>>>
Tezlik deb ataladi: jismning vaqt birligi ichida bosib o'tgan yo'liga son jihatdan
teng bo'lgan kattalikka chiziqli tezlik deyiladi.
Nyutonning ikkinchi qonuni quyidagicha yoziladi.
F = ma
Erkin tushish tezlanishi g = 9,8 m/s² ga teng.
1. Magnit oqimining birligini ko'rsating. A) Tesla; B) Veber; C) Amper; D) Ersted.
<<<PAGE 2>>>
I bobni yakunlash yuzasidan test savollari
<<<PAGE 3>>>
Moddaning solishtirma issiqlik sig'imi kattalikka ega.
"""

TOPICS = [
    {"number": 1, "title": "Kinematika", "book_page": 1, "chapter": "KIRISH", "text": "matn " * 40},
    {"number": 2, "title": "Dinamika", "book_page": 2, "chapter": "KIRISH", "text": "matn " * 40},
]


def fact(kind: str, **fields) -> dict:
    record = {"kind": kind, "page": 1, "evidence": "iqtibos matni darslikdan", "book": "10-sinf_Fizika"}
    record.update(fields)
    return record


FACTS = {
    "definition": [
        fact("definition", term="chiziqli tezlik", definition="Kattalikka chiziqli tezlik deyiladi."),
        fact("definition", term="burchak tezlik", definition="Burchakning vaqtga nisbati burchak tezlik deyiladi."),
        fact("definition", term="inersiya", definition="Jismning holatini saqlash xossasi inersiya deyiladi."),
        fact("definition", term="kuch", definition="Jismlar orasidagi o'zaro ta'sir kuch deyiladi."),
    ],
    "quantity": [fact("quantity", name="chiziqli tezlik", description="tezlik", unit="m/s")],
    "unit": [fact("unit", name="metr", symbol="m", equivalence="1 m = 100 sm")],
    "formula": [fact("formula", lhs="F", rhs="ma", expression="F = ma")],
    "law": [fact("law", name="Nyutonning ikkinchi qonuni", statement="Nyutonning ikkinchi qonuni F = ma")],
    "scientist": [fact("scientist", name="Nyuton", statement="Nyuton qonunlari")],
    "device": [fact("device", name="Dinamometr", usage="kuchni o'lchaydi")],
    "constant": [fact("constant", symbol="g", value="9,8", unit="m/s²")],
    "mcq": [fact("mcq", number="1", question="Birlikni ko'rsating?",
                 options=["A) Tesla", "B) Veber", "C) Amper", "D) Ersted"])],
    "application": [fact("application", statement="Dinamometr kuchni o'lchaydi")],
}


def load_tool():
    spec = importlib.util.spec_from_file_location("content_kg", TOOL_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NumberParsingTests(SimpleTestCase):
    def setUp(self):
        self.kg = load_tool()

    def test_plain_and_comma_decimals(self):
        self.assertEqual(self.kg.parse_number("9,8")["value"], 9.8)
        self.assertIsNone(self.kg.parse_number("abc")["value"])

    def test_power_of_ten_forms(self):
        self.assertTrue(math.isclose(self.kg.parse_number("6,022\u00b710\u00b2\u00b3")["value"], 6.022e23, rel_tol=1e-9))
        self.assertTrue(math.isclose(self.kg.parse_number("3,1 10-26")["value"], 3.1e-26, rel_tol=1e-9))

    def test_si_conversion(self):
        self.assertEqual(self.kg.to_si(5.0, "km"), {"si_unit": "m", "si_value": 5000.0})
        self.assertEqual(self.kg.to_si(36.0, "km/soat")["si_unit"], "m/s")
        self.assertEqual(self.kg.to_si(1.0, "nonsense"), {})


class GraphTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load_tool()
        cls.tmp = TemporaryDirectory()
        root = Path(cls.tmp.name)
        # 10-sinf — matn qatlami bor kitob: OCR kitoblarda savol chiqmaydi (RULES.md R2)
        cls.book = root / "10-sinf_Fizika"
        (cls.book / "source").mkdir(parents=True)
        (cls.book / "facts").mkdir()
        (cls.book / "source" / "Fizika.txt").write_text(SOURCE, encoding="utf-8")
        (cls.book / "source" / "topics.json").write_text(json.dumps(TOPICS, ensure_ascii=False), encoding="utf-8")
        for kind, items in FACTS.items():
            payload = {"book": cls.book.name, "kind": kind, "count": len(items), "items": items}
            (cls.book / "facts" / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        cls.entities, cls.relations, cls.seeds, cls.stats = cls.kg.process_book(cls.book, "fizika")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def entities_of(self, kind: str) -> list[dict]:
        return [e for e in self.entities if e["kind"] == kind]

    def test_entities_have_ids_topic_and_evidence(self):
        quantity = self.entities_of("quantity")[0]

        self.assertTrue(quantity["id"].startswith("10-sinf-fizika:quantity:"))
        self.assertEqual(quantity["topic"], 1)
        self.assertTrue(quantity["evidence"])

    def test_constant_is_normalized(self):
        constant = [e for e in self.entities_of("constant") if e["data"].get("symbol") == "g"][0]

        self.assertAlmostEqual(constant["data"]["value"], 9.8)
        self.assertEqual(constant["data"]["si_unit"], "m/s\u00b2")

    def test_formula_links_to_quantity_by_symbol(self):
        links = [r for r in self.relations if r["type"] == "formula_quantity"]

        self.assertTrue(links)
        self.assertTrue(any(r.get("symbol") in {"F", "m", "a"} for r in links))

    def test_law_links_to_scientist_and_topic(self):
        types = {r["type"] for r in self.relations}

        self.assertIn("law_scientist", types)
        self.assertIn("in_topic", types)

    def test_chapter_derived_from_end_of_chapter_marker(self):
        self.assertGreaterEqual(self.stats["topics"], 1)
        self.assertTrue(all(e["chapter"] for e in self.entities_of("quantity")))

    def test_seeds_are_answerable(self):
        templates = {s["template"] for s in self.seeds}

        self.assertIn("term_definition", templates)
        self.assertIn("book_mcq", templates)
        for seed in self.seeds:
            if seed["template"] == "book_mcq":
                continue
            self.assertEqual(len(seed["options"]), 4)
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])
            self.assertTrue(seed["evidence"])

    def test_outputs_written_to_knowledge_dir(self):
        for name in ("entities.jsonl", "relations.jsonl", "seeds.jsonl", "quiz_items.jsonl", "stats.json"):
            self.assertTrue((self.book / "knowledge" / name).exists(), name)
