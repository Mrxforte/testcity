"""Tests for biology fact extraction and the biology knowledge graph."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[1] / "content" / "tools"

SAMPLE = """<<<PAGE 5>>>
2-§. HAYOT MOHIYATI VA TIRIKLIKNING
XUSUSIYATLARI
Barcha tirik organizmlar tarkibiga kiruvchi kimyoviy elementlar biogen elementlar deyiladi.
Biogen elementlar hujayra tarkibining asosini tashkil etadi.
Mazkur moddalar biogen elementlar deyiladi.
Bu usul yordamida qandli diabet kasalligining sabablari o'rganiladi.
3-rasm.
Suv molekulasi
tuzilishi.
4-rasm. 1-4 - maydalanish; 5 -blastula; 6-7 - gastrula
5-rasm. Hujayra membranasining tuzilishi
6-rasm. Mitoxondriya va uning vazifasi
7-rasm. Yadro tuzilishi va xromosomalar
Ptialin, amilaza fermentlari ta'sirida kraxmal parchalanadi.
Lizosomasi fermentlari ishtirokida oqsil parchalanadi.
B12 vitamini tarkibiga kiradi.
G.Mendel kashf etgan irsiyat qonunlari belgilarning irsiylanishini tushuntiradi.
Savol va topshiriqlar:
1. Biologiya fanining asosiy maqsad va
   vazifalarini tushuntiring.
