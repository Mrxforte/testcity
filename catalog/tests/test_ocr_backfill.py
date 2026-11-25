"""OCR back-fill tool: which books it picks, where it writes, in what order."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"


def load_tool(name: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


OCR = load_tool("ocr_blocked_books")
SYNC_ALL = load_tool("sync_all")
VALIDATOR = load_tool("validate_structure")


class BlockedBookSelectionTests(SimpleTestCase):
    def test_only_blocked_manifests_are_selected(self):
        with TemporaryDirectory() as tmp:
            content = Path(tmp) / "content"
            for name, blocked in (("bloklangan", "no_text_layer"), ("tayyor", "")):
                book = content / "demo" / "books" / name
                (book / "source").mkdir(parents=True)
                (book / "source" / "metadata.json").write_text(
                    json.dumps({"file": f"demo/{name}.pdf"}), encoding="utf-8")
                training = {"ready": False, "blocked": blocked} if blocked else {"ready": True}
                (book / "structure").mkdir()
                (book / "structure" / "structure.json").write_text(
                    json.dumps({"source": {"pages": 10}, "training": training}), encoding="utf-8")
            original = OCR.CONTENT
            OCR.CONTENT = content
            try:
                found = OCR.blocked_books()
            finally:
                OCR.CONTENT = original

        self.assertEqual(["bloklangan"], [item["book"] for item in found])
        self.assertEqual("no_text_layer", found[0]["reason"])
        self.assertEqual("demo/bloklangan.pdf", found[0]["pdf"])

    def test_ocr_target_uses_the_plain_source_stem(self):
        with TemporaryDirectory() as tmp:
            book = Path(tmp) / "5-sinf-demo"
            source = book / "source"
            source.mkdir(parents=True)
            for name in ("Demo.txt", "Demo.raw.txt", "Demo.clean.txt"):
                (source / name).write_text("<<<PAGE 1>>>\nmatn\n", encoding="utf-8")

            self.assertEqual("Demo.ocr.txt", OCR.ocr_target(book).name)

    def test_pages_counted_from_markers(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.ocr.txt"
            path.write_text("<<<PAGE 1>>>\na\n<<<PAGE 2>>>\nb\n", encoding="utf-8")

            self.assertEqual(2, OCR.count_pages(path))
            self.assertEqual(0, OCR.count_pages(Path(tmp) / "yoq.txt"))


class JobOrderTests(SimpleTestCase):
    def test_catalog_subjects_and_short_books_come_first(self):
        with TemporaryDirectory() as tmp:
            content = Path(tmp) / "content"
            for subject, catalog in (("katalog", True), ("kutubxona", False)):
                (content / subject).mkdir(parents=True)
                (content / subject / "PROFILE.json").write_text(
                    json.dumps({"code": subject, "catalog": catalog}), encoding="utf-8")
            original = OCR.CONTENT
            OCR.CONTENT = content
            try:
                jobs = [({"subject": "kutubxona", "book": "k1", "pages": 40}, Path("a.pdf")),
                        ({"subject": "katalog", "book": "k2", "pages": 200}, Path("b.pdf")),
                        ({"subject": "katalog", "book": "k3", "pages": 60}, Path("c.pdf"))]
                ordered = [job[0]["book"] for job in OCR.order_jobs(jobs)]
            finally:
                OCR.CONTENT = original

        self.assertEqual(["k3", "k2", "k1"], ordered)


class ImageOnlyWorkbookTests(SimpleTestCase):
    def make_book(self, content: Path, name: str, blocked: str) -> None:
        book = content / "demo" / "books" / name
        (book / "source").mkdir(parents=True)
        (book / "source" / "metadata.json").write_text("{}", encoding="utf-8")
        (book / "structure").mkdir()
        (book / "structure" / "structure.json").write_text(json.dumps({
            "source": {"pages": 10}, "training": {"ready": False, "blocked": blocked}}),
            encoding="utf-8")

    def test_image_only_workbooks_are_not_ocr_ed_again(self):
        with TemporaryDirectory() as tmp:
            content = Path(tmp) / "content"
            self.make_book(content, "daftar", OCR.IMAGE_ONLY_REASON)
            self.make_book(content, "skan", "no_text_layer")
            original = OCR.CONTENT
            OCR.CONTENT = content
            try:
                default = [item["book"] for item in OCR.blocked_books()]
                everything = [item["book"] for item in OCR.blocked_books(include_image_only=True)]
            finally:
                OCR.CONTENT = original

        self.assertEqual(["skan"], default)
        self.assertEqual(["daftar", "skan"], sorted(everything))

    def test_validator_explains_the_image_only_reason(self):
        note = VALIDATOR.blocked_note(OCR.IMAGE_ONLY_REASON)

        self.assertIn("matn yo'q", note)
        self.assertIn("RULES.md G1", note)


class SyncAllTests(SimpleTestCase):
    def test_subject_list_skips_registry_folders(self):
        with TemporaryDirectory() as tmp:
            content = Path(tmp) / "content"
            for name in ("huquq", "tools", "library", "schema"):
                (content / name).mkdir(parents=True)
            (content / "huquq" / "PROFILE.json").write_text("{}", encoding="utf-8")
            original = SYNC_ALL.CONTENT
            SYNC_ALL.CONTENT = content
            try:
                self.assertEqual(["huquq"], SYNC_ALL.subjects([]))
                self.assertEqual([], SYNC_ALL.subjects(["tarix"]))
            finally:
                SYNC_ALL.CONTENT = original
