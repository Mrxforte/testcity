"""Exam research registry: source provenance and question-pattern integrity.

The research protocol allows no invented sources, so these tests are guardrails:
official patterns must cite official sources, every pattern must resolve its refs,
and thin evidence must be reported as a gap instead of being silently accepted.
"""
from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]
TOOLS = BASE_DIR / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import exam_registry  # noqa: E402
from contentlib import jsonio  # noqa: E402


def source(source_id="dtm-official", classification="official", **overrides):
    payload = {
        "id": source_id,
        "url": "https://uzbmb.uz/example",
        "publisher": "UZBMB",
        "classification": classification,
        "verified_at": "2026-11-28",
        "scope": "DTM",
        "claims": ["test topshirish formati"],
        "confidence": "high",
    }
    payload.update(overrides)
    return payload


def pattern(pattern_id="dtm-matematika-01", classification="official_spec", sources=("dtm-official",), **overrides):
    payload = {
        "id": pattern_id,
        "exam": "DTM",
        "exam_version": "2026",
        "subject": "matematika",
        "classification": classification,
        "sources": list(sources),
        "structure": "Berilgan tenglamani yechish, 4 variant",
        "competency": "algebra.linear",
        "reasoning_strategy": "multi_step_symbolic",
        "distractor_logic": "teskari ishora, kasr xatosi",
        "validation": "sympy qayta hisoblash",
        "grades": [9, 10, 11],
    }
    payload.update(overrides)
    return payload


class RegistryFileTests(SimpleTestCase):
    def _write(self, directory: Path, sources, patterns) -> tuple[Path, Path]:
        sources_path = directory / "sources.json"
        patterns_path = directory / "patterns.json"
        jsonio.write_json(sources_path, {"version": "1.0.0", "sources": sources})
        jsonio.write_json(patterns_path, {"version": "1.0.0", "patterns": patterns})
        return sources_path, patterns_path

    def test_valid_payload_round_trips(self):
        with TemporaryDirectory() as tmp:
            sources_path, patterns_path = self._write(
                Path(tmp),
                [source(),
                 source("dtm-prep-1", "independent", url="https://talabamakon.uz/a"),
                 source("dtm-prep-2", "independent", url="https://abiturtest.uz/b")],
                [pattern(sources=("dtm-official", "dtm-prep-1", "dtm-prep-2"))])
            sources = exam_registry.load_sources(sources_path)
            patterns = exam_registry.load_patterns(patterns_path)

            self.assertEqual([], exam_registry.gaps(sources, patterns))
            self.assertEqual("official", sources[0].classification)
            self.assertEqual("official_spec", patterns[0].classification)
            exam_registry.validate(sources, patterns)  # cross refs must resolve

    def test_official_pattern_without_official_source_is_rejected(self):
        with TemporaryDirectory() as tmp:
            sources_path, patterns_path = self._write(
                Path(tmp), [source(classification="independent")], [pattern()])
            sources = exam_registry.load_sources(sources_path)
            patterns = exam_registry.load_patterns(patterns_path)

            with self.assertRaises(exam_registry.RegistryError):
                exam_registry.validate(sources, patterns)

    def test_unknown_source_reference_is_rejected(self):
        with TemporaryDirectory() as tmp:
            sources_path, patterns_path = self._write(
                Path(tmp), [source()], [pattern(sources=("yo-q",))])
            sources = exam_registry.load_sources(sources_path)
            patterns = exam_registry.load_patterns(patterns_path)

            with self.assertRaises(exam_registry.RegistryError):
                exam_registry.validate(sources, patterns)

    def test_non_http_url_and_bad_classification_are_rejected(self):
        with TemporaryDirectory() as tmp:
            bad_url, _ = self._write(Path(tmp), [source(url="ftp://x")], [pattern()])
            with self.assertRaises(exam_registry.RegistryError):
                exam_registry.load_sources(bad_url)

            bad_class, _ = self._write(Path(tmp), [source(classification="blog")], [pattern()])
            with self.assertRaises(exam_registry.RegistryError):
                exam_registry.load_sources(bad_class)

    def test_thin_evidence_is_reported_as_gap(self):
        with TemporaryDirectory() as tmp:
            sources_path, patterns_path = self._write(Path(tmp), [source()], [pattern()])
            gaps = exam_registry.validate(exam_registry.load_sources(sources_path),
                                          exam_registry.load_patterns(patterns_path))

            self.assertTrue(any("DTM" in message and "manba" in message for message in gaps), gaps)

    def test_matrix_lists_official_and_independent_urls(self):
        with TemporaryDirectory() as tmp:
            sources_path, patterns_path = self._write(
                Path(tmp),
                [source(), source("dtm-third", "independent", url="https://talabamakon.uz/x")],
                [pattern(sources=("dtm-official", "dtm-third"))])
            rows = exam_registry.matrix(exam_registry.load_sources(sources_path),
                                        exam_registry.load_patterns(patterns_path))

            self.assertEqual(1, len(rows))
            self.assertEqual(["https://uzbmb.uz/example"], rows[0]["official"])
            self.assertEqual(["https://talabamakon.uz/x"], rows[0]["independent"])
            self.assertEqual(1, rows[0]["official_patterns"])


class RepositoryRegistryTests(SimpleTestCase):
    def test_shipped_registry_respects_the_contract(self):
        if not exam_registry.SOURCES_FILE.exists() or not exam_registry.PATTERNS_FILE.exists():
            self.skipTest("tadqiqot registri hali to'ldirilmagan")
        sources = exam_registry.load_sources()
        patterns = exam_registry.load_patterns()

        exam_registry.validate(sources, patterns)  # raises on contract violation
        self.assertTrue(patterns, "kamida bitta tekshirilgan pattern kerak")
