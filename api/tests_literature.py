"""Tests for literature fact extraction and the literature knowledge graph."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[1] / "content" / "tools"

SAMPLE = """<<<PAGE 6>>>
ALPOMISH
«Alpomish» dostoni o'zbek xalq qahramonlik eposidir.
«Alpomish» dostonini Fozil Yo'ldosh o'g'li aytgan.
FOZIL YO'LDOSH O'G'LI (1872-1955)
QOPLON (hikoya)
Oh urganda ko'zdan oqar selob yosh,
Maslahat ber, o'n ming uyli qarindosh,
Qo'ng'irot eldan molga zakot kelibdi,
Bu xil asarlar nimanidir o'rganish uchungina emas, balki
inson qalbining tovlanishlarini his etish uchun o'qiladi
va shu bois kishilarning faqat aqliga emas, balki tuyg'ulariga
Savol va topshiriqlar:
1. Dostonning asosiy qahramonlari
   kimlar?
2. «Alpomish» dostoni haqida so'zlab bering.
<<<PAGE 8>>>
Mil ABDULLA QODIRIY (1894-1938)
«O'tkan kunlar» romani haqida.
«O'tkan kunlar» asari mashhur.
<<<PAGE 9>>>
SAID AHMAD (1920-2007)
«Ufq» romani haqida.
«Ufq» asari katta shuhrat qozongan.
<<<PAGE 10>>>
ODIL YOQUBOV (1927-2009)
«Ulug'bek xazinasi» romani haqida.
«Ulug'bek xazinasi» tarixiy asar.
<<<PAGE 11>>>
HAMID OLIMJON (1909-1944)
«Zaynab va Omon» dostonini yozgan.
«Zaynab va Omon» dostoni mashhur.
"""


def load(module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, TOOLS / f"{module_name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LiteratureExtractionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lit = load("extract_literature_facts")
        cls.tmp = TemporaryDirectory()
        path = Path(cls.tmp.name) / "Adabiyot.txt"
        path.write_text(SAMPLE, encoding="utf-8")
        cls.grouped = cls.lit.build(cls.lit.load_pages(path), "9-sinf-adabiyot", 9)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def kind(self, name: str) -> list[dict]:
        return self.grouped.get(name, [])

    def test_titles_in_quotes_become_works(self):
        works = {item["title"] for item in self.kind("work")}

        self.assertIn("Alpomish", works)
        self.assertIn("O'tkan kunlar", works)

    def test_single_mention_is_not_enough(self):
        counts: dict[str, int] = {}
        for item in self.kind("work"):
            counts[item["title"]] = item["mentions"]

        self.assertTrue(all(count >= 2 for count in counts.values()))

    def test_work_mentions_are_counted(self):
        mentions = {item["title"]: item["mentions"] for item in self.kind("work")}

        self.assertGreaterEqual(mentions["Alpomish"], 2)

    def test_author_years_and_clean_name(self):
        authors = {item["name"]: item for item in self.kind("author")}

        self.assertIn("ABDULLA QODIRIY", authors)  # "Mil" fragment dropped
        self.assertEqual(authors["ABDULLA QODIRIY"]["born"], "1894")
        self.assertEqual(authors["ABDULLA QODIRIY"]["died"], "1938")

    def test_work_genre_from_heading(self):
        pairs = {(item["title"], item["genre"]) for item in self.kind("work_genre")}

        self.assertIn(("QOPLON", "hikoya"), pairs)

    def test_verse_band_is_detected(self):
        poems = self.kind("poem")

        self.assertTrue(poems)
        self.assertGreaterEqual(poems[0]["line_count"], 3)
        self.assertIn("selob yosh", poems[0]["text"])

    def test_wrapped_prose_is_not_verse(self):
        for poem in self.kind("poem"):
            self.assertNotIn("inson qalbining tovlanishlari", poem["text"])

    def test_exercise_joins_wrapped_lines(self):
        tasks = [item["task"] for item in self.kind("exercise")]

        self.assertTrue(any("asosiy qahramonlari kimlar" in task for task in tasks))

    def test_memorize_is_split_from_exercises(self):
        tasks = [item["task"] for item in self.kind("exercise")]
        memorize = self.kind("memorize")

        self.assertEqual(len(tasks), 2)
        self.assertEqual(memorize, [])

    def test_every_record_has_page_and_evidence(self):
        for name, items in self.grouped.items():
            for item in items:
                self.assertEqual(item["kind"], name)
                self.assertIn("page", item)
                self.assertTrue(item["evidence"])


class LiteratureReferenceTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.genres = cls.kg.build_genre_entities()
        cls.prosody = cls.kg.build_prosody_entities()

    def test_reference_files_exist(self):
        self.assertGreaterEqual(len(self.genres), 20)
        self.assertGreaterEqual(len(self.prosody), 10)
        self.assertTrue(all(node["quality"] == "reference" for node in self.genres + self.prosody))

    def test_definition_seeds_work_both_ways(self):
        seeds = self.kg.build_definition_seeds(self.genres, {"doston"}, "janrlar", "genre_definition")

        self.assertEqual(len(seeds), 2)
        self.assertEqual({seed["template"] for seed in seeds}, {"genre_definition"})
        questions = " ".join(seed["question"] for seed in seeds)
        self.assertIn("doston", questions)
        for seed in seeds:
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])

    def test_unmentioned_genres_get_no_questions(self):
        seeds = self.kg.build_definition_seeds(self.genres, set(), "janrlar", "genre_definition")

        self.assertEqual(seeds, [])


class LiteratureGraphTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.tmp = TemporaryDirectory()
        cls.book = Path(cls.tmp.name) / "9-sinf-adabiyot"
        (cls.book / "source").mkdir(parents=True)
        (cls.book / "facts").mkdir()
        source = cls.book / "source" / "Adabiyot.txt"
        source.write_text(SAMPLE, encoding="utf-8")
        lit = load("extract_literature_facts")
        grouped = lit.build(lit.load_pages(source), cls.book.name, 9)
        for kind, items in grouped.items():
            payload = {"book": cls.book.name, "kind": kind, "count": len(items), "items": items}
            (cls.book / "facts" / f"{kind}.json").write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        cls.entities, cls.relations, cls.seeds, cls.stats = cls.kg.process_book(cls.book, "adabiyot")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def test_topics_come_from_section_headings(self):
        self.assertEqual(self.stats["topic_quality"], "sections")
        self.assertGreaterEqual(self.stats["topics"], 1)

    def test_author_is_linked_to_work(self):
        links = [r for r in self.relations if r["type"] == "wrote"]

        self.assertTrue(links)
        for link in links:
            self.assertTrue(link["from"].startswith("9-sinf-adabiyot:author:"))
            self.assertTrue(link["to"].startswith("9-sinf-adabiyot:work:"))

    def test_seed_templates(self):
        templates = {seed["template"] for seed in self.seeds}

        self.assertTrue({"author_born", "work_author"} <= templates)

    def test_seeds_are_four_option_questions(self):
        self.assertTrue(self.seeds)
        for seed in self.seeds:
            self.assertEqual(len(seed["options"]), 4)
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])
            self.assertTrue(seed["evidence"])