2. Tarixiy metodning ilmiy ahamiyati nimada?
<<<PAGE 6>>>
5-§. HAYOTNING HUJAYRA DARAJASI
Hujayra - tiriklikning eng kichik birligi.
<<<PAGE 7>>>
6-§. ORGANIZMLARNING KO'PAYISHI VA RIVOJLANISHI
Hujayra bo'linishi organizmlarning ko'payishida muhim rol o'ynaydi.
<<<PAGE 8>>>
7-§. IRSIYAT VA O'ZGARUVCHANLIK
Irsiyat belgilarning avloddan avlodga o'tishini ta'minlaydi.
<<<PAGE 9>>>
1-masala. Qora ko'zli (Aa) erkak ko'k ko'zli (aa) ayolga uylangan.
Genotiplarni aniqlang.
Javob: Aa x aa
"""


def load(module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, TOOLS / f"{module_name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BiologyExtractionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bio = load("extract_biology_facts")
        cls.tmp = TemporaryDirectory()
        path = Path(cls.tmp.name) / "Biologiya.txt"
        path.write_text(SAMPLE, encoding="utf-8")
        cls.grouped = cls.bio.build(cls.bio.load_pages(path), "10-sinf-biologiya", 10)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def kind(self, name: str) -> list[dict]:
        return self.grouped.get(name, [])

    def test_section_heading_joins_caps_lines(self):
        titles = {item["number"]: item["title"] for item in self.kind("section")}

        self.assertEqual(titles["2"], "HAYOT MOHIYATI VA TIRIKLIKNING XUSUSIYATLARI")
        self.assertEqual(titles["5"], "HAYOTNING HUJAYRA DARAJASI")

    def test_definition_term_is_the_noun_phrase(self):
        terms = {item["term"].lower() for item in self.kind("definition")}

        self.assertIn("biogen elementlar", terms)
        self.assertNotIn("barcha tirik organizmlar tarkibiga kiruvchi kimyoviy elementlar", terms)

    def test_disease_name_drops_leading_modifier(self):
        names = {item["name"].lower() for item in self.kind("disease")}

        self.assertIn("qandli diabet", names)

    def test_law_name_drops_participle_clause(self):
        names = {item["name"].lower() for item in self.kind("law")}

        self.assertIn("irsiyat qonunlari", names)
        self.assertFalse(any(name.startswith("kashf") for name in names))

    def test_enzyme_names_need_enzyme_shaped_word(self):
        names = {item["name"].lower() for item in self.kind("enzyme")}

        self.assertIn("amilaza", names)
        self.assertNotIn("lizosomasi", names)

    def test_figure_caption_is_collected_from_following_lines(self):
        captions = {item["number"]: item["caption"] for item in self.kind("figure")}

        self.assertEqual(captions["3"], "Suv molekulasi tuzilishi")
        self.assertNotIn("4", captions)  # table fragment, not a caption

    def test_tasks_join_wrapped_lines(self):
        tasks = [item["task"] for item in self.kind("task")]

        self.assertTrue(any("asosiy maqsad va vazifalarini tushuntiring" in task for task in tasks))
        self.assertTrue(any(task.endswith("?") for task in tasks))

    def test_vitamin_letter_is_extracted(self):
        letters = {item["letter"].upper() for item in self.kind("vitamin")}

        self.assertIn("B12", letters)

    def test_genetics_problem_is_kept_as_is(self):
        problems = self.kind("genetics_problem")

        self.assertTrue(any("Genotiplarni aniqlang" in item["statement"] for item in problems))

    def test_every_record_has_page_and_evidence(self):
        for name, items in self.grouped.items():
            for item in items:
                self.assertEqual(item["kind"], name)
                self.assertIn("page", item)
                self.assertTrue(item["evidence"])


class BiologyReferenceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.nodes = cls.kg.build_vitamin_entities()

    def test_reference_file_lists_thirteen_vitamins(self):
        self.assertEqual(len(self.nodes), 13)
        self.assertTrue(all(node["quality"] == "reference" for node in self.nodes))
        self.assertTrue(all(node["data"].get("deficiency") for node in self.nodes))

    def test_reference_seeds_are_answerable(self):
        seeds = self.kg.build_vitamin_seeds(self.nodes, None)

        self.assertEqual({seed["template"] for seed in seeds},
                         {"vitamin_name", "vitamin_deficiency"})
        for seed in seeds:
            self.assertEqual(len(seed["options"]), 4)
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])

    def test_unmentioned_vitamins_get_no_questions(self):
        seeds = self.kg.build_vitamin_seeds(self.nodes, {"a", "d"})

        self.assertEqual({seed["entity"] for seed in seeds},
                         {f"reference:vitamin:{word}" for word in ("a-vitamini", "d-vitamini")})

    def test_genre_and_prosody_references_exist(self):
        genres = self.kg.build_genre_entities()
        prosody = self.kg.build_prosody_entities()

        self.assertGreaterEqual(len(genres), 20)
        self.assertGreaterEqual(len(prosody), 10)
        self.assertIn("doston", {node["name"] for node in genres})
        self.assertIn("qofiya", {node["name"] for node in prosody})


class BiologyGraphTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.tmp = TemporaryDirectory()
        cls.book = Path(cls.tmp.name) / "10-sinf-biologiya"
        (cls.book / "source").mkdir(parents=True)
        (cls.book / "facts").mkdir()
        source = cls.book / "source" / "Biologiya.txt"
        source.write_text(SAMPLE, encoding="utf-8")
        bio = load("extract_biology_facts")
        grouped = bio.build(bio.load_pages(source), cls.book.name, 10)
        for kind, items in grouped.items():
            payload = {"book": cls.book.name, "kind": kind, "count": len(items), "items": items}
            (cls.book / "facts" / f"{kind}.json").write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        cls.entities, cls.relations, cls.seeds, cls.stats = cls.kg.process_book(cls.book, "biologiya")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def test_topics_come_from_section_headings(self):
        self.assertEqual(self.stats["topic_quality"], "sections")
        self.assertGreaterEqual(self.stats["topics"], 2)

    def test_entity_kinds(self):
        kinds = {entity["kind"] for entity in self.entities}

        self.assertTrue({"topic", "figure", "term", "vitamin", "law"} <= kinds)

    def test_section_and_figure_questions_are_generated(self):
        templates = {seed["template"] for seed in self.seeds}

        self.assertIn("section_title", templates)
        self.assertIn("figure_caption", templates)

    def test_seeds_are_four_option_questions(self):
        self.assertTrue(self.seeds)
        for seed in self.seeds:
            if seed["template"].startswith("book_"):
                continue
            self.assertEqual(len(seed["options"]), 4)
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])
            self.assertTrue(seed["evidence"])


class OcrSeedPolicyTests(SimpleTestCase):
    """R2: formula subjects never build questions from scans, prose subjects do."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.tmp = TemporaryDirectory()
        source = Path(cls.tmp.name) / "Biologiya.txt"
        source.write_text(SAMPLE, encoding="utf-8")
        bio = load("extract_biology_facts")
        cls.facts = bio.build(bio.load_pages(source), "6-sinf-botanika", 6)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def build_book(self, subject: str, book_name: str):
        book = Path(self.tmp.name) / subject / book_name
        (book / "source").mkdir(parents=True)
        (book / "facts").mkdir()
        (book / "source" / "Biologiya.txt").write_text(SAMPLE, encoding="utf-8")
        for kind, items in self.facts.items():
            payload = {"book": book_name, "kind": kind, "count": len(items), "items": items}
            (book / "facts" / f"{kind}.json").write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return self.kg.process_book(book, subject)

    def test_ocr_biology_book_keeps_questions(self):
        _entities, _relations, seeds, stats = self.build_book("biologiya", "6-sinf-botanika")

        self.assertEqual(stats["quality"], "ocr")
        self.assertTrue(seeds)
        self.assertTrue(all(seed["quality"] == "ocr" for seed in seeds))

    def test_ocr_formula_book_loses_questions(self):
        _entities, _relations, seeds, stats = self.build_book("fizika", "8-sinf_Fizika")

        self.assertEqual(stats["quality"], "ocr")
        self.assertEqual(seeds, [])
