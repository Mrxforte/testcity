"""Production CLI: unit resumability, honest counters, approval gate, shards.

These tests use a temporary batches root, so they never touch the real
`content/batches` state, and a tiny unit size so they stay fast.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import contracts  # noqa: E402
from production import audit, engine, packaging, state as state_module, storage, verify  # noqa: E402
from production.cli import main  # noqa: E402
from production.index import KeyIndex  # noqa: E402
from production.keys import item_key  # noqa: E402


class TemporaryBatches:
    """Point the production package at a temporary `content/batches` tree."""

    def __enter__(self) -> "TemporaryBatches":
        self._tmp = TemporaryDirectory()
        self.root = Path(self._tmp.name) / "batches"
        self.root.mkdir(parents=True)
        self._saved = {name: getattr(state_module, name) for name in
                       ("BATCHES", "STATE_PATH", "KEY_INDEX", "LOG_PATH")}
        state_module.BATCHES = self.root
        state_module.STATE_PATH = self.root / "PRODUCTION_STATE.json"
        state_module.KEY_INDEX = self.root / "index" / "keys.txt"
        state_module.LOG_PATH = self.root / "logs" / "production.log"
        return self

    def __exit__(self, *exc) -> None:
        for name, value in self._saved.items():
            setattr(state_module, name, value)
        self._tmp.cleanup()


class KeyTests(SimpleTestCase):
    def test_production_key_matches_the_app_importer(self):
        from application.assessment.item_import import item_key as app_key

        row = {"subject": "Matematika", "algorithm": "matematika-25",
               "question": "60 km/soat tezlik bilan 4 soat ...", "options": ["240", "64", "236"],
               "answer_index": 0}
        self.assertEqual(app_key(row), item_key(row))


class SeedTests(SimpleTestCase):
    def test_seed_filter_reads_round_directories(self):
        with TemporaryBatches() as batches:
            for round_name in ("round-01", "round-pilot"):
                path = batches.root / round_name / "candidates" / "unit-0000.jsonl"
                path.parent.mkdir(parents=True)
                storage.write_jsonl_atomic(path, [{
                    "subject": "matematika", "algorithm": "matematika-25",
                    "question": f"{round_name} dan savol", "answer": "1",
                }])
            self.assertEqual(len(engine.seed_existing("1")), 2)


class ExportTests(SimpleTestCase):
    def test_export_writes_one_json_file_per_subject(self):
        with TemporaryBatches() as batches:
            plan = engine.ensure_plan("1", ["matematika"], unit_size=3, shard_size=3)
            engine.run_unit("1", 0, plan, KeyIndex())
            candidates = batches.root / "round-01" / "candidates" / "unit-0000.jsonl"
            rows = [json.loads(line) for line in candidates.read_text(encoding="utf-8").splitlines() if line]
            storage.write_jsonl_atomic(candidates, rows + rows[:1])

            report = packaging.export_bank("1")

            self.assertEqual(report["subjects"], 1)
            self.assertEqual(report["duplicates_dropped"], 1)
            bank = json.loads((batches.root / "round-01" / "export" / "matematika.json")
                              .read_text(encoding="utf-8"))
            self.assertEqual(len(bank), report["items"])
            self.assertEqual(len({row["question"] for row in bank}), len(bank))
            analysis = bank[0].get("distractor_analysis") or {}
            self.assertTrue(analysis, "noto'g'ri variant izohlari eksportga tushmadi")
            wrong_option = next(option for index, option in enumerate(bank[0]["options"])
                                if index != bank[0]["answer_index"])
            self.assertIn(wrong_option, analysis)

    def test_export_writes_one_ndjson_archive_per_book(self):
        with TemporaryBatches() as batches:
            plan = engine.ensure_plan("1", ["matematika"], unit_size=3, shard_size=3)
            engine.run_unit("1", 0, plan, KeyIndex())

            report = packaging.export_book_banks("1")

            self.assertEqual(report["books"], 1)
            archive = Path(report["files"][0]["path"])
            self.assertTrue(archive.exists())
            self.assertTrue(archive.name.endswith(".ndjson.xz"))
            rows = list(storage.read_xz_shard(archive))
            self.assertEqual(len(rows), report["items"])
            manifest = json.loads((archive.parent / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["books"][0]["count"], report["items"])
            self.assertEqual(manifest["books"][0]["archive_bytes"], archive.stat().st_size)
            self.assertEqual(manifest["books"][0]["raw_sha256"],
                             report["files"][0]["raw_sha256"])
            _ = batches


class PublishTests(SimpleTestCase):
    def test_publish_writes_one_clean_file_per_subject_and_quarantines_the_rest(self):
        with TemporaryBatches() as batches:
            content = Path(batches.root).parent / "content"
            source = content / "fizika" / "generated" / "items.jsonl"
            source.parent.mkdir(parents=True)
            storage.write_jsonl_atomic(source, [
                {"subject": "fizika", "grade": 7, "question": "Jism 10 m yo'lni 2 s da bosib o'tdi, tezligini toping.",
                 "options": ["20", "5", "12", "8"], "answer_index": 1,
                 "explanation": "Tezlik = yo'l / vaqt = 10 / 2 = 5 m/s, javob 5."},
                {"subject": "fizika", "grade": 2, "question": "22 ga 10 ni qo'shing va javobni yozing.",
                 "options": ["32", "12", "3", "312"], "answer_index": 0,
                 "explanation": "22 + 10 = 32, shuning uchun javob 32 bo'ladi."},
            ])
            saved = state_module.paths.CONTENT
            state_module.paths.CONTENT = content
            try:
                report = packaging.publish(batches.root / "published")
            finally:
                state_module.paths.CONTENT = saved

            self.assertEqual(1, report["items"])
            self.assertEqual(1, report["quarantined"])
            self.assertEqual(["grade_out_of_scope"], list(report["quarantine_reasons"]))
            bank = json.loads((batches.root / "published" / "fizika.json").read_text(encoding="utf-8"))
            self.assertEqual(1, len(bank))
            self.assertEqual({"20", "12", "8"}, set(bank[0]["distractor_analysis"]))
            self.assertTrue((batches.root / "published" / "fizika.ndjson.xz").exists())


class ResumePointTests(SimpleTestCase):
    def test_next_runnable_index_skips_exhausted_algorithms(self):
        with TemporaryBatches():
            plan = {"batch": "1", "unit_size": 3, "shard_size": 3,
                    "codes": [{"code": "a-1", "subject": "a"},
                              {"code": "a-2", "subject": "a"}]}
            state_module.save_plan("1", plan)
            state_module.save_coverage("1", {"algorithms": {"a-1": {"gap": True}}, "gaps": []})
            self.assertEqual(engine.next_runnable_index("1", plan), 1)


class PinnedFamilyTests(SimpleTestCase):
    def test_fizika_grade7_families_are_pinned_and_verifiable(self):
        from itemgen.registry import algorithms_for, load_subject
        from itemgen.rng import rng_for

        load_subject("fizika")
        codes = engine.algorithm_codes("fizika")
        self.assertTrue(codes)
        self.assertTrue(all(code.startswith("fizika-7-") for code in codes), codes)
        catalog = {entry.code: entry for entry in algorithms_for("fizika")}
        validators = {name: entry.validator for name, entry in catalog.items() if entry.validator}
        for code in codes:
            passed = False
            for seed in range(5):
                try:
                    item = catalog[code].builder(
                        rng_for("pinned-test", "fizika", code, str(seed), {"level": "medium"}),
                        level="medium")
                except contracts.ItemError:
                    continue
                result = verify.verify_row(item.to_dict(), validators=validators, subject="fizika")
                if result.ok:
                    passed = True
                    break
            self.assertTrue(passed, f"{code}: hech bir urinish tekshiruvdan o'tmadi")


class VerifierTests(SimpleTestCase):
    def _items(self):
        from itemgen.registry import algorithms_for, load_subject
        from itemgen import contracts as item_contracts
        from itemgen.rng import rng_for

        load_subject("matematika")
        entry = next(item for item in algorithms_for("matematika") if item.code == "matematika-25")
        rows = []
        for index in range(6):
            rng = rng_for("verify-test", "matematika", entry.code, str(index), {})
            item = entry.builder(rng, level="medium")
            item_contracts.validate_item(item, recompute=entry.validator)
            row = item.to_dict()
            rows.append((row, entry.validator))
        return rows

    def test_good_items_pass_every_check(self):
        for row, validator in self._items():
            result = verify.verify_row(row, validators={"matematika-25": validator},
                                       subject="matematika")
            self.assertTrue(result.ok, result.problems)

    def test_wrong_answer_is_rejected(self):
        row, validator = self._items()[0]
        tampered = dict(row)
        tampered["options"] = list(row["options"])
        wrong_index = next(index for index in range(4) if index != row["answer_index"])
        tampered["answer_index"] = wrong_index
        result = verify.verify_row(tampered, validators={"matematika-25": validator},
                                   subject="matematika")
        self.assertFalse(result.ok)
        self.assertIn("recompute-tags", result.checks)

    def test_fabricated_page_is_rejected(self):
        row, validator = self._items()[0]
        tampered = json.loads(json.dumps(row))
        tampered["evidence"]["page"] = 999
        result = verify.verify_row(tampered, validators={"matematika-25": validator},
                                   subject="matematika")
        self.assertFalse(result.ok)
        self.assertTrue({"source", "topic-pin"} & set(result.checks), result.checks)

    def test_undeclared_option_is_rejected(self):
        row, validator = self._items()[0]
        tampered = json.loads(json.dumps(row))
        wrong_index = next(index for index in range(4) if index != row["answer_index"])
        tampered["options"][wrong_index] = "999999"
        result = verify.verify_row(tampered, validators={"matematika-25": validator},
                                   subject="matematika")
        self.assertFalse(result.ok)
        self.assertIn("distractors", result.checks)

    def test_multi_line_question_keeps_intentional_line_breaks(self):
        row, validator = self._items()[0]
        multi = json.loads(json.dumps(row))
        multi["question"] = "1) birinchi\nA) ikkinchi"
        result = verify.verify_row(multi, validators={"matematika-25": validator},
                                   subject="matematika")
        self.assertNotIn("contract", result.checks)

    def test_doubled_space_inside_a_line_is_rejected(self):
        row, validator = self._items()[0]
        tampered = json.loads(json.dumps(row))
        tampered["question"] = "Savol  ortiqcha bo'shliq bilan"
        result = verify.verify_row(tampered, validators={"matematika-25": validator},
                                   subject="matematika")
        self.assertIn("contract", result.checks)


class UnitTests(SimpleTestCase):
    def test_unit_is_atomic_and_resumable(self):
        with TemporaryBatches() as batches:
            plan = engine.ensure_plan("t1", ["matematika"], unit_size=3, shard_size=3)
            keys = KeyIndex()
            first = engine.run_unit("t1", 0, plan, keys)
            self.assertGreater(first["verified"], 0)
            self.assertTrue(engine.unit_files("t1", 0)["candidates"].exists())
            # same unit again is a no-op for the scheduler: the report file marks it done
            self.assertEqual(1, engine.next_unit_index("t1", plan))
            second = engine.run_unit("t1", 1, plan, keys)
            self.assertNotEqual(first["algorithm"], second["algorithm"])
            self.assertEqual(2, engine.next_unit_index("t1", plan))
            # every verified row carries a real source page and a topic
            rows = engine.load_candidates("t1")
            self.assertGreaterEqual(len(rows), 2)
            for row in rows:
                self.assertGreaterEqual(row["evidence"]["page"], 1)
                self.assertTrue(row["topic"])
                self.assertTrue(row["tags"])
            self.assertTrue(batches.root.exists())

    def test_duplicate_keys_are_not_emitted_twice(self):
        with TemporaryBatches():
            plan = engine.ensure_plan("t2", ["matematika"], unit_size=3, shard_size=3)
            keys = KeyIndex()
            engine.run_unit("t2", 0, plan, keys)
            first_keys = {item_key(row) for row in engine.load_candidates("t2")}
            engine.run_unit("t2", 1, plan, keys)
            second_keys = {item_key(row) for row in engine.load_candidates("t2")}
            self.assertTrue(first_keys < second_keys)
            self.assertEqual(len(second_keys), len(first_keys) + len(second_keys - first_keys))


class ApprovalAndShardTests(SimpleTestCase):
    def test_nothing_is_released_without_approval(self):
        with TemporaryBatches():
            plan = engine.ensure_plan("t3", ["matematika"], unit_size=4, shard_size=2)
            engine.run_unit("t3", 0, plan, KeyIndex())
            result = packaging.package("t3", shard_size=2)
            self.assertEqual("NOTHING_APPROVED", result["status"])
            self.assertEqual(0, result["released_total"])

    def test_approval_releases_shards_once(self):
        with TemporaryBatches():
            plan = engine.ensure_plan("t4", ["matematika"], unit_size=4, shard_size=2)
            engine.run_unit("t4", 0, plan, KeyIndex())
            keys = [item_key(row) for row in engine.load_candidates("t4")][:4]
            from production.approval import add_keys
            add_keys("t4", keys, approver="test-editor", notes="pytest fixture")
            first = packaging.package("t4", shard_size=2)
            self.assertEqual(2, len(first["written"]))
            self.assertEqual(4, first["released_total"])
            again = packaging.package("t4", shard_size=2)
            self.assertEqual([], again["written"], "approved shards must never be rewritten")
            counter = audit.batch_counts("t4")
            self.assertEqual(4, counter["verified_count"])
            self.assertEqual(4, counter["approved_count"])
            self.assertEqual(4, counter["released_count"])

    def test_shard_integrity_and_coverage_audit(self):
        with TemporaryBatches():
            plan = engine.ensure_plan("t5", ["matematika"], unit_size=3, shard_size=3)
            engine.run_unit("t5", 0, plan, KeyIndex())
            report = audit.audit_batch("t5")
            self.assertTrue(report["integrity"]["ok"], report["integrity"])
            self.assertEqual(1, len(report["coverage"]))
            coverage = report["coverage"][0]
            self.assertGreaterEqual(coverage["topics_covered"], 1)
            self.assertGreaterEqual(coverage["topics_total"], coverage["topics_covered"])

    def test_shard_is_never_overwritten(self):
        with TemporaryBatches():
            path = state_module.batch_dir("t6") / "shards" / "shard-0001.jsonl.xz"
            storage.write_xz_shard(path, [{"a": 1}])
            with self.assertRaises(storage.StorageError):
                storage.write_xz_shard(path, [{"a": 2}])


class CliTests(SimpleTestCase):
    def test_status_run_audit_roundtrip(self):
        with TemporaryBatches():
            self.assertEqual(0, main(["run", "--batch", "c1", "--units", "1",
                                      "--unit-size", "3", "--subjects", "matematika",
                                      "--shard-size", "3"]))
            self.assertEqual(0, main(["status", "--batch", "c1"]))
            self.assertEqual(0, main(["audit", "--batch", "c1", "--subjects", "matematika"]))
            state = state_module.load_state()
            self.assertEqual("c1", state["batch"])
            self.assertGreater(state["verified_count"], 0)
            self.assertEqual(0, state["released_count"])
            self.assertEqual("IN_PROGRESS", state["status"])
            self.assertEqual("APPROVAL_REQUIRED", state["gate"])

    def test_resume_continues_from_the_next_unit(self):
        with TemporaryBatches():
            main(["run", "--batch", "c2", "--units", "1", "--unit-size", "2",
                  "--subjects", "matematika", "--shard-size", "10"])
            first = state_module.load_state()["next_execution_unit"]["unit"]
            main(["resume", "--units", "1"])
            state = state_module.load_state()
            self.assertEqual(int(first) + 1, int(state["next_execution_unit"]["unit"]))
            self.assertTrue(engine.unit_files("c2", int(first))["report"].exists())

    def test_approve_rejects_unknown_keys(self):
        with TemporaryBatches():
            main(["run", "--batch", "c3", "--units", "1", "--unit-size", "2",
                  "--subjects", "matematika", "--shard-size", "10"])
            path = state_module.batch_dir("c3") / "approval-input.json"
            path.write_text(json.dumps({"approved": ["deadbeef"]}), encoding="utf-8")
            self.assertEqual(0, main(["approve", "--batch", "c3", "--file", str(path),
                                      "--approver", "editor"]))
            from production.approval import load_approvals
            self.assertEqual(0, load_approvals("c3").count)


class ContractSanityTests(SimpleTestCase):
    def test_verified_item_matches_item_contract(self):
        with TemporaryBatches():
            plan = engine.ensure_plan("t7", ["matematika"], unit_size=2, shard_size=2)
            engine.run_unit("t7", 0, plan, KeyIndex())
            for row in engine.load_candidates("t7"):
                item = verify.to_item(row)
                contracts.validate_item(item)
                self.assertEqual(4, len(item.options))
                self.assertNotEqual("", item.topic)
