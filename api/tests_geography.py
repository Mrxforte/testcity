"""Tests for geography fact extraction and the geography knowledge graph."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[1] / "content" / "tools"

SAMPLE = """<<<PAGE 5>>>
1­§. Jahonning siyosiy xaritasi
Siyosiy xarita, davlat, Birlashgan Millatlar Tashkiloti (BMT), orol davlatlar,
ichki kontinental davlatlar.
Jahonning siyosiy xaritasida 194 ta suveren davlat mavjud.
Rivojlangan davlatlar asosiy bosqichdan o‘tib 30 ta guruhni birlashtirdi.
Nisbatan kichik hudud doirasida turli tabiiy resurslarning mavjudligi tabiiy
resurslarning hududiy birikmasi deb ataladi.
Mamlakat hududi mo‘tadil iqlim mintaqasida joylashgan.
1991-yilda sobiq Sovet Ittifoqi parchalanishi natijasida 15 ta davlat mustaqil bo‘ldi.
2018-yil holatiga ko‘ra jahonda 240 dan ortiq mamlakat bor.
1-rasm. Yer yuzining siyosiy xaritasi
2-rasm. Tog‘ landshaftlari
1-jadval
Jahonning eng yirik davlatlari
<<<PAGE 6>>>
O‘zbеkistоnning mavjudligi (cid:3444)qtisodiy rivojlanishi muhim.
Yevropa va Osiyo qit’alari bir-biridan farq qiladi.
"""

CAPS_SAMPLE = """<<<PAGE 5>>>
       22--ddaarrss
                       O‘ZBEKISTONNING   GEOGRAFIK   O‘RNI

       Geografik o‘rin deganda nima tushuniladi?
       Muayyan mamlakat, hudud va viloyat o‘z o‘rniga ega.
<<<PAGE 6>>>
       33--ddaarrss
                       O‘ZBEKISTON   AHOLISI

       Aholi soni bo‘yicha mamlakatlar farqlanadi.
