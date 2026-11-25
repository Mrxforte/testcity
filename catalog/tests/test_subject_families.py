"""Per-subject structural rules: one book shape per subject family, not one for all."""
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


FACTS = load_tool("extract_structural_facts")
SYNC = load_tool("sync_content")
STRUCTURE = load_tool("build_book_structure")
VALIDATOR = load_tool("validate_structure")

SCIENCE_TEXT = """<<<PAGE 1>>>
1-§. Teleskoplar
Teleskop – osmon jismlarini kuzatish uchun asbob.
Yorug'likning tarqalish qonuni barcha muhitlarda bajariladi.
Quyoshning diametri 1 392 000 km ga teng.
Tajriba: linza orqali quyosh nurini yig'ish.
1. Teleskopning vazifasini ayting.
"""

HUMANITIES_TEXT = """<<<PAGE 1>>>
1-§. Davlat va huquq
Konstitutsiya – davlatning asosiy qonuni.
1992-yilda O'zbekiston Respublikasi Konstitutsiyasi qabul qilingan.
Alisher Navoiy (1441–1501) buyuk shoir va davlat arbobi.
Har bir fuqaro qonunga rioya qilishi shart.
1. Konstitutsiya qanday qabul qilingan?
"""

ARTS_TEXT = """<<<PAGE 1>>>
1-§. Qog'oz bilan ishlash
Qaychi – qog'oz kesish uchun asbob.
Ish uchun qog'oz va yelim kerak bo'ladi.
Buklash usulida yasash ketma-ketligi quyidagicha.
Xavfsizlik: qaychi bilan ehtiyotkorlik bilan ishlang.
1. Qaychi bilan nima qilinadi?
"""

ECONOMICS_TEXT = """<<<PAGE 1>>>
1-§. Bozor iqtisodiyoti
Bozor – tovar va xizmatlar ayirboshlanadigan joy.
Inflyatsiya darajasi 12 foizni tashkil etdi.
Tadbirkorlik faoliyati qonun bilan tartibga solinadi.
Ishlab chiqarish jarayoni xomashyodan boshlanadi.
1. Bozor nima?
"""


class SubjectRuleTests(SimpleTestCase):
    def test_each_domain_has_its_own_fact_kinds(self):
        rules = FACTS.SUBJECT_RULES
        science = set(rules["astronomiya"]["kinds"])
        humanities = set(rules["huquq"]["kinds"])
        arts = set(rules["musiqa"]["kinds"])
        economics = set(rules["iqtisod"]["kinds"])

        self.assertIn("quantity", science)
        self.assertIn("event", humanities)
        self.assertIn("tool", arts)
        self.assertIn("indicator", economics)
        self.assertNotEqual(science, humanities)
        self.assertNotEqual(arts, economics)
        self.assertNotIn("law", arts)

    def test_every_subject_declares_archetype_and_family(self):
        for subject, rule in FACTS.SUBJECT_RULES.items():
            with self.subTest(subject=subject):
                self.assertIn(rule["archetype"], {
                    "fact_extraction", "problem_solving", "skill_language",
                    "data_interpretation"})
                self.assertIn(rule["family"], FACTS.FAMILY_EXTRACTORS)
                self.assertTrue(rule["kinds"])


