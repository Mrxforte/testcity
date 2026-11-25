"""Tests for the U10 book structure builder (source -> facts -> chunks)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[1] / "content" / "tools"

SOURCE = (
    "<<<PAGE 1>>>\n"
    "1-§. Birinchi mavzu\n"
    "Birinchi bet matni shu yerda.\n"
    "<<<PAGE 2>>>\n"
    "Ikkinchi bet matni davom etadi.\n"
    "<<<PAGE 3>>>\n"
    "2-§. Ikkinchi mavzu\n"
    "Uchinchi bet matni shu yerda.\n"
    "<<<PAGE 4>>>\n"
    "To‘rtinchi bet matni yakunlaydi.\n"
)


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "content_build_book_structure", TOOLS / "build_book_structure.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BookStructureTests(SimpleTestCase):
    def setUp(self):
        self.tool = load_tool()
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.subject = Path(self.tmp.name) / "demo"
        self.book = self.subject / "books" / "5-sinf-demo"
        (self.book / "source").mkdir(parents=True)
        (self.book / "source" / "Demo.txt").write_text(SOURCE, encoding="utf-8")
        (self.subject / "PROFILE.json").write_text(json.dumps({
            "code": "demo",
            "archetype": "fact_extraction",
            "fact_kinds": {"section": {}, "definition": {}},
        }), encoding="utf-8")
        self.write_facts("section", [
            {"kind": "section", "page": 1, "title": "Birinchi mavzu", "number": "1",
             "evidence": "1-§. Birinchi mavzu"},
            {"kind": "section", "page": 3, "title": "Ikkinchi mavzu", "number": "2",
             "evidence": "2-§. Ikkinchi mavzu"},
        ])
        self.write_facts("definition", [
            {"kind": "definition", "page": 1, "term": "Alfa",
             "evidence": "Alfa — birinchi tushuncha ta’rifi."},
            {"kind": "definition", "page": 2, "term": "Beta",
             "evidence": "Beta — ikkinchi tushuncha ta’rifi."},
        ])

    def write_facts(self, kind: str, items: list[dict]) -> None:
        path = self.book / "facts" / f"{kind}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "book": self.book.name, "kind": kind, "count": len(items), "items": items,
        }, ensure_ascii=False), encoding="utf-8")

    def build(self, schema=None, with_text=True):
        schema = schema if schema is not None else self.tool.load_schema()
        return self.tool.build_book(self.book, "demo", "fact_extraction", schema, with_text)

    def test_chunks_cover_sections_and_slice_the_source_exactly(self):
        structure, chunks = self.build()

        self.assertEqual(structure["chunks"]["unit"], "section")
        self.assertEqual([chunk["title"] for chunk in chunks], ["Birinchi mavzu", "Ikkinchi mavzu"])
        self.assertEqual([(c["page_start"], c["page_end"]) for c in chunks], [(1, 2), (3, 4)])
        source = SOURCE
        for chunk in chunks:
            self.assertEqual(chunk["text"], source[chunk["char_start"]:chunk["char_end"]])
            self.assertIn(chunk["title"], chunk["text"])
        self.assertEqual(structure["source"]["pages"], 4)

    def test_facts_are_counted_per_chunk(self):
        _structure, chunks = self.build()

        self.assertEqual(chunks[0]["facts"], {"definition": 2, "section": 1})
        self.assertIn("Alfa", chunks[0]["keywords"])
        self.assertIn("demo 5-sinf Birinchi mavzu", chunks[0]["research"]["queries"])

    def test_no_text_keeps_offsets_only(self):
        structure, chunks = self.build(with_text=False)

        self.assertFalse(structure["chunks"]["with_text"])
        for chunk in chunks:
            self.assertNotIn("text", chunk)
            self.assertLess(chunk["char_start"], chunk["char_end"])

    def test_ready_flag_follows_coverage_thresholds(self):
        schema = self.tool.load_schema()
        schema["archetypes"]["fact_extraction"]["min_page_coverage"] = 0.9

        structure, _chunks = self.build(schema=schema)

        self.assertEqual(structure["coverage"]["page_coverage"], 0.75)
        self.assertFalse(structure["training"]["ready"])

    def test_book_without_headings_falls_back_to_page_bands(self):
        (self.book / "facts" / "section.json").unlink()

        structure, chunks = self.build()

        self.assertEqual(structure["chunks"]["unit"], "page_band")
        self.assertEqual(chunks[0]["title"], "1–4-betlar")
