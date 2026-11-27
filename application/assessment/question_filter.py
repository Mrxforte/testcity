"""Filterable question bank: one item set, many test shapes.

Every generated item already carries subject, grade, algorithm, topic (book), tags
and evidence. This layer turns that into the three test shapes the product needs,
so the same bank is reused everywhere instead of being copied per screen:

* **topic test** — one topic/chapter, N items;
* **book test** — one textbook, balanced per topic;
* **exam test** — an exam blueprint's item counts (DTM: 3 mandatory × 10 at 1.1
  points, main subject 30 at 3.1, second subject 30 at 2.1).

Pure Python (no Django import) so the same filter runs over `items.jsonl`, the
management command and the API layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

DTM_MANDATORY = 10
DTM_MAIN = 30
DTM_SECOND = 30


@dataclass(frozen=True)
class QuestionFilter:
    """Selection criteria shared by every test shape."""

    subjects: tuple[str, ...] = ()
    grades: tuple[int, ...] = ()
    topics: tuple[str, ...] = ()
    books: tuple[str, ...] = ()
    difficulties: tuple[str, ...] = ()
    competencies: tuple[str, ...] = ()
    algorithms: tuple[str, ...] = ()
    objects: tuple[str, ...] = ()
    object_types: tuple[str, ...] = ()
    require_evidence: bool = True

    def matches(self, item: dict[str, Any]) -> bool:
        if self.subjects and str(item.get("subject", "")) not in self.subjects:
            return False
        if self.grades and int(item.get("grade") or 0) not in self.grades:
            return False
        if self.difficulties and str(item.get("difficulty", "")) not in self.difficulties:
            return False
        if self.algorithms and str(item.get("algorithm", "")) not in self.algorithms:
            return False
        if self.competencies and str(item.get("competency", "")) not in self.competencies:
            return False
        topic = str(item.get("topic", ""))
        if self.topics and not any(needle.lower() in topic.lower() for needle in self.topics):
            return False
        book = str((item.get("evidence") or {}).get("book", ""))
        if self.books and book not in self.books:
            return False
        if self.objects or self.object_types:
            present = item.get("objects") or []
            if self.object_types and not any(entry.get("type") in self.object_types
                                             for entry in present):
                return False
            if self.objects:
                wanted = {value.casefold() for value in self.objects}
                if not any(entry.get("normalized") in wanted for entry in present):
                    return False
        if self.require_evidence and not book:
            return False
        return True

    def apply(self, items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        return [item for item in items if self.matches(item)]


@dataclass
class TestSet:
    """A ready-to-serve test: stable title, items and provenance counters."""

    kind: str
    title: str
    items: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "title": self.title,
                "count": len(self.items), "meta": dict(self.meta),
                "items": self.items}


def _spread(buckets: dict[str, list[dict]], per_bucket: int) -> list[dict]:
    """Round-robin across buckets so a test never comes from one algorithm only."""
    picked: list[dict] = []
    queues = {key: list(rows) for key, rows in buckets.items()}
    while len(picked) < per_bucket and any(queues.values()):
        for key in list(queues):
            if not queues[key]:
                continue
            picked.append(queues[key].pop(0))
            if len(picked) >= per_bucket:
                break
    return picked


def topic_test(items: Sequence[dict], topic: str, per_test: int = 10,
               grades: Sequence[int] = ()) -> TestSet:
    """One topic/chapter test, spread over the topic's algorithms."""
    selected = QuestionFilter(topics=(topic,), grades=tuple(grades)).apply(items)
    buckets: dict[str, list[dict]] = {}
    for item in selected:
        buckets.setdefault(str(item.get("algorithm", "")), []).append(item)
    picked = _spread(buckets, per_test)
    return TestSet(kind="topic", title=f"{topic} — {len(picked)} savol",
                   items=picked, meta={"topic": topic, "requested": per_test,
                                       "available": len(selected), "grades": list(grades)})


