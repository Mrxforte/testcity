"""Tests for textbook text segmentation (heading detection)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOL_PATH = Path(__file__).resolve().parents[1] / "content" / "tools" / "extract_mavzu_book.py"

BODY = "matn " * 60


def load_tool():
    spec = importlib.util.spec_from_file_location("content_extract_mavzu", TOOL_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExtractMavzuTests(SimpleTestCase):
    def setUp(self):
        self.em = load_tool()
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def segment(self, raw: str) -> list[dict]:
        root = Path(self.tmp.name)
        src = root / "book.raw.txt"
        src.write_text(raw, encoding="utf-8")
        code = self.em.main(["--in", str(src), "--out-dir", str(root), "--name", "book"])
        self.assertEqual(code, 0)
        return json.loads((root / "topics.json").read_text(encoding="utf-8"))

    def test_heading_split_over_lines_is_detected(self):
        raw = f"<<<PAGE 5>>>\n1-\nmavzu. TEKIS HARAKAT\n{BODY}\n"
        topics = self.segment(raw)

        self.assertEqual([t["number"] for t in topics], [1])

    def test_bare_uppercase_heading_is_detected(self):
        raw = f"<<<PAGE 7>>>\n5-MAVZU\n{BODY}\n"
        topics = self.segment(raw)

        self.assertEqual([t["number"] for t in topics], [5])

    def test_toc_lines_are_used_for_titles_but_not_as_headings(self):
        raw = (
            "<<<PAGE 1>>>\n"
            "1-mavzu. BIRINCHI MAVZU .......... 5\n"
            "2-mavzu. IKKINCHI MAVZU .......... 9\n"
            f"<<<PAGE 5>>>\n1-\nmavzu. BIRINCHI MAVZU\n{BODY}\n"
            f"<<<PAGE 9>>>\n2-MAVZU\n{BODY}\n"
        )
        topics = self.segment(raw)

        self.assertEqual([t["number"] for t in topics], [1, 2])
        self.assertEqual([t["title"] for t in topics], ["BIRINCHI MAVZU", "IKKINCHI MAVZU"])
