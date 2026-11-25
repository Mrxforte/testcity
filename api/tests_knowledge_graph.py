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


MATH_SOURCE = """<<<PAGE 1>>>
1-§. Natural sonlar
Narsalarni sanashda ishlatiladigan sonlar natural sonlar deb ataladi.
2-§. Kasrlar
Butun son va kasr qismidan iborat son aralash kasr deb ataladi.
3-§. Amallar
Qoida: yig'indi qo'shiluvchilarning o'rnini almashtirishdan o'zgarmaydi.
x + 200 = 500
1. Masalani yeching: 356 400 km necha metr?
"""

MATH_TOPICS = [
    {"number": 1, "title": "Natural sonlar", "book_page": 1, "chapter": "", "text": "matn " * 30},
]

MATH_FACTS = {
    "section": [
        {"kind": "section", "page": 1, "book": "5-sinf-matematika", "evidence": "1. Natural sonlar",
         "title": "Natural sonlar", "number": "1"},
        {"kind": "section", "page": 1, "book": "5-sinf-matematika", "evidence": "2. Kasrlar",
         "title": "Kasrlar", "number": "2"},
        {"kind": "section", "page": 1, "book": "5-sinf-matematika", "evidence": "3. Amallar",
         "title": "Amallar", "number": "3"},
    ],
    "definition": [
        {"kind": "definition", "page": 1, "evidence": "Narsalarni sanashda ishlatiladigan sonlar natural sonlar deb ataladi.",
         "term": "natural sonlar", "definition": "Narsalarni sanashda ishlatiladigan sonlar natural sonlar deb ataladi."},
        {"kind": "definition", "page": 1, "evidence": "Butun son va kasr qismidan iborat son aralash kasr deb ataladi.",
         "term": "aralash kasr", "definition": "Butun son va kasr qismidan iborat son aralash kasr deb ataladi."},
        {"kind": "definition", "page": 1, "evidence": "Faqat o'ziga va birga bo'linadigan son tub son deb ataladi.",
         "term": "tub son", "definition": "Faqat o'ziga va birga bo'linadigan son tub son deb ataladi."},
        {"kind": "definition", "page": 1, "evidence": "Birdan katta va tub bo'lmagan son murakkab son deb ataladi.",
         "term": "murakkab son", "definition": "Birdan katta va tub bo'lmagan son murakkab son deb ataladi."},
        {"kind": "definition", "page": 1, "evidence": "O'nlik yozuvda vergul bilan ajratilgan son o'nli kasr deb ataladi.",
         "term": "o'nli kasr", "definition": "O'nlik yozuvda vergul bilan ajratilgan son o'nli kasr deb ataladi."},
    ],
    "rule": [
        {"kind": "rule", "page": 1, "evidence": "Qoida: yig'indi qo'shiluvchilarning o'rnini almashtirishdan o'zgarmaydi.",
         "rule": "qoida", "statement": "Qoida: yig'indi qo'shiluvchilarning o'rnini almashtirishdan o'zgarmaydi."},
    ],
    "formula": [
        {"kind": "formula", "page": 1, "evidence": "x + 200 = 500", "expression": "x + 200 = 500",
         "lhs": "x + 200", "rhs": "500"},
    ],
    "unit": [
        {"kind": "unit", "page": 1, "evidence": "356 400 km necha metr?", "value": "356400", "unit": "km"},
    ],
}

LANGUAGE_SOURCE = """<<<PAGE 1>>>
Unit 1. All about me
My favourite sport is football.
<<<PAGE 2>>>
Unit 2. My family
Present simple: I go to school every day.
"""

LANGUAGE_TOPICS = [
    {"number": 1, "title": "All about me", "book_page": 1, "chapter": "", "text": "matn " * 30},
    {"number": 2, "title": "My family", "book_page": 2, "chapter": "", "text": "matn " * 30},
]

LANGUAGE_FACTS = {
    "section": [
        {"kind": "section", "page": 1, "book": "5-sinf-ingliz-tili", "evidence": "1. All about me",
         "title": "All about me", "number": "1"},
        {"kind": "section", "page": 2, "book": "5-sinf-ingliz-tili", "evidence": "2. My family",
         "title": "My family", "number": "2"},
        {"kind": "section", "page": 2, "book": "5-sinf-ingliz-tili", "evidence": "3. My friends",
         "title": "My friends", "number": "3"},
        {"kind": "section", "page": 2, "book": "5-sinf-ingliz-tili", "evidence": "4. My school",
         "title": "My school", "number": "4"},
    ],
    "vocabulary": [
        {"kind": "vocabulary", "page": 1, "evidence": "football — futbol", "word": "football",
         "translation": "futbol"},
    ],
    "grammar_rule": [
        {"kind": "grammar_rule", "page": 2, "evidence": "Present simple: I go to school every day.",
         "rule": "Present simple", "statement": "I go to school every day."},
    ],
    "exercise": [
        {"kind": "exercise", "page": 1, "evidence": "1. Write about your family.",
         "task": "Write about your family.", "number": "1"},
    ],
}


def write_book(root: Path, name: str, source_name: str, source: str,
               topics: list[dict], facts: dict) -> Path:
    book = root / name
    (book / "source").mkdir(parents=True)
    (book / "facts").mkdir()
    (book / "source" / source_name).write_text(source, encoding="utf-8")
    (book / "source" / "topics.json").write_text(json.dumps(topics, ensure_ascii=False), encoding="utf-8")
    for kind, items in facts.items():
        payload = {"book": name, "kind": kind, "count": len(items), "items": items}
        (book / "facts" / f"{kind}.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return book


class StructuralSubjectGraphTests(SimpleTestCase):
    """build_knowledge_graph.py must cover problem_solving and skill_language books."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load_tool()
        cls.tmp = TemporaryDirectory()
        cls.root = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def test_problem_subject_builds_terms_and_seeds(self):
        book = write_book(self.root, "5-sinf-matematika", "Matematika.txt",
                          MATH_SOURCE, MATH_TOPICS, MATH_FACTS)

        entities, relations, seeds, stats = self.kg.process_book(book, "matematika")

        kinds = {entity["kind"] for entity in entities}
        self.assertIn("term", kinds)
        self.assertIn("section", kinds)
        self.assertIn("unit", kinds)
        templates = {seed["template"] for seed in seeds}
        self.assertIn("term_definition", templates)
        self.assertGreater(stats["relations"], 0)
        for seed in seeds:
            self.assertEqual(4, len(seed["options"]))
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])

    def test_language_subject_builds_graph_and_topic_seed(self):
        book = write_book(self.root, "5-sinf-ingliz-tili", "Ingliz-tili.txt",
                          LANGUAGE_SOURCE, LANGUAGE_TOPICS, LANGUAGE_FACTS)

        entities, relations, seeds, stats = self.kg.process_book(book, "ingliz-tili")

        kinds = {entity["kind"] for entity in entities}
        self.assertIn("vocabulary", kinds)
        self.assertIn("rule", kinds)
        self.assertEqual({"rule_topic"}, {seed["template"] for seed in seeds})
        self.assertGreater(stats["entities"], 0)

    def test_glyph_cipher_source_is_rejected(self):
        cipher = "".join(chr(code) for code in (1, 2, 3, 4, 5, 6, 7, 8, 14, 15, 16, 17)) * 40
        book = write_book(self.root, "5-sinf-broken", "Broken.txt",
                          f"<<<PAGE 1>>>\n{cipher}\n", MATH_TOPICS, MATH_FACTS)

        with self.assertRaises(self.kg.BrokenSource):
            self.kg.process_book(book, "matematika")