class FamilyExtractionTests(SimpleTestCase):
    def extract(self, subject: str, text: str) -> dict:
        family = FACTS.SUBJECT_RULES[subject]["family"]
        pages = FACTS.split_pages(text)
        return FACTS.FAMILY_EXTRACTORS[family](pages, "5-sinf-demo", subject)

    def test_science_book_yields_law_quantity_experiment(self):
        facts = self.extract("astronomiya", SCIENCE_TEXT)

        self.assertTrue(facts["law"])
        self.assertTrue(facts["quantity"])
        quantity = facts["quantity"][0]
        self.assertEqual("1392000", quantity["value"])
        self.assertEqual("km", quantity["unit"])
        self.assertTrue(facts["experiment"])
        self.assertIn("teleskop", facts["definition"][0]["term"].lower())

    def test_humanities_book_yields_events_persons_rules(self):
        facts = self.extract("huquq", HUMANITIES_TEXT)

        self.assertTrue(facts["event"])
        self.assertEqual(1992, facts["event"][0]["year"])
        self.assertTrue(facts["person"])
        self.assertEqual(1441, int(facts["person"][0]["born"]))
        self.assertTrue(facts["rule"])

    def test_arts_book_yields_tools_materials_safety(self):
        facts = self.extract("texnologiya", ARTS_TEXT)

        self.assertTrue(facts["tool"])
        self.assertTrue(facts["material"])
        self.assertTrue(facts["safety"])
        self.assertTrue(facts["technique"])

    def test_economics_book_yields_indicator_and_law(self):
        facts = self.extract("iqtisod", ECONOMICS_TEXT)

        self.assertTrue(facts["indicator"])
        self.assertEqual("12", facts["indicator"][0]["value"])
        self.assertTrue(facts["law"])

    def test_facts_carry_book_and_grade(self):
        facts = self.extract("astronomiya", SCIENCE_TEXT)

        for items in facts.values():
            for item in items:
                self.assertEqual("5-sinf-demo", item["book"])
                self.assertEqual(5, item["grade"])
                self.assertGreaterEqual(len(item["evidence"]), 12)


