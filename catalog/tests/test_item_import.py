"""Generated-item import: stable keys, row mapping and idempotent bulk insert."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from application.assessment import item_import  # noqa: E402


def sample_item(**overrides):
    item = {
        "subject": "matematika",
        "algorithm": "matematika-01",
        "grade": 0,
        "question": "5(x -1) +4 = 3x tenglamani yeching.",
        "options": ["2", "-1/2", "3/2", "1/2"],
        "answer_index": 3,
        "explanation": "Qavsni ochamiz: 5x -5 +4 = 3x, demak x = 1/2.",
        "evidence": {"book": "5-sinf-matematika-2-qism", "page": 94,
                     "quote": "Tenglamani yeching va javobni tekshiring."},
        "difficulty": "easy",
        "topic": "5-sinf-matematika-2-qism",
        "tags": ["eq=5*(x-1)+4=3*x"],
        "distractor_analysis": {"3/2": "noto'g'ri model: (x+1)/2"},
    }
    item.update(overrides)
    return item


class ItemMappingTests(SimpleTestCase):
    def test_read_jsonl_streams_xz_archives(self):
        import lzma
        from tempfile import TemporaryDirectory as TmpDir

        with TmpDir() as folder:
            archive = Path(folder) / "7-sinf_Fizika.ndjson.xz"
            with lzma.open(archive, "wt", encoding="utf-8") as handle:
                for index in range(3):
                    handle.write(json.dumps(sample_item(algorithm=f"fizika-{index}"),
                                            ensure_ascii=False) + "\n")
            rows = list(item_import.read_jsonl(archive))
        self.assertEqual(3, len(rows))
        self.assertEqual("fizika-2", rows[2]["algorithm"])

    def test_item_key_is_stable_and_option_sensitive(self):
        first = item_import.item_key(sample_item())
        again = item_import.item_key(sample_item())
        other = item_import.item_key(sample_item(options=["2", "-1/2", "1/2", "3/2"]))

        self.assertEqual(first, again)
        self.assertNotEqual(first, other)
        self.assertEqual(64, len(first))

    def test_grade_falls_back_to_book_name(self):
        self.assertEqual(5, item_import.grade_for(sample_item()))
        self.assertEqual(9, item_import.grade_for(sample_item(grade=0, topic="", evidence={
            "book": "9-sinf-matematika", "page": 12, "quote": "Misolni yeching va javobni yozing."})))

    def test_row_maps_options_and_answer_letter(self):
        row = item_import.row_for(sample_item(), subject_name="Matematika")

        self.assertEqual("D", row["correct_option"])
        self.assertEqual(5, row["grade"])
        self.assertEqual("EASY", row["difficulty"])
        self.assertEqual("5-sinf-matematika-2-qism — 94-bet", row["source_citation"])
        self.assertEqual({"3/2": "noto'g'ri model: (x+1)/2"}, row["distractor_analysis"])
        self.assertEqual("itemgen-v1", row["generation_model"])
        self.assertEqual("matematika-01", row["generation_config"]["algorithm"])
        self.assertIn("5-sinf-matematika-2-qism", row["tags"])
        self.assertEqual("CANDIDATE", row["verification_status"])

    def test_long_options_are_truncated(self):
        row = item_import.row_for(sample_item(options=["A" * 400, "b", "c", "d"]),
                                  subject_name="Matematika")

        self.assertEqual(item_import.OPTION_MAX, len(row["option_a"]))

    def test_row_rejects_missing_evidence_or_bad_answer(self):
        with self.assertRaises(item_import.ItemImportError):
            item_import.row_for(sample_item(answer_index=4), subject_name="Matematika")
        with self.assertRaises(item_import.ItemImportError):
            item_import.row_for(sample_item(evidence={"book": "", "page": 0, "quote": "x" * 20}),
                                subject_name="Matematika")
        with self.assertRaises(item_import.ItemImportError):
            item_import.row_for(sample_item(options=["a", "b", "c"]), subject_name="Matematika")

    def test_plan_rows_drops_invalid_and_in_batch_duplicates(self):
        plan = item_import.plan_rows(
            [sample_item(), sample_item(), sample_item(answer_index=7)],
            subject_name="Matematika")

        self.assertEqual(1, len(plan.rows))
        self.assertEqual(1, plan.duplicates)
        self.assertEqual(1, plan.rejected)


class ImportCommandTests(TestCase):
    def _write(self, directory: Path, items: list[dict]) -> Path:
        path = directory / "items.jsonl"
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items),
                        encoding="utf-8")
        return path

    def test_import_is_idempotent_and_updates_job(self):
        from api.models import Question, QuestionGenerationJob

        job = QuestionGenerationJob.objects.create(idempotency_key="testcity-import")
        with TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), [sample_item(),
                                           sample_item(question="2x + 3 = 11 tenglamani yeching.")])
            first = self._run(path, job.job_id)
            second = self._run(path, job.job_id)

        self.assertEqual(2, Question.objects.count())
        self.assertEqual(2, first["inserted"])
        self.assertEqual(0, second["inserted"])
        job.refresh_from_db()
        self.assertEqual(2, job.imported_count)
        self.assertEqual("COMPLETED", job.status)
        self.assertEqual(2, job.checkpoint["imported_rows"])
        self.assertEqual("Matematika", Question.objects.first().subject)

    def test_dry_run_writes_nothing(self):
        from api.models import Question

        with TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), [sample_item()])
            summary = self._run(path, None, "--dry-run")

        self.assertEqual(0, Question.objects.count())
        self.assertEqual(1, summary["ready"])
        self.assertTrue(summary["dry_run"])

    def test_tarix_subject_is_protected(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command("import_generated_items", subject="tarix")

    def _run(self, path: Path, job_id, *extra) -> dict:
        out: list[str] = []
        sink = type("Sink", (), {"write": lambda self, text="": out.append(text)})()
        args = ["import_generated_items", "--path", str(path)] + list(extra)
        if job_id:
            args += ["--job", str(job_id)]
        call_command(*args, stdout=sink, stderr=sink)
        text = "".join(out)
        return json.loads(text[text.index("{"):])