def book_test(items: Sequence[dict], book: str, per_topic: int = 5,
              max_topics: int = 4) -> TestSet:
    """Textbook test: a few items from each topic of one book."""
    selected = QuestionFilter(books=(book,)).apply(items)
    buckets: dict[str, list[dict]] = {}
    for item in selected:
        buckets.setdefault(str(item.get("topic", "")), []).append(item)
    picked: list[dict] = []
    for topic in list(buckets)[:max_topics]:
        picked.extend(_spread({topic: buckets[topic]}, per_topic))
    return TestSet(kind="book", title=f"{book} — {len(picked)} savol", items=picked,
                   meta={"book": book, "topics": len(buckets), "per_topic": per_topic,
                         "available": len(selected)})


def exam_test(items: Sequence[dict], exam: str = "DTM", *, main_subject: str = "",
              second_subject: str = "", mandatory_subjects: Sequence[str] = (
                  "ona-tili", "matematika", "tarix")) -> TestSet:
    """Exam-shaped test from the verified blueprint (see content/exams).

    DTM 2025/2026: 3 mandatory subjects x 10 items (1.1 each), main subject 30 (3.1),
    second subject 30 (2.1). Missing subjects (e.g. the protected tarix bank) are
    reported in `meta["missing"]` instead of being silently filled with other subjects.
    """
    if exam != "DTM":
        raise ValueError(f"{exam}: blueprint hali tasdiqlanmagan — school blueprint ishlating")
    picked: list[dict] = []
    used: set[tuple[str, str]] = set()
    meta: dict[str, Any] = {"exam": exam, "sections": [], "missing": [], "max_score": 0.0}

    def take(subject: str, count: int) -> list[dict]:
        pool = [row for row in QuestionFilter(subjects=(subject,), grades=(9, 10, 11)).apply(items)
                if (subject, str(row.get("question", ""))) not in used]
        buckets: dict[str, list[dict]] = {}
        for row in pool:
            buckets.setdefault(str(row.get("algorithm", "")), []).append(row)
        section = _spread(buckets, count)
        used.update((subject, str(row.get("question", ""))) for row in section)
        if len(section) < count:
            meta["missing"].append({"subject": subject, "requested": count, "found": len(section)})
        return section

    for subject in mandatory_subjects:
        section = take(subject, DTM_MANDATORY)
        picked.extend(section)
        meta["sections"].append({"name": "majburiy", "subject": subject, "count": len(section),
                                 "weight": 1.1, "score": round(len(section) * 1.1, 1)})
        meta["max_score"] = round(meta["max_score"] + len(section) * 1.1, 1)
    for name, subject, count, weight in (
            ("asosiy", main_subject or "matematika", DTM_MAIN, 3.1),
            ("ikkinchi", second_subject or "fizika", DTM_SECOND, 2.1)):
        section = take(subject, count)
        picked.extend(section)
        meta["sections"].append({"name": name, "subject": subject, "count": len(section),
                                 "weight": weight, "score": round(len(section) * weight, 1)})
        meta["max_score"] = round(meta["max_score"] + len(section) * weight, 1)
    return TestSet(kind="exam", title=f"{exam} — {len(picked)} savol", items=picked, meta=meta)


def exam_profiles_for(subject: str, grade: int) -> list[str]:
    """Which exam shapes a subject/grade can feed (mirrors content/exams/PLAN.md)."""
    if grade >= 9 or grade == 0:
        profiles = ["DTM", "Milliy sertifikat", "Maktab CHSB"]
    else:
        profiles = ["Maktab CHSB"]
    if subject in ("ingliz-tili",) and grade >= 9:
        profiles.extend(["IELTS", "TOEFL iBT", "Cambridge B2 First"])
    if subject == "nemis-tili" and grade >= 9:
        profiles.append("Goethe B1")
    if subject == "fransuz-tili" and grade >= 9:
        profiles.extend(["DELF B2", "DALF C1"])
    return profiles


__all__ = [
    "DTM_MAIN", "DTM_MANDATORY", "DTM_SECOND", "QuestionFilter", "TestSet", "book_test",
    "exam_profiles_for", "exam_test", "topic_test",
]