class SyncSelectionTests(SimpleTestCase):
    def test_cross_subject_copy_is_skipped(self):
        item = {"subject": "fizika", "title": "11-sinf-astronomiya", "grade": 11}

        self.assertTrue(SYNC.is_cross_subject(item, ["fizika", "astronomiya"]))

    def test_shorter_subject_code_is_not_a_conflict(self):
        item = {"subject": "jismoniy-tarbiya", "title": "1-sinf-jismoniy-tarbiya", "grade": 1}

        self.assertFalse(SYNC.is_cross_subject(item, ["jismoniy-tarbiya", "tarbiya"]))

    def test_same_grade_different_books_are_kept(self):
        item = {"subject": "tarbiya", "title": "9-sinf-tarbiya", "grade": 9}

        self.assertFalse(SYNC.is_cross_subject(item, ["tarbiya", "odobnoma"]))

    def test_book_dir_prefers_same_edition(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo" / "books"
            for name, year in (("5-sinf-demo", 2017), ("5-sinf-demo-2020-1nashr", 2020)):
                (root / name / "source").mkdir(parents=True)
                (root / name / "source" / "metadata.json").write_text(
                    json.dumps({"year": year}), encoding="utf-8")
            original_content = SYNC.CONTENT
            SYNC.CONTENT = Path(tmp)
            try:
                found = SYNC.find_book_dir("demo", "5-sinf-demo", {"year": 2020})
            finally:
                SYNC.CONTENT = original_content

        self.assertEqual("5-sinf-demo-2020-1nashr", found.name)


class StructureCoverageTests(SimpleTestCase):
    def build(self, page_bodies: dict[int, str], total_pages: int,
              evidence_pages: list[int]) -> dict:
        with TemporaryDirectory() as tmp:
            book = Path(tmp) / "5-sinf-demo"
            (book / "source").mkdir(parents=True)
            (book / "facts").mkdir()
            text = "".join(
                f"<<<PAGE {index}>>>\n{page_bodies.get(index, 'qisqa')}\n"
                for index in range(1, total_pages + 1))
            (book / "source" / "Demo.txt").write_text(text, encoding="utf-8")
            items = [{"kind": "definition", "page": page, "book": "5-sinf-demo",
                      "evidence": "Ta'rif matni darslikdan olingan.",
                      "term": "tushuncha", "definition": "ta'rif matni"}
                     for page in evidence_pages]
            (book / "facts" / "definition.json").write_text(
                json.dumps({"book": "5-sinf-demo", "kind": "definition",
                            "count": len(items), "items": items}), encoding="utf-8")
            structure, _chunks = STRUCTURE.build_book(
                book, "demo", "fact_extraction", STRUCTURE.load_schema())
        return structure

    def test_image_heavy_book_uses_text_page_coverage(self):
        # 20 pages, only 4 have real text, and all of those carry facts.
        long_text = "Darslik matni. " * 12  # > 100 chars
        structure = self.build({1: long_text, 2: long_text, 3: long_text, 4: long_text},
                               20, [1, 2, 3, 4])

        self.assertEqual(0.2, structure["coverage"]["page_coverage"])
        self.assertEqual(1.0, structure["coverage"]["text_page_coverage"])
        self.assertNotIn("blocked", structure["training"])

    def test_thin_source_is_marked_no_text_layer(self):
        structure = self.build({}, 12, [])

        self.assertEqual("no_text_layer", structure["training"]["blocked"])
        self.assertFalse(structure["training"]["ready"])

    def test_low_coverage_is_quality_debt_not_error(self):
        with TemporaryDirectory() as tmp:
            subject = Path(tmp) / "demo"
            book = subject / "books" / "5-sinf-demo"
            (book / "source").mkdir(parents=True)
            (book / "facts").mkdir()
            (book / "structure").mkdir()
            (book / "source" / "Demo.txt").write_text(
                "<<<PAGE 1>>>\n" + "Matn. " * 40 + "\n<<<PAGE 2>>>\n" + "Matn. " * 40,
                encoding="utf-8")
            (book / "source" / "topics.json").write_text("[]", encoding="utf-8")
            (book / "facts" / "definition.json").write_text(json.dumps({
                "book": "5-sinf-demo", "kind": "definition", "count": 1,
                "items": [{"kind": "definition", "page": 1, "book": "5-sinf-demo",
                           "evidence": "Fotosintez — organik modda hosil bo'lishi.",
                           "term": "Fotosintez", "definition": "organik modda hosil bo'lishi."}],
            }), encoding="utf-8")
            (book / "structure" / "structure.json").write_text(json.dumps({
                "book": "5-sinf-demo", "subject": "demo", "archetype": "fact_extraction",
                "grade": 5, "source": {"pages": 2, "chars": 200},
                "layers": {"facts": {"records": 1, "kinds": {"definition": 1},
                                     "kinds_total": 1}, "knowledge": {}},
                "chunks": {"unit": "section", "count": 0, "file": "structure/chunks.jsonl"},
                "coverage": {"page_coverage": 0.0, "text_page_coverage": 0.0},
                "training": {"ready": False},
            }), encoding="utf-8")
            (book / "structure" / "chunks.jsonl").write_text("", encoding="utf-8")
            (subject / "README.md").write_text("# demo", encoding="utf-8")
            (subject / "PROFILE.json").write_text(json.dumps({
                "code": "demo", "name": "Demo", "version": "1.0.0", "updated": "2026-11-25",
                "status": "facts", "category": "natural", "catalog": False,
                "catalog_subject": "demo", "archetype": "fact_extraction",
                "evidence_policy": "textbook", "grades": [5], "facts_layout": "kind_files",
                "books": ["5-sinf-demo"],
                "source_requirements": {"text": True, "topics": True, "note": ""},
                "record_contract": {"required": ["kind", "page", "evidence", "book"],
                                    "evidence_min_chars": 12, "blocked_quality": ["ocr"]},
                "fact_kinds": {"definition": {"required": ["term", "definition"],
                                              "questionable": True}},
                "directions": [], "generators": [], "knowledge": {"layout": "none"},
                "structure": {"artifact": "structure/structure.json",
                              "chunks": "structure/chunks.jsonl",
                              "chunk_unit": "section",
                              "min_page_coverage": 0.5, "min_fact_kinds": 5},
                "references": [], "certificates": [], "sources": {},
                "quality": {"ocr_books": [], "notes": []},
                "change_log": [{"version": "1.0.0", "date": "2026-11-25", "change": "test"}],
            }), encoding="utf-8")

            problems = VALIDATOR.validate(Path(tmp))

        errors = [str(p) for p in problems if p.level == "error"]
        gates = [str(p) for p in problems if p.level == "warn" and "minimal" in str(p)]
        self.assertEqual([], errors)
        self.assertTrue(gates)
