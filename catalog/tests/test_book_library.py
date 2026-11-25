"""Tests for the library inventory (publication years) and edition comparison."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"


def load_tool(name: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LIB = load_tool("book_library")
CMP = load_tool("compare_book_editions")

TITLE_LINES = [
    "B. Q. XAYDAROV",
    "Umumiy o'rta ta'lim maktablarining 5-sinfi uchun darslik",
    "Qayta ishlangan va to'ldirilgan uchinchi nashri",
    "TOSHKENT- 2020",
]

COLOPHON_LINES = [
    "Bizning kitob",
    "Toshkent: O'qituvchi nashriyot-matbaa, 2019. - 96 b.",
    "Qayta ishlangan 3-nashri",
    "ISBN 978-9943-5025-7-4",
]


class YearParsingTests(SimpleTestCase):
    def test_year_from_title_page(self):
        year, source, confidence, candidates = LIB.parse_year(TITLE_LINES)

        self.assertEqual(2020, year)
        self.assertEqual("title_page", source)
        self.assertIn(confidence, ("medium", "high"))
        self.assertEqual([2020], candidates)

    def test_year_from_colophon_scores_high(self):
        year, _source, confidence, _candidates = LIB.parse_year(COLOPHON_LINES)

        self.assertEqual(2019, year)
        self.assertEqual("high", confidence)

    def test_body_year_is_ignored(self):
        lines = ["Matn"] * 5 + ["1957-yilda birinchi sun'iy yo'ldosh uchirilgan"]

        year, _source, _confidence, _candidates = LIB.parse_year(lines, early_count=0)

        self.assertIsNone(year)

    def test_edition_number_and_ordinal(self):
        self.assertEqual(3, LIB.parse_edition(TITLE_LINES)[0])
        self.assertEqual(3, LIB.parse_edition(COLOPHON_LINES)[0])
        self.assertEqual(13, LIB.parse_edition(["O'n uchinchi nashr"])[0])


class FileNameTests(SimpleTestCase):
    def test_part_and_kind(self):
        self.assertEqual(1, LIB.guess_part("5-sinf-matematika-1-qism"))
        self.assertEqual("daftar", LIB.guess_kind("2-sinf-ingliz-tili-daftar"))
        self.assertEqual("metodika", LIB.guess_kind("6-sinf-fransuz-tili-metodika"))
        self.assertEqual("darslik", LIB.guess_kind("9-sinf-kimyo"))

    def test_tokens_match_reordered_book_folder(self):
        self.assertEqual(LIB.name_tokens("adabiyot-11-sinf-2-qism"),
                         LIB.name_tokens("11-sinf-adabiyot-2-qism"))
        self.assertNotEqual(LIB.name_tokens("5-sinf-matematika-1-qism"),
                            LIB.name_tokens("5-sinf-matematika-2-qism"))


def make_pdf(path: Path, lines: list[str], creation: str = "") -> None:
    import pymupdf

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page()
    for index, line in enumerate(lines):
        page.insert_text((72, 72 + index * 16), line)
    if creation:
        doc.set_metadata({"creationDate": creation})
    doc.save(str(path))
    doc.close()


class ScanBookTests(SimpleTestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_scan_reads_year_edition_and_pages(self):
        path = self.root / "kimyo" / "9-sinf" / "9-sinf-kimyo.pdf"
        make_pdf(path, ["KIMYO 9", "TOSHKENT - 2019", "Qayta ishlangan to'rtinchi nashri"])

        record = LIB.scan_book(path, self.root)

        self.assertEqual(2019, record["year"])
        self.assertEqual(4, record["edition"])
        self.assertEqual(9, record["grade"])
        self.assertEqual(1, record["pages"])
        self.assertEqual("kimyo", record["subject"])

    def test_scan_falls_back_to_pdf_creation_date(self):
        path = self.root / "fizika" / "7-sinf" / "7-sinf-fizika.pdf"
        make_pdf(path, ["FIZIKA 7", "Matn"], creation="D:20170831000000Z")

        record = LIB.scan_book(path, self.root)

        self.assertEqual(2017, record["year"])
        self.assertEqual("pdf_metadata", record["year_source"])
        self.assertEqual("low", record["year_confidence"])


class EditionComparisonTests(SimpleTestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def compare(self):
        old = self.root / "old.pdf"
        new = self.root / "new.pdf"
        dots = "." * 110  # long dotted leaders must still be recognised as a TOC
        make_pdf(old, [
            f"1. Natural sonlar {dots} 5",
            f"2. Kasrlar {dots} 12",
            f"3. Amallar {dots} 20",
            "TOSHKENT - 2020",
        ])
        make_pdf(new, [
            f"1. Natural sonlar {dots} 5",
            f"2. Kasrlar {dots} 12",
            f"3. Geometriya {dots} 20",
            "TOSHKENT - 2023",
        ])
        return CMP.compare_pdfs(CMP.pdf_info(old), CMP.pdf_info(new))

    def test_section_diff_and_similarity(self):
        report = self.compare()

        added = [title.lower() for title in report["sections"]["added"]]
        removed = [title.lower() for title in report["sections"]["removed"]]
        self.assertIn("geometriya", added)
        self.assertIn("amallar", removed)
        self.assertGreater(report["sections"]["similarity"], 0)
        self.assertLessEqual(report["sections"]["similarity"], 1)
        self.assertEqual([2020, 2023], report["metadata"]["year"])

    def test_report_is_json_serializable(self):
        report = self.compare()

        json.dumps(report, ensure_ascii=False)
        self.assertTrue(report["verdict"])


class GroupEditionsTests(SimpleTestCase):
    def test_parts_are_not_treated_as_editions(self):
        items = [
            {"title": "5-sinf-matematika-1-qism", "part": 1, "kind": "darslik",
             "year": 2020, "file": "a.pdf"},
            {"title": "5-sinf-matematika-2-qism", "part": 2, "kind": "darslik",
             "year": 2020, "file": "b.pdf"},
        ]

        groups = CMP.group_editions(items)

        self.assertEqual(2, len(groups))
        self.assertTrue(all(len(group) == 1 for group in groups.values()))

    def test_different_books_in_one_grade_are_not_editions(self):
        items = [
            {"title": "7-sinf-algebra", "part": None, "kind": "darslik",
             "year": 2019, "file": "a.pdf"},
            {"title": "7-sinf-geometriya", "part": None, "kind": "darslik",
             "year": 2019, "file": "b.pdf"},
        ]

        groups = CMP.group_editions(items)

        self.assertEqual(2, len(groups))

    def test_same_family_different_year_is_one_group(self):
        items = [
            {"title": "5-sinf-matematika-1-qism", "part": 1, "kind": "darslik",
             "year": 2017, "file": "a.pdf"},
            {"title": "5-sinf-matematika-1-qism", "part": 1, "kind": "darslik",
             "year": 2020, "file": "b.pdf"},
        ]

        groups = CMP.group_editions(items)

        self.assertEqual(1, len(groups))
        self.assertEqual(2, len(next(iter(groups.values()))))
