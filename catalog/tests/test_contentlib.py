"""`contentlib` primitives: paths, page format, json io, pipeline steps.

These are the pieces every content tool shares, so they get their own tests:
if one of them regresses, every stage (facts, graph, structure, README) breaks.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio, pages, paths, pipeline  # noqa: E402


class PathsTests(SimpleTestCase):
    def make_book(self, root: Path, subject: str, book: str, sources: list[str]) -> Path:
        subject_dir = root / subject
        (subject_dir / "books" / book / "source").mkdir(parents=True)
        (subject_dir / "PROFILE.json").write_text(
            json.dumps({"code": subject, "catalog": False}), encoding="utf-8")
        for name in sources:
            (subject_dir / "books" / book / "source" / name).write_text(
                "<<<PAGE 1>>>\ntext\n", encoding="utf-8")
        return subject_dir / "books" / book

    def test_registry_folders_are_not_subjects(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_book(root, "huquq", "9-sinf-huquq", ["Huquq.txt"])
            for name in ("tools", "schema", "library", "certificates"):
                (root / name).mkdir()

            self.assertEqual(["huquq"], paths.subject_codes(root))

    def test_source_preference_is_plain_then_clean_then_ocr(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            book = self.make_book(root, "demo", "5-sinf-demo",
                                  ["Demo.raw.txt", "Demo.ocr.txt", "Demo.clean.txt"])
            self.assertEqual("Demo.clean.txt", paths.preferred_source(book).name)

            (book / "source" / "Demo.clean.txt").unlink()
            self.assertEqual("Demo.ocr.txt", paths.preferred_source(book).name)

            (book / "source" / "Demo.txt").write_text("<<<PAGE 1>>>\nmatn\n", encoding="utf-8")
            self.assertEqual("Demo.txt", paths.preferred_source(book).name)
            self.assertEqual("Demo", paths.plain_sources(book)[0].stem)
            self.assertEqual("Demo.ocr.txt", paths.derived_source(book, ".ocr.txt").name)

    def test_catalog_filter_reads_the_profile(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_book(root, "kutubxona", "1-sinf-demo", ["Demo.txt"])
            self.make_book(root, "katalog", "1-sinf-demo", ["Demo.txt"])
            profile = root / "katalog" / "PROFILE.json"
            profile.write_text(json.dumps({"code": "katalog", "catalog": True}), encoding="utf-8")

            self.assertEqual(["katalog"], paths.subject_codes(root, catalog_only=True))


class PageFormatTests(SimpleTestCase):
    def test_split_and_count_keep_file_order(self):
        text = "<<<PAGE 1>>>\nbir\n<<<PAGE 2>>>\nikki\n"

        self.assertEqual([(1, "\nbir\n"), (2, "\nikki\n")], pages.split_pages(text))
        self.assertEqual(2, pages.count_pages_in(text))

    def test_watermark_lines_are_not_page_text(self):
        body = "Darslik matni.\ntestmakon.uz - bepul darsliklar\nhttps://eduportal.uz"

        self.assertEqual("Darslik matni.", pages.page_text(body))

    def test_dedupe_keeps_first_copy_of_a_page(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "Demo.ocr.txt"
            path.write_text("<<<PAGE 1>>>\nbir\n<<<PAGE 2>>>\nikki\n<<<PAGE 1>>>\nqayta\n",
                            encoding="utf-8")

            self.assertEqual(2, pages.dedupe_pages(path))
            text = path.read_text(encoding="utf-8")
            self.assertEqual(2, pages.count_pages_in(text))
            self.assertIn("bir", text)
            self.assertNotIn("qayta", text)

    def test_dedupe_is_a_noop_for_clean_files(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "Demo.txt"
            path.write_text("<<<PAGE 1>>>\nbir\n", encoding="utf-8")

            self.assertEqual(0, pages.dedupe_pages(path))


class JsonIoTests(SimpleTestCase):
    def test_broken_json_returns_the_default(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("{not json", encoding="utf-8")

            self.assertEqual({}, jsonio.load_json(path, {}))
            self.assertIsNone(jsonio.load_json(Path(tmp) / "yoq.json"))

    def test_jsonl_roundtrip_and_count(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.jsonl"
            rows = [{"id": 1}, {"id": 2}, {"id": 3}]

            self.assertEqual(3, jsonio.write_jsonl(path, rows))
            self.assertEqual(3, jsonio.count_jsonl(path))
            self.assertEqual(rows, list(jsonio.read_jsonl(path)))


class PipelineTests(SimpleTestCase):
    def test_steps_run_in_order_and_collect_failures(self):
        calls = []

        def failing(subject: str, options: dict) -> list[str]:
            calls.append(subject)
            return [f"xato {subject}"] if subject == "b" else []

        steps = [
            pipeline.SubjectStep("facts", "faktlar", failing),
            pipeline.BatchStep("validate", "tekshiruv", lambda subjects, options: []),
        ]
        report = pipeline.run_steps(steps, ["a", "b"], reporter=lambda line: None)

        self.assertEqual(["a", "b"], calls)
        self.assertEqual(["xato b"], report.failures)
        self.assertFalse(report.ok)
        self.assertEqual(2, len(report.lines))

    def test_batch_step_runs_once_for_all_subjects(self):
        seen = []

        def handler(subjects, options):
            seen.append(list(subjects))
            return []

        pipeline.run_steps([pipeline.BatchStep("readmes", "README", handler)], ["a", "b"],
                           reporter=lambda line: None)

        self.assertEqual([["a", "b"]], seen)


class ToolWiringTests(SimpleTestCase):
    """Architecture guard: shared logic lives in `contentlib`, not in each tool."""

    TOOLS_EXPECTED = ("sync_all", "sync_content", "ocr_blocked_books", "sync_profiles",
                      "sync_readmes", "build_book_structure", "validate_structure")

    def source(self, name: str) -> str:
        return (TOOLS / f"{name}.py").read_text(encoding="utf-8")

    def test_every_pipeline_tool_imports_contentlib(self):
        for name in self.TOOLS_EXPECTED:
            self.assertIn("contentlib", self.source(name), name)

    def test_shared_helpers_are_not_redefined_per_tool(self):
        for name in self.TOOLS_EXPECTED:
            source = self.source(name)
            self.assertNotIn("def load_json(path", source, f"{name} load_json nusxasi")
            self.assertNotIn("def count_jsonl(path", source, f"{name} count_jsonl nusxasi")
            self.assertNotIn('PAGE_MARK = re.compile', source, f"{name} PAGE_MARK nusxasi")
