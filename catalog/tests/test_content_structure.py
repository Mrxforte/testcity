"""Content contract (content/RULES.md) must be enforced, not just documented."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from application.seeds import SUBJECT_DEFINITIONS, default_certificate_programs
from domain.assessment.directions import direction_codes

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CONTENT = BASE_DIR / "content"


def _load_validator():
    path = CONTENT / "tools" / "validate_structure.py"
    spec = importlib.util.spec_from_file_location("content_validate_structure", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


VALIDATOR = _load_validator()


class ContentContractTests(SimpleTestCase):
    def test_repository_content_matches_contract(self):
        problems = VALIDATOR.validate(CONTENT)
        errors = [str(p) for p in problems if p.level == "error"]
        self.assertEqual([], errors)

    def test_every_subject_folder_has_profile(self):
        catalogue = {code for code, *_ in SUBJECT_DEFINITIONS}
        folders = VALIDATOR.subject_dirs(CONTENT)
        self.assertTrue(folders)
        for folder in folders:
            with self.subTest(subject=folder.name):
                profile = VALIDATOR.subject_profile(CONTENT, folder.name)
                self.assertIsNotNone(profile, f"{folder.name}: PROFILE.json yo'q")
                self.assertEqual(folder.name, profile["code"])
                self.assertEqual(profile["code"], profile["catalog_subject"])
                self.assertIn(profile["code"], catalogue)

    def test_tarix_direction_cards_match_domain(self):
        profile = VALIDATOR.subject_profile(CONTENT, "tarix")
        self.assertIsNotNone(profile)
        declared = {entry["code"] for entry in profile["directions"]}
        self.assertEqual(set(direction_codes()), declared)

    def test_certificate_profiles_match_exam_programs(self):
        programs = {program.code: program for program in default_certificate_programs()}
        profiles = sorted((CONTENT / "certificates").glob("*.json"))
        self.assertTrue(profiles, "content/certificates/ bo'sh bo'lmasligi kerak")
        for path in profiles:
            with self.subTest(certificate=path.stem):
                profile = json.loads(path.read_text(encoding="utf-8"))
                program = programs.get(profile["code"])
                self.assertIsNotNone(program, f"{profile['code']} ExamProgram seed'larida yo'q")
                self.assertEqual(program.kind.value, profile["kind"])
                self.assertEqual(program.kind.family.value, profile["family"])
                self.assertEqual(program.subject_code, profile["subject"] or "")
                self.assertEqual(program.max_score, profile["total_score"])
                expected = {
                    section.code: (section.max_score, section.question_count)
                    for section in program.sections
                }
                actual = {
                    section["code"]: (section["max_score"], section["question_count"])
                    for section in profile["sections"]
                }
                self.assertEqual(expected, actual)


class ContentContractDetectorTests(SimpleTestCase):
    """The validator must fail on structural breaks, not only report them."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.subject = self.root / "demo"
        self.book = self.subject / "books" / "5-sinf_Demo"
        (self.book / "source").mkdir(parents=True)
        (self.book / "source" / "Demo.txt").write_text("Demo matni", encoding="utf-8")
        (self.book / "source" / "topics.json").write_text("[]", encoding="utf-8")
        (self.subject / "README.md").write_text("# Demo", encoding="utf-8")
        self.write_profile()

    def write_profile(self, **overrides) -> None:
        profile = {
            "code": "demo",
            "name": "Demo",
            "version": "1.0.0",
            "updated": "2026-11-21",
            "status": "facts",
            "category": "natural",
            "catalog_subject": "demo",
            "archetype": "fact_extraction",
            "evidence_policy": "textbook",
            "grades": [5],
            "facts_layout": "kind_files",
            "books": ["5-sinf_Demo"],
            "source_requirements": {"text": True, "topics": True, "note": ""},
            "record_contract": {
                "required": ["kind", "page", "evidence", "book"],
                "evidence_min_chars": 12,
                "blocked_quality": ["ocr"],
            },
            "fact_kinds": {"definition": {"required": ["term", "definition"], "questionable": True}},
            "directions": [],
            "generators": [],
            "knowledge": {"layout": "none"},
            "references": [],
            "certificates": [],
            "sources": {},
            "quality": {"ocr_books": [], "notes": []},
            "change_log": [{"version": "1.0.0", "date": "2026-11-21", "change": "test"}],
        }
        profile.update(overrides)
        (self.subject / "PROFILE.json").write_text(
            json.dumps(profile, ensure_ascii=False), encoding="utf-8"
        )

    def write_facts(self, kind: str, items: list[dict]) -> None:
        path = self.book / "facts" / f"{kind}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"book": "5-sinf_Demo", "kind": kind, "count": len(items), "items": items},
                       ensure_ascii=False),
            encoding="utf-8",
        )

    def errors(self) -> list[str]:
        return [str(p) for p in VALIDATOR.validate(self.root, with_certificates=False)
                if p.level == "error"]

    def test_clean_fixture_passes(self):
        self.write_facts("definition", [{
            "kind": "definition", "page": 3, "book": "5-sinf_Demo",
            "evidence": "Fotosintez — yashil o'simliklarda organik modda hosil bo'lishi.",
            "term": "fotosintez", "definition": "Fotosintez — organik modda hosil bo'lishi.",
        }])
        self.assertEqual([], self.errors())

    def test_missing_profile_is_reported(self):
        (self.subject / "PROFILE.json").unlink()
        self.assertTrue(any("PROFILE.json" in message for message in self.errors()))

    def test_undeclared_fact_kind_is_reported(self):
        self.write_facts("ghost", [{
            "kind": "ghost", "page": 1, "book": "5-sinf_Demo",
            "evidence": "Darslik matnidan olingan uzun iqtibos.", "value": "x",
        }])
        self.assertTrue(any("e'lon qilinmagan" in message for message in self.errors()))

    def test_seed_with_wrong_answer_is_reported(self):
        self.write_profile(
            status="questions",
            generators=["seed_templates"],
            knowledge={
                "layout": "graph",
                "artifacts": ["seeds.jsonl"],
                "seed_templates": ["term_definition"],
            },
            directions=[{"code": "TERM", "name": "Tushunchalar", "source_kinds": ["definition"]}],
        )
        knowledge = self.subject / "knowledge"
        knowledge.mkdir()
        seed = {
            "id": "s1", "template": "term_definition", "question": "Fotosintez nima?",
            "options": ["A", "B", "C", "D"], "answer": "A", "answer_index": 2,
            "explanation": "Manba: 3-bet.", "evidence": "Fotosintez — organik modda hosil bo'lishi.",
            "page": 3, "book": "5-sinf_Demo", "quality": "text",
        }
        (knowledge / "seeds.jsonl").write_text(json.dumps(seed, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertTrue(any("options[answer_index]" in message or "answer" in message
                            for message in self.errors()))


class ArchetypeRegistryTests(SimpleTestCase):
    """Fan turlari registrdan keladi: yangi fan turi kod o'zgartirmasdan qo'shiladi."""

    def setUp(self) -> None:
        self.schema = VALIDATOR.load_schema(CONTENT)

    def test_schema_registries_are_not_empty(self):
        self.assertGreaterEqual(len(self.schema["archetypes"]), 4)
        self.assertIn("textbook", self.schema["policies"])
        self.assertIn("spec", self.schema["policies"])
        self.assertIn("original", self.schema["policies"])
        self.assertIn("seed_templates", self.schema["generators"])
        self.assertIn("national", self.schema["cert_families"])
        self.assertIn("international", self.schema["cert_families"])

    def test_every_profile_uses_registered_archetype_and_generators(self):
        for folder in VALIDATOR.subject_dirs(CONTENT):
            with self.subTest(subject=folder.name):
                profile = VALIDATOR.subject_profile(CONTENT, folder.name)
                self.assertIn(profile["archetype"], self.schema["archetypes"])
                for code in profile.get("generators") or []:
                    self.assertIn(code, self.schema["generators"])

    def test_every_catalog_subject_has_profile(self):
        catalog = VALIDATOR.catalog_subjects(BASE_DIR)
        self.assertEqual(11, len(catalog), "app katalogidagi fanlar soni o'zgargan")
        for code in catalog:
            with self.subTest(subject=code):
                self.assertIsNotNone(
                    VALIDATOR.subject_profile(CONTENT, code),
                    f"{code}: content/{code}/PROFILE.json yo'q (RULES.md 5-bo'lim)",
                )

    def test_certificate_kinds_cover_repository_profiles(self):
        for path in sorted((CONTENT / "certificates").glob("*.json")):
            profile = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(certificate=path.stem):
                family = self.schema["cert_families"][profile["family"]]
                kinds = self.schema["cert_kinds"]
                self.assertEqual(kinds[profile["kind"]]["family"], profile["family"])
                self.assertIn(profile["score_mode"], family["score_modes"])


class ArchetypeScaffoldTests(SimpleTestCase):
    """--new-subject / --new-certificate: notanish fan yoki imtihon darhol shartnomaga tushadi."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def errors(self, with_certificates: bool = False) -> list[str]:
        return [str(p) for p in VALIDATOR.validate(self.root, with_certificates=with_certificates)
                if p.level == "error"]

    def test_new_language_subject_scaffold_passes_contract(self):
        path = VALIDATOR.new_subject(self.root, "yangi-til", "skill_language", "Yangi til")
        self.assertTrue(path.exists())
        profile = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual("skill_language", profile["archetype"])
        self.assertEqual("spec", profile["evidence_policy"])
        self.assertEqual([], self.errors())

    def test_new_subject_rejects_unknown_archetype(self):
        with self.assertRaises(SystemExit):
            VALIDATOR.new_subject(self.root, "ghost-fan", "not_a_real_archetype")

    def test_new_certificate_scaffold_passes_contract(self):
        path = VALIDATOR.new_certificate(
            self.root, "dtm", "national", "national_certificate", subject="tarix", name="DTM",
        )
        profile = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual("planned", profile["status"])
        self.assertEqual([], self.errors(with_certificates=True))

    def test_new_certificate_rejects_unregistered_kind(self):
        with self.assertRaises(SystemExit):
            VALIDATOR.new_certificate(self.root, "gre", "international", "gre")
        # registrga qo'shilsa, o'sha kod bilan yaratiladi
        schema_path = self.root / "schema"
        schema_path.mkdir()
        (schema_path / "certificate_kinds.json").write_text(
            json.dumps({"families": VALIDATOR.load_schema(CONTENT)["cert_families"],
                        "kinds": {**VALIDATOR.load_schema(CONTENT)["cert_kinds"],
                                  "gre": {"family": "international", "name": "GRE", "score_mode": "sum"}}}),
            encoding="utf-8",
        )
        self.assertTrue(VALIDATOR.new_certificate(self.root, "gre", "international", "gre").exists())

    def test_spec_policy_accepts_spec_ref_instead_of_page(self):
        subject = self.root / "skills"
        book = subject / "books" / "5-sinf_Skills"
        (book / "source").mkdir(parents=True)
        (book / "source" / "Skills.txt").write_text("matn", encoding="utf-8")
        (book / "source" / "topics.json").write_text("[]", encoding="utf-8")
        (subject / "README.md").write_text("# Skills", encoding="utf-8")
        profile = {
            "code": "skills", "name": "Skills", "version": "0.1.0", "updated": "2026-11-21",
            "status": "facts", "category": "language", "catalog_subject": "skills",
            "archetype": "skill_language", "evidence_policy": "spec",
            "grades": [5], "facts_layout": "kind_files", "books": ["5-sinf_Skills"],
            "source_requirements": {"text": True, "topics": True, "note": ""},
            "record_contract": {"required": ["kind", "evidence", "spec_ref"],
                                "evidence_min_chars": 12, "blocked_quality": ["ocr"]},
            "fact_kinds": {"grammar_rule": {"required": ["rule"], "questionable": True}},
            "directions": [], "generators": [], "knowledge": {"layout": "none"},
            "references": [], "certificates": [], "sources": {},
            "quality": {"ocr_books": [], "notes": []},
            "change_log": [{"version": "0.1.0", "date": "2026-11-21", "change": "test"}],
        }
        (subject / "PROFILE.json").write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
        (book / "facts").mkdir()
        (book / "facts" / "grammar_rule.json").write_text(json.dumps({
            "book": "5-sinf_Skills", "kind": "grammar_rule", "count": 1,
            "items": [{
                "kind": "grammar_rule", "book": "5-sinf_Skills",
                "evidence": "Present Simple uchinchi shaxsda -s qo'shimchasini oladi.",
                "spec_ref": "CEFR A2, grammar list 3.1", "rule": "Present Simple +s",
            }],
        }, ensure_ascii=False), encoding="utf-8")

        problems = VALIDATOR.validate(self.root, with_certificates=False)
        self.assertEqual([], [str(p) for p in problems if p.level == "error"])
        self.assertEqual([], [str(p) for p in problems if p.gate])

    def test_unregistered_archetype_is_reported(self):
        subject = self.root / "demo"
        subject.mkdir()
        (subject / "README.md").write_text("# Demo", encoding="utf-8")
        (subject / "PROFILE.json").write_text(json.dumps({
            "code": "demo", "name": "Demo", "version": "0.1.0", "updated": "2026-11-21",
            "status": "planned", "category": "natural", "catalog_subject": "demo",
            "archetype": "nonsense", "grades": [5], "facts_layout": "kind_files", "books": [],
            "source_requirements": {"text": True, "topics": True, "note": ""},
            "record_contract": {"required": ["kind", "evidence"], "evidence_min_chars": 12},
            "fact_kinds": {}, "directions": [], "generators": [], "knowledge": {"layout": "none"},
            "references": [], "certificates": [], "sources": {},
            "quality": {"ocr_books": [], "notes": []},
            "change_log": [{"version": "0.1.0", "date": "2026-11-21", "change": "test"}],
        }, ensure_ascii=False), encoding="utf-8")
        self.assertTrue(any("archetype=nonsense" in message for message in self.errors()))
