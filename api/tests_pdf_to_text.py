"""Tests for the PDF -> text extraction tool used by the content pipeline."""
from __future__ import annotations

import importlib.util
import io
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf
from django.core.management import call_command
from django.test import SimpleTestCase

TOOL_PATH = Path(__file__).resolve().parents[1] / "content" / "tools" / "pdf_to_text.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("content_pdf_to_text", TOOL_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PdfToTextTests(SimpleTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tool = load_tool()
        self.pdf = Path(self.tmp.name) / "book.pdf"
        doc = pymupdf.open()
        for text in ("Birinchi bet matni", "Ikkinchi bet matni", "Uchinchi bet matni"):
            doc.new_page().insert_text((72, 72), text)
        doc.save(self.pdf)
        doc.close()

    def test_extract_text_marks_every_page(self):
        text = self.tool.extract_text(self.pdf)
        lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]

        self.assertEqual(text.count("<<<PAGE "), 3)
        self.assertEqual(lines[:2], ["<<<PAGE 1>>>", "Birinchi bet matni"])
        self.assertEqual(lines[-2:], ["<<<PAGE 3>>>", "Uchinchi bet matni"])
        self.assertTrue(text.endswith("\n"))

    def test_page_range_limits_output(self):
        text = self.tool.extract_text(self.pdf, pages="2-3")

        self.assertNotIn("<<<PAGE 1>>>", text)
        self.assertIn("<<<PAGE 2>>>", text)
        self.assertIn("<<<PAGE 3>>>", text)

    def test_page_range_is_clamped_to_document(self):
        self.assertEqual(self.tool.parse_pages("2-99", 3), (2, 3))
        self.assertEqual(self.tool.parse_pages("2", 3), (2, 2))
        self.assertEqual(self.tool.parse_pages("", 3), (1, 3))

    def test_clean_page_keeps_indent_and_drops_outer_blank_lines(self):
        self.assertEqual(self.tool.clean_page("\n\n  sarlavha   \n    matn\n\n"), "  sarlavha\n    matn")

    def test_drop_watermark_removes_large_glyphs_and_site_footer(self):
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Asosiy matn shu yerda", fontsize=12)
        page.insert_text((300, 300), "W", fontsize=60)
        page.insert_text((72, 760), "testmakon.uz · bepul darsliklar", fontsize=7)
        path = Path(self.tmp.name) / "watermarked.pdf"
        doc.save(path)
        doc.close()

        plain = self.tool.extract_text(path)
        cleaned = self.tool.extract_text(path, drop_watermark=True)

        self.assertIn("testmakon.uz", plain)
        self.assertNotIn("testmakon.uz", cleaned)
        self.assertIn("Asosiy matn shu yerda", cleaned)
        self.assertNotIn("W", cleaned)

    def test_clean_page_drops_footer_only_on_request(self):
        self.assertIn("testmakon", self.tool.clean_page("testmakon.uz · bepul darsliklar"))
        self.assertEqual(self.tool.clean_page("testmakon.uz · bepul darsliklar", drop_footer=True), "")

    def test_resolve_out_builds_subject_folder(self):
        path = self.tool.resolve_out(self.pdf, subject="kimyo", book="9-sinf_Kimyo", name="Kimyo")

        self.assertEqual(
            path, self.tool.CONTENT_ROOT / "kimyo" / "books" / "9-sinf_Kimyo" / "source" / "Kimyo.txt"
        )

    def test_resolve_out_prefers_explicit_path_and_defaults_to_stdout(self):
        explicit = Path(self.tmp.name) / "x.txt"

        self.assertEqual(self.tool.resolve_out(self.pdf, out=str(explicit), subject="kimyo"), explicit)
        self.assertIsNone(self.tool.resolve_out(self.pdf))

    def test_resolve_out_falls_back_to_pdf_stem(self):
        path = self.tool.resolve_out(Path("D:/pdfs/informatika-10.pdf"), subject="informatika")

        self.assertEqual(path.name, "informatika-10.txt")
        self.assertEqual(path.parent.name, "source")
        self.assertEqual(path.parent.parent.name, "informatika-10")

    def test_management_command_writes_pipeline_text(self):
        out = Path(self.tmp.name) / "nested" / "Jahon_tarixi.raw.txt"
        stdout = io.StringIO()

        call_command("pdf_to_text", str(self.pdf), out=str(out), stdout=stdout)

        written = out.read_text(encoding="utf-8")
        normalized = " ".join(written.split())
        self.assertIn("<<<PAGE 1>>> Birinchi bet matni", normalized)
        self.assertEqual(written.count("<<<PAGE "), 3)

    def test_repair_glyph_artifacts_drops_duplicates_and_overlapping_spaces(self):
        chars = [
            {"text": "2", "x0": 10.0, "x1": 15.0, "top": 5.0, "size": 10.0, "fontname": "A"},
            {"text": "2", "x0": 10.0, "x1": 15.0, "top": 5.0, "size": 10.0, "fontname": "A"},
            {"text": "u", "x0": 15.0, "x1": 20.0, "top": 5.0, "size": 10.0, "fontname": "A"},
            {"text": " ", "x0": 16.0, "x1": 17.0, "top": 5.0, "size": 10.0, "fontname": "A"},
            {"text": "n", "x0": 20.0, "x1": 24.0, "top": 5.0, "size": 10.0, "fontname": "A"},
        ]

        class FakePage:
            def __init__(self, items):
                self.chars = items

            def filter(self, predicate):
                return FakePage([item for item in self.chars if predicate(item)])

        fixed = self.tool.repair_glyph_artifacts(FakePage(chars))

        self.assertEqual("2un", "".join(char["text"] for char in fixed.chars))

    def test_management_command_accepts_repair_glyphs(self):
        out = Path(self.tmp.name) / "repaired.txt"

        call_command("pdf_to_text", str(self.pdf), out=str(out), repair_glyphs=True,
                     stdout=io.StringIO())

        written = out.read_text(encoding="utf-8")
        self.assertEqual(written.count("<<<PAGE "), 3)
