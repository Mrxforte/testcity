"""Book registry: stage detection, PDF queue, and a diff-clean manifest."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import book_registry  # noqa: E402


def make_book(root: Path, subject: str, book: str, *, stages: tuple[str, ...]) -> Path:
    directory = root / subject / "books" / book
    directory.mkdir(parents=True)
    if "source" in stages:
        (directory / "source").mkdir()
        (directory / "source" / f"{book}.txt").write_text("<<<PAGE 1>>> Matn", encoding="utf-8")
    if "topics" in stages:
        (directory / "source").mkdir(exist_ok=True)
        (directory / "source" / "topics.json").write_text(
            json.dumps([{"title": "Birinchi mavzu", "book_page": 1}], ensure_ascii=False),
            encoding="utf-8")
    if "structure" in stages:
        (directory / "structure").mkdir()
        (directory / "structure" / "chunks.jsonl").write_text(
            json.dumps({"id": "c1", "text": "gap"}) + "\n", encoding="utf-8")
    if "facts" in stages:
        (directory / "facts").mkdir()
        (directory / "facts" / "definition.json").write_text("[]", encoding="utf-8")
    if "knowledge" in stages:
        (directory / "knowledge").mkdir()
        (directory / "knowledge" / "quiz_items.jsonl").write_text("", encoding="utf-8")
    return directory


class RegistryTests(SimpleTestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._saved = (book_registry.CONTENT, book_registry.MANIFEST, book_registry.PUBLISHED)
        book_registry.CONTENT = self.root
        book_registry.MANIFEST = self.root / "books_manifest.json"
        book_registry.PUBLISHED = self.root / "published"

    def tearDown(self):
        book_registry.CONTENT, book_registry.MANIFEST, book_registry.PUBLISHED = self._saved
        self._tmp.cleanup()

    def test_complete_book_is_processed_and_gap_is_named(self):
        make_book(self.root, "fizika", "7-sinf_Fizika", stages=book_registry.STAGES)
        make_book(self.root, "ona-tili", "9-sinf-ona-tili", stages=("source", "structure"))

        manifest = book_registry.build({})

        self.assertEqual("PROCESSED", manifest["books"]["fizika/7-sinf_Fizika"]["status"])
        self.assertEqual(7, manifest["books"]["fizika/7-sinf_Fizika"]["grade"])
        partial = manifest["books"]["ona-tili/9-sinf-ona-tili"]
        self.assertEqual("PARTIAL", partial["status"])
        self.assertEqual("topics", partial["missing_stage"])
        self.assertEqual({"books": 2, "processed": 1, "partial": 1, "missing": 0,
                          "pdf_only": 0, "published_items": 0}, manifest["totals"])

    def test_pdf_without_book_folder_is_queued(self):
        make_book(self.root, "fizika", "7-sinf_Fizika", stages=book_registry.STAGES)
        pdf_dir = self.root / "fizika" / "pdfs"
        pdf_dir.mkdir(parents=True)
        (pdf_dir / "8-sinf_Fizika.pdf").write_bytes(b"%PDF-1.4")
        (pdf_dir / "7-sinf_Fizika.pdf").write_bytes(b"%PDF-1.4")

        manifest = book_registry.build({})

        self.assertEqual(1, len(manifest["pending"]))
        self.assertTrue(manifest["pending"][0]["pdf"].endswith("fizika/pdfs/8-sinf_Fizika.pdf"))
        self.assertEqual(8, manifest["pending"][0]["grade"])
        self.assertEqual("PDF_ONLY", manifest["pending"][0]["status"])

    def test_second_run_is_byte_stable_and_keeps_first_seen(self):
        make_book(self.root, "fizika", "7-sinf_Fizika", stages=book_registry.STAGES)
        first = book_registry.build({})
        second = book_registry.build(first)
        self.assertEqual(first, second)
        self.assertEqual(first["books"]["fizika/7-sinf_Fizika"]["first_seen"],
                         second["books"]["fizika/7-sinf_Fizika"]["first_seen"])

    def test_removed_book_is_kept_as_missing(self):
        directory = make_book(self.root, "fizika", "7-sinf_Fizika", stages=book_registry.STAGES)
        first = book_registry.build({})
        for path in sorted(directory.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
        directory.rmdir()

        second = book_registry.build(first)

        self.assertEqual("MISSING", second["books"]["fizika/7-sinf_Fizika"]["status"])
        self.assertEqual(1, second["totals"]["missing"])
