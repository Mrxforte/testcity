"""Question-pattern registry: researched exam patterns with source provenance.

The registry is **data**, not code: `content/exams/sources.json` records every
source (URL, publisher, dates, classification, claim, confidence, conflicts) and
`content/exams/patterns.json` records question-generation patterns that cite those
sources. This module loads both, enforces the integrity rules and renders the
source-comparison matrix required by the research protocol.

Rules enforced here (they exist to stop fabricated research):
* every source URL is http(s), every source has a classification and a verified date;
* every pattern cites at least one existing source;
* a pattern marked `official_spec` must cite at least one `official` source;
* patterns inferred from third-party material must be marked `inferred`;
* an exam with fewer than three independent sources is reported as a gap, not hidden.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import jsonio, paths  # noqa: E402

EXAMS_DIR = paths.CONTENT / "exams"
SOURCES_FILE = EXAMS_DIR / "sources.json"
PATTERNS_FILE = EXAMS_DIR / "patterns.json"

CLASSIFICATIONS = ("official", "independent", "community")
PATTERN_CLASSIFICATIONS = ("official_spec", "inferred")
CONFIDENCE = ("high", "medium", "low")
MIN_INDEPENDENT_SOURCES = 3


class RegistryError(ValueError):
    """Raised when the research data breaks the provenance contract."""


@dataclass
class Source:
    id: str
    url: str
    publisher: str
    classification: str
    verified_at: str
    scope: str = ""
    published: str = ""
    exam_version: str = ""
    claims: list[str] = field(default_factory=list)
    confidence: str = "medium"
    conflicts: str = ""

    @property
    def is_official(self) -> bool:
        return self.classification == "official"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "url": self.url, "publisher": self.publisher,
            "classification": self.classification, "verified_at": self.verified_at,
            "scope": self.scope, "published": self.published,
            "exam_version": self.exam_version, "claims": list(self.claims),
            "confidence": self.confidence, "conflicts": self.conflicts,
        }


@dataclass
class Pattern:
    id: str
    exam: str
    subject: str
    classification: str
    sources: list[str]
    exam_version: str = ""
    family: str = "problem"
    grades: tuple[int, ...] = ()
    competency: str = ""
    reasoning_strategy: str = ""
    structure: str = ""
    distractor_logic: str = ""
    validation: str = ""
    confidence: str = "medium"
    levels: tuple[str, ...] = ()
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "exam": self.exam, "subject": self.subject,
            "classification": self.classification, "sources": list(self.sources),
            "exam_version": self.exam_version, "family": self.family,
            "grades": list(self.grades), "competency": self.competency,
            "reasoning_strategy": self.reasoning_strategy, "structure": self.structure,
            "distractor_logic": self.distractor_logic, "validation": self.validation,
            "confidence": self.confidence, "levels": list(self.levels),
            "notes": self.notes,
        }


def _require(payload: dict, key: str, where: str) -> Any:
    if key not in payload or payload[key] in ("", None, [], ()):
        raise RegistryError(f"{where}: '{key}' majburiy")
    return payload[key]


def load_sources(path: Path | None = None) -> list[Source]:
    payload = jsonio.load_json(path or SOURCES_FILE, {"sources": []})
    sources: list[Source] = []
    seen: set[str] = set()
    for index, entry in enumerate(payload.get("sources", [])):
        where = f"sources[{index}]"
        source = Source(
            id=_require(entry, "id", where),
            url=_require(entry, "url", where),
            publisher=_require(entry, "publisher", where),
            classification=_require(entry, "classification", where),
            verified_at=_require(entry, "verified_at", where),
            scope=entry.get("scope", ""), published=entry.get("published", ""),
            exam_version=entry.get("exam_version", ""),
            claims=list(entry.get("claims", [])),
            confidence=entry.get("confidence", "medium"),
            conflicts=entry.get("conflicts", ""),
        )
        if not source.url.startswith(("http://", "https://")):
            raise RegistryError(f"{where}: URL http(s) bo'lishi kerak: {source.url!r}")
        if source.classification not in CLASSIFICATIONS:
            raise RegistryError(f"{where}: classification {source.classification!r} noto'g'ri")
        if source.confidence not in CONFIDENCE:
            raise RegistryError(f"{where}: confidence {source.confidence!r} noto'g'ri")
        if source.id in seen:
            raise RegistryError(f"{where}: takroriy source id {source.id!r}")
        seen.add(source.id)
        sources.append(source)
    return sources


def load_patterns(path: Path | None = None) -> list[Pattern]:
    payload = jsonio.load_json(path or PATTERNS_FILE, {"patterns": []})
    patterns: list[Pattern] = []
    seen: set[str] = set()
    for index, entry in enumerate(payload.get("patterns", [])):
        where = f"patterns[{index}]"
        pattern = Pattern(
            id=_require(entry, "id", where),
            exam=_require(entry, "exam", where),
            subject=_require(entry, "subject", where),
            classification=_require(entry, "classification", where),
            sources=list(_require(entry, "sources", where)),
            exam_version=entry.get("exam_version", ""),
            family=entry.get("family", "problem"),
            grades=tuple(entry.get("grades", ())),
            competency=entry.get("competency", ""),
            reasoning_strategy=entry.get("reasoning_strategy", ""),
            structure=entry.get("structure", ""),
            distractor_logic=entry.get("distractor_logic", ""),
            validation=entry.get("validation", ""),
            confidence=entry.get("confidence", "medium"),
            levels=tuple(entry.get("levels", ())),
            notes=entry.get("notes", ""),
        )
        if pattern.id in seen:
            raise RegistryError(f"{where}: takroriy pattern id {pattern.id!r}")
        if pattern.classification not in PATTERN_CLASSIFICATIONS:
            raise RegistryError(f"{where}: classification {pattern.classification!r} noto'g'ri")
        if not pattern.structure:
            raise RegistryError(f"{where}: pattern tuzilishi (structure) yozilishi shart")
        seen.add(pattern.id)
        patterns.append(pattern)
    return patterns


def validate(sources: Iterable[Source], patterns: Iterable[Pattern]) -> list[str]:
    """Check cross references; returns the list of gaps (not errors)."""
    by_id = {source.id: source for source in sources}
    failures: list[str] = []
    for pattern in patterns:
        missing = [ref for ref in pattern.sources if ref not in by_id]
        if missing:
            failures.append(f"{pattern.id}: noma'lum manba(lar) {missing}")
            continue
        if pattern.classification == "official_spec" and not any(
                by_id[ref].is_official for ref in pattern.sources):
            failures.append(f"{pattern.id}: official_spec, lekin rasmiy manba yo'q")
    if failures:
        raise RegistryError("; ".join(failures))
    return gaps(sources, patterns)


def gaps(sources: Iterable[Source], patterns: Iterable[Pattern]) -> list[str]:
    """Exams whose evidence is thinner than the protocol requires."""
    by_id = {source.id: source for source in sources}
    exams: dict[str, dict[str, set[str]]] = {}
    for pattern in patterns:
        bucket = exams.setdefault(pattern.exam, {"official": set(), "other": set()})
        for ref in pattern.sources:
            source = by_id.get(ref)
            if source is None:
                continue
            (bucket["official"] if source.is_official else bucket["other"]).add(source.id)
    messages = []
    for exam, bucket in sorted(exams.items()):
        total = len(bucket["official"]) + len(bucket["other"])
        if total < MIN_INDEPENDENT_SOURCES:
            messages.append(f"{exam}: {total} manba (<{MIN_INDEPENDENT_SOURCES}) — cheklov sifatida qayd etiladi")
        if not bucket["official"]:
            messages.append(f"{exam}: rasmiy manba yo'q — pattern'lar faqat 'inferred' bo'lishi kerak")
    return messages


def matrix(sources: Iterable[Source], patterns: Iterable[Pattern]) -> list[dict[str, Any]]:
    """Source-comparison matrix rows: one row per exam profile."""
    sources = list(sources)
    rows: dict[str, dict[str, Any]] = {}
    for pattern in patterns:
        row = rows.setdefault(pattern.exam, {
            "exam": pattern.exam, "exam_version": pattern.exam_version,
            "official": [], "independent": [], "community": [],
            "patterns": 0, "official_patterns": 0, "inferred_patterns": 0,
            "conflicts": set(), "confidence": [],
        })
        row["patterns"] += 1
        row["official_patterns" if pattern.classification == "official_spec" else "inferred_patterns"] += 1
        row["confidence"].append(pattern.confidence)
        for ref in pattern.sources:
            source = next((entry for entry in sources if entry.id == ref), None)
            if source is None:
                continue
            bucket = row[source.classification]
            if source.url not in bucket:
                bucket.append(source.url)
            if source.conflicts:
                row["conflicts"].add(source.conflicts)
    result = []
    for row in rows.values():
        conflicts = sorted(row["conflicts"])
        result.append({**{key: value for key, value in row.items() if key != "conflicts"},
                       "conflicts": "; ".join(conflicts)})
    return sorted(result, key=lambda entry: entry["exam"])


__all__ = [
    "CLASSIFICATIONS", "EXAMS_DIR", "MIN_INDEPENDENT_SOURCES", "PATTERNS_FILE",
    "Pattern", "RegistryError", "SOURCES_FILE", "Source", "gaps", "load_patterns",
    "load_sources", "matrix", "validate",
]
