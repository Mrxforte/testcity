"""Tests for chemistry fact extraction and the chemistry knowledge graph."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[1] / "content" / "tools"

SAMPLE = """<<<PAGE 5>>>
8 SINF KIMYO
OKSIDLAR
Biri kislorod bo'lgan murakkab moddalar oksidlar deyiladi.
HCl — vodorod xlorid, H2SO4 — sulfat kislota.
NaCl — natriy xlorid, KOH — kaliy gidroksid, CaO — kaltsiy oksid.
Temir (Fe) metallar qatoriga kiradi.
AlCl3 + 3NaOH → Al(OH)3↓ + 3NaCl;
Na+ ioni va Cl− ioni eritmada bo'ladi.
Suv 100 °C da qaynaydi, rangsiz suyuqlik.
BKM elementlari. Oksidlar, kislotalar, asoslar, tuzlar
1. Amfoter oksidlarga misollar keltiring?
Javob: Zn(OH)2 suvda erimaydi.
<<<PAGE 6>>>
Nima uchun oksidlar hosil bo'ladi? Qanday oksidlar bor?
"""


def load(module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, TOOLS / f"{module_name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ChemistryExtractionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.chem = load("extract_chemistry_facts")
        cls.tmp = TemporaryDirectory()
        path = Path(cls.tmp.name) / "Kimyo.txt"
        path.write_text(SAMPLE, encoding="utf-8")
        cls.grouped = cls.chem.build(cls.chem.load_pages(path), "8-sinf_Kimyo", 8)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def kind(self, name: str) -> list[dict]:
        return self.grouped.get(name, [])

    def test_formula_validation_rejects_words_and_roman_numerals(self):
        self.assertTrue(self.chem.valid_formula("H2SO4"))
        self.assertTrue(self.chem.valid_formula("Al(OH)3"))
        self.assertFalse(self.chem.valid_formula("ISBN"))
        self.assertFalse(self.chem.valid_formula("VII"))

    def test_equation_parses_species_and_strips_decorations(self):
        equations = {item["equation"] for item in self.kind("equation")}

        self.assertIn("AlCl3 + NaOH = Al(OH)3 + NaCl", equations)

    def test_substance_pairs(self):
        pairs = {(item["formula"], item["name"]) for item in self.kind("substance")}

        self.assertIn(("HCl", "vodorod xlorid"), pairs)
        self.assertIn(("H2SO4", "sulfat kislota"), pairs)

    def test_element_pair(self):
        elements = {(item["symbol"], item["name"]) for item in self.kind("element")}

        self.assertIn(("Fe", "temir"), elements)
        self.assertTrue(all(item.get("z") for item in self.kind("element")))

    def test_ions_require_attached_charge(self):
        ions = self.kind("ion")

        self.assertTrue(any(item.get("formula") == "Na" and item.get("charge") == "+" for item in ions))

    def test_questions_are_not_definitions(self):
        for item in self.kind("definition"):
            self.assertNotIn("?", item["definition"])

    def test_key_terms_from_bkm(self):
        terms = {item["term"] for item in self.kind("key_term")}

        self.assertIn("Oksidlar", terms)
        self.assertIn("tuzlar", terms)

    def test_every_record_has_page_and_evidence(self):
        for name, items in self.grouped.items():
            for item in items:
                self.assertEqual(item["kind"], name)
                self.assertIn("page", item)
                self.assertTrue(item["evidence"])


class PeriodicReferenceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.table = cls.kg.load_periodic_table()

    def test_reference_has_all_118_elements(self):
        self.assertEqual(len(self.table), 118)

    def test_numbers_and_symbols_are_unique_and_ordered(self):
        numbers = [entry["z"] for entry in self.table]
        symbols = [entry["symbol"] for entry in self.table]

        self.assertEqual(numbers, list(range(1, 119)))
        self.assertEqual(len(set(symbols)), 118)
        self.assertTrue(all(entry["name_uz"] for entry in self.table))

    def test_known_rows(self):
        by_symbol = {entry["symbol"]: entry for entry in self.table}

        self.assertEqual(by_symbol["Fe"]["name_uz"], "temir")
        self.assertEqual(by_symbol["Fe"]["z"], 26)
        self.assertEqual(by_symbol["Au"]["name_uz"], "oltin")
        self.assertEqual(by_symbol["Og"]["category"], "noble_gas")
        self.assertEqual(by_symbol["U"]["category"], "actinide")

    def test_reference_entities_and_seeds_are_labelled_as_reference(self):
        nodes = self.kg.build_reference_entities()
        seeds = self.kg.build_reference_seeds(nodes)

        self.assertEqual(len(nodes), 118)
        self.assertTrue(all(node["quality"] == "reference" for node in nodes))
        self.assertEqual({seed["template"] for seed in seeds},
                         {"element_name", "element_symbol", "element_number"})
        self.assertEqual(len(seeds), 118 * 3)
        for seed in seeds:
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])

    def test_unmentioned_elements_get_no_questions(self):
        nodes = self.kg.build_reference_entities()
        seeds = self.kg.build_reference_seeds(nodes, allowed_symbols={"Fe", "Au"})
        expected = {node["id"] for node in nodes if node["data"]["symbol"] in {"Fe", "Au"}}

        self.assertEqual({seed["entity"] for seed in seeds}, expected)
        self.assertEqual(len(seeds), 6)  # 2 elements x 3 templates

    def test_reference_seeds_describe_only_reference_source(self):
        nodes = self.kg.build_reference_entities()
        seeds = self.kg.build_reference_seeds(nodes, allowed_symbols={"Fe"})

        for seed in seeds:
            self.assertEqual(seed["quality"], "reference")
            self.assertEqual(seed["book"], "reference")


class ChemistryGraphTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.tmp = TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.book = root / "8-sinf_Kimyo"
        (cls.book / "source").mkdir(parents=True)
        (cls.book / "facts").mkdir()
        (cls.book / "source" / "Kimyo.txt").write_text(SAMPLE, encoding="utf-8")
        topics = [{"number": 1, "title": "Oksidlar", "book_page": 5, "chapter": "I BOB", "text": "matn " * 40}]
        (cls.book / "source" / "topics.json").write_text(json.dumps(topics, ensure_ascii=False), encoding="utf-8")
        chem = load("extract_chemistry_facts")
        grouped = chem.build(chem.load_pages(cls.book / "source" / "Kimyo.txt"), "8-sinf_Kimyo", 8)
        for kind, items in grouped.items():
            payload = {"book": cls.book.name, "kind": kind, "count": len(items), "items": items}
            (cls.book / "facts" / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        cls.entities, cls.relations, cls.seeds, cls.stats = cls.kg.process_book(cls.book, "kimyo")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def test_chemistry_entity_kinds(self):
        kinds = {entity["kind"] for entity in self.entities}

        self.assertTrue({"substance", "reaction", "term", "key_term"} <= kinds)

    def test_reaction_links_to_substance(self):
        links = [r for r in self.relations if r["type"] == "reaction_substance"]

        self.assertTrue(links)
        for link in links:
            self.assertTrue(link["from"].startswith("8-sinf-kimyo:reaction:"))

    def test_substance_seeds_are_answerable(self):
        templates = {seed["template"] for seed in self.seeds}

        self.assertIn("substance_formula", templates)
        for seed in self.seeds:
            if seed["template"] == "book_mcq":
                continue
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])