"""


def load(module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, TOOLS / f"{module_name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GeographyExtractionTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.geo = load("extract_geography_facts")
        cls.tmp = TemporaryDirectory()
        path = Path(cls.tmp.name) / "Geografiya.txt"
        path.write_text(SAMPLE, encoding="utf-8")
        cls.grouped = cls.geo.build(cls.geo.load_pages(path), "9-sinf-jahon-geografiyasi", 9)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def kind(self, name: str) -> list[dict]:
        return self.grouped.get(name, [])

    def test_fix_artifacts_repairs_cid_soft_hyphen_and_homoglyphs(self):
        self.assertEqual(self.geo.fix_artifacts("iqtisodiy (cid:3444)") , "iqtisodiy i")
        self.assertEqual(self.geo.fix_artifacts("1\u00ad§."), "1§.")
        self.assertEqual(self.geo.fix_artifacts("O‘zbеkistоnning"), "O‘zbekistonning")

    def test_section_uses_printed_section_marker(self):
        sections = self.kind("section")

        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0]["number"], "1")
        self.assertEqual(sections[0]["title"], "Jahonning siyosiy xaritasi")
        self.assertEqual(sections[0]["marker"], "\u00a7")
        self.assertGreaterEqual(len(sections[0]["evidence"]), 12)

    def test_definition_extracts_term_from_before_the_marker(self):
        terms = {item["term"] for item in self.kind("definition")}

        self.assertIn("hududiy birikmasi", terms)

    def test_statistic_keeps_value_and_unit_but_drops_clause_subjects(self):
        stats = self.kind("statistic")

        self.assertTrue(any(item["subject"] == "suveren davlat" and item["value"] == "194"
                            and item["unit"] == "ta" for item in stats))
        self.assertFalse(any(item["subject"].endswith("o‘tib") for item in stats))

    def test_history_ignores_year_of_a_data_snapshot(self):
        years = {item["year"] for item in self.kind("history")}

        self.assertIn("1991", years)
        self.assertNotIn("2018", years)

    def test_figure_caption_and_table_caption(self):
        self.assertEqual(self.kind("figure")[0]["caption"], "Tog‘ landshaftlari")
        self.assertEqual(self.kind("map")[0]["caption"], "Yer yuzining siyosiy xaritasi")
        self.assertEqual(self.kind("table")[0]["caption"], "Jahonning eng yirik davlatlari")

    def test_unmarked_caps_headings_become_sections_without_marker(self):
        path = Path(self.tmp.name) / "caps.txt"
        path.write_text(CAPS_SAMPLE, encoding="utf-8")

        grouped = self.geo.build(self.geo.load_pages(path), "8-sinf-geografiya", 8)
        sections = grouped["section"]

        self.assertEqual([item["marker"] for item in sections], ["", ""])
        self.assertEqual(sections[0]["title"], "O‘zbekistonning geografik o‘rni")
        self.assertEqual(sections[1]["title"], "O‘zbekiston aholisi")


class _FakePage:
    def __init__(self, tables):
        self._tables = tables

    def filter(self, predicate):
        return self

    def extract_tables(self):
        return self._tables


class _FakePdf:
    def __init__(self, page):
        self.pages = [page]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class GeographyTableTests(SimpleTestCase):
    def setUp(self):
        self.geo = load("extract_geography_facts")
        self.book_pages = [
            (1, "1-jadval\nJahonning eng yirik davlatlari\n"),
        ]

    def rows(self, page):
        records: list[dict] = []
        with mock.patch.object(self.geo.pdfplumber, "open", return_value=_FakePdf(page)):
            self.geo.extract_table_rows(Path("book.pdf"), self.book_pages, records)
        return [record for record in records if record["kind"] == "table_row"]

    def test_table_rows_keep_headers_and_values(self):
        page = _FakePage([[
            ["\u2116", "Davlatlar", "Maydoni"],
            ["1", "Rossiya", "17075"],
            ["2", "Kanada", "9976"],
            ["3", "Xitoy", "9599"],
            ["4", "Braziliya", "8515"],
        ]])

        rows = self.rows(page)

        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["table"], "1")
        self.assertEqual(rows[0]["row_label"], "Rossiya")
        self.assertEqual(rows[0]["values"][2], "17075")
        self.assertEqual(rows[0]["headers"][2], "Maydoni")
        self.assertIn("Jahonning eng yirik davlatlari", rows[0]["evidence"])

    def test_table_without_printed_marker_is_skipped(self):
        page = _FakePage([
            [["\u2116", "Davlatlar", "Maydoni"], ["1", "A", "10"], ["2", "B", "20"]],
            [["\u2116", "Davlatlar", "Maydoni"], ["1", "C", "30"], ["2", "D", "40"]],
        ])

        rows = self.rows(page)

        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["table"] == "1" for row in rows))


class GeographySeedTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kg = load("build_knowledge_graph")
        cls.book = "9-sinf-test-geografiya"
        cls.facts = {
            "section": [
                {"kind": "section", "page": 5, "book": cls.book, "grade": 9,
                 "evidence": "1-§. Jahonning siyosiy xaritasi", "number": "1",
                 "title": "Jahonning siyosiy xaritasi", "marker": "\u00a7", "chapter": ""},
                {"kind": "section", "page": 6, "book": cls.book, "grade": 9,
                 "evidence": "2-§. Tabiiy resurslar geografiyasi", "number": "2",
                 "title": "Tabiiy resurslar geografiyasi", "marker": "\u00a7", "chapter": ""},
                {"kind": "section", "page": 7, "book": cls.book, "grade": 9,
                 "evidence": "3-§. Aholi geografiyasi va urbanizatsiya", "number": "3",
                 "title": "Aholi geografiyasi va urbanizatsiya", "marker": "\u00a7", "chapter": ""},
                {"kind": "section", "page": 8, "book": cls.book, "grade": 9,
                 "evidence": "4-§. Jahon xo‘jaligining tarmoqlari", "number": "4",
                 "title": "Jahon xo‘jaligining tarmoqlari", "marker": "\u00a7", "chapter": ""},
                {"kind": "section", "page": 9, "book": cls.book, "grade": 9,
                 "evidence": "O‘zbekiston aholisi (9-bet)", "number": "5",
                 "title": "O‘zbekiston aholisi", "marker": "", "chapter": ""},
            ],
            "statistic": [
                {"kind": "statistic", "page": page, "book": cls.book, "grade": 9,
                 "evidence": f"Jahonning siyosiy xaritasida {value} ta {subject} mavjud.",
                 "subject": subject, "value": value, "unit": "ta"}
                for page, subject, value in ((5, "suveren davlat", "194"),
                                             (6, "mustaqil davlat", "193"),
                                             (7, "orol davlat", "192"),
                                             (8, "yarimorol davlat", "191"))
            ],
            "table_row": [
                {"kind": "table_row", "page": 10, "book": cls.book, "grade": 9,
                 "evidence": f"1-jadval. Maydonlar | {label}: {value}",
                 "table": "1", "caption": "Maydonlar", "row_label": label,
                 "headers": ["Davlatlar", "Maydoni"], "values": [label, value]}
                for label, value in (("Rossiya", "17075"), ("Kanada", "9976"),
                                     ("Xitoy", "9599"), ("Braziliya", "8515"))
            ],
            "history": [
                {"kind": "history", "page": 12, "book": cls.book, "grade": 9,
                 "evidence": f"{year}-yilda davlat mustaqil bo‘ldi va tarixga kirdi.",
                 "year": year, "statement": f"{year}-yilda davlat mustaqil bo‘ldi va tarixga kirdi."}
                for year in ("1991", "1993", "2006", "2011")
            ],
            "climate": [
                {"kind": "climate", "page": 14, "book": cls.book, "grade": 9,
                 "evidence": statement, "zone": zone, "statement": statement}
                for zone, statement in (
                    ("tropik", "Iqlimi tropik bo‘lib, yil davomida issiq va nam sharoit hukm surgan hududlar."),
                    ("mo‘tadil", "Mo‘tadil iqlim mintaqasida fasllar keskin ajralib turadi va yog‘inlar tekis tushadi."),
                    ("subtropik", "Subtropik iqlim mintaqasida qishi iliq va yoz esa ancha issiq bo‘ladi."),
                    ("cho‘l", "Cho‘l iqlim mintaqasida yog‘inlar juda kam bo‘lib, harorat keskin o‘zgaradi."),
                )
            ],
            "process": [
                {"kind": "process", "page": 16, "book": cls.book, "grade": 9,
                 "evidence": statement, "name": name, "statement": statement}
                for name, statement in (
                    ("urbanizatsiya", "Urbanizatsiya jarayoni shaharlar sonining ko‘payishi va shahar aholisi salmog‘ining o‘sishi bilan ifodalanadi."),
                    ("migratsiya", "Migratsiya aholining bir hududdan boshqa hududga ko‘chishi bilan bog‘liq jarayondir."),
                    ("integratsiya", "Integratsiya davlatlarning iqtisodiy aloqalarining chuqurlashuvi natijasida yuzaga keladi."),
                    ("eroziya", "Eroziya tuproqning suv va shamol ta’sirida yuvilishi hamda ko‘chirilishidir."),
                )
            ],
        }
        page_map = cls.kg.build_page_map(cls.kg.topics_from_facts(cls.facts, cls.book))
        graph = cls.kg.Graph(cls.book, 9, "text")
        cls.kg.build_geography_entities(graph, cls.facts, page_map)
        cls.seeds = cls.kg.build_geography_seeds(graph, cls.facts, [])

    def test_every_seed_has_four_unique_options_and_a_source(self):
        self.assertTrue(self.seeds)
        for seed in self.seeds:
            self.assertEqual(len(seed["options"]), 4)
            self.assertEqual(len(set(seed["options"])), 4)
            self.assertEqual(seed["options"][seed["answer_index"]], seed["answer"])
            self.assertGreaterEqual(len(seed["evidence"]), 12)

    def test_statistic_options_share_the_unit(self):
        stats = [seed for seed in self.seeds if seed["template"] == "statistic_value"]

        self.assertEqual(len(stats), 4)
        self.assertTrue(all(seed["question"].endswith("(ta)?") for seed in stats))
        self.assertEqual({seed["answer"] for seed in stats}, {"194", "193", "192", "191"})

    def test_section_without_printed_number_builds_no_section_question(self):
        questions = [seed["question"] for seed in self.seeds if seed["template"] == "section_title"]

        self.assertEqual(len(questions), 4)
        self.assertNotIn("5-§ qanday mavzuga bag‘ishlangan?", questions)
        self.assertTrue(all("O‘zbekiston aholisi" not in seed["options"][0]
                            for seed in self.seeds if seed["template"] == "section_title"))

    def test_table_row_question_names_the_table_and_column(self):
        rows = [seed for seed in self.seeds if seed["template"] == "table_row_value"]

        self.assertEqual(len(rows), 4)
        self.assertIn("1-jadvalga ko‘ra", rows[0]["question"])
        self.assertIn("Maydoni", rows[0]["question"])

    def test_climate_and_process_templates_blank_the_answer(self):
        for template in ("climate_zone", "process_name"):
            seeds = [seed for seed in self.seeds if seed["template"] == template]
            self.assertEqual(len(seeds), 4, template)
            for seed in seeds:
                self.assertIn("____", seed["question"])
                self.assertIn(seed["answer"], seed["options"])

    def test_climate_options_are_zones_not_sentences(self):
        seed = next(seed for seed in self.seeds if seed["template"] == "climate_zone")

        self.assertEqual(seed["options"][0], "Tropik")
        self.assertTrue(all(len(option.split()) <= 2 for option in seed["options"]))

    def test_history_year_blanks_the_year_in_the_prompt(self):
        questions = [seed["question"] for seed in self.seeds if seed["template"] == "history_year"]

        self.assertEqual(len(questions), 4)
        self.assertTrue(all("____" in question for question in questions))
        self.assertFalse(any(re.search(r"1\d{3}|20\d{2}", question) for question in questions))
