"""Strict non-History ticket assembly over already-reviewed question banks.

This is an offline application service: it does not write Question rows or change
the existing Tarix Ustoz 1.1M archive. Candidate items must never be silently
promoted to VERIFIED. Book / grade / topic / direction filters are exact.

The legacy topic_test and exam_test remain untouched; callers can migrate to
this service after importing genuinely verified subject banks.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Iterable

from domain.assessment.subject_ticket_policy import (
    NON_HISTORY_SUBJECTS,
    SubjectTicketCriteria,
    VerifiedSubjectQuestionPolicy,
    normalized_question,
    stable_identity,
)

# Preserve the legacy name for existing callers.
NON_HISTORY = NON_HISTORY_SUBJECTS

@dataclass(frozen=True)
class SubjectTicketRequest:
    subject: str
    kind: str  # topic | direction | book | mixed
    size: int = 20
    grade: int | None = None
    book: str = ""
    chapter: str = ""
    topic: str = ""
    direction: str = ""
    seed: int = 0


@dataclass
class SubjectTicketResult:
    questions: list[dict[str, Any]] = field(default_factory=list)
    requested: int = 0
    available: int = 0
    missing: int = 0
    is_complete: bool = False
    diagnostics: list[str] = field(default_factory=list)


def build_subject_ticket(
    items: Iterable[dict[str, Any]], request: SubjectTicketRequest
) -> SubjectTicketResult:
    if request.subject not in NON_HISTORY:
        raise ValueError("Only the 30 registered non-History content subjects are allowed")
    if request.kind not in {"topic", "direction", "book", "mixed"}:
        raise ValueError("Unsupported ticket kind")
    if not 1 <= request.size <= 100:
        raise ValueError("Ticket size must be between 1 and 100")
    if request.kind == "topic" and not request.topic:
        raise ValueError("Topic ticket requires an exact topic")
    if request.kind == "direction" and not request.direction:
        raise ValueError("Direction ticket requires an exact direction")
    if request.kind == "book" and not request.book:
        raise ValueError("Book ticket requires an exact textbook")

    # Domain rules decide eligibility; the use case deduplicates and samples.
    policy = VerifiedSubjectQuestionPolicy()
    criteria = SubjectTicketCriteria(
        subject=request.subject, grade=request.grade, book=request.book,
        chapter=request.chapter, topic=request.topic, direction=request.direction,
    )
    matching: list[dict[str, Any]] = []
    seen: set[str] = set()
    seen_questions: set[str] = set()
    for row in items:
        if not policy.eligible(row, criteria):
            continue
        key = stable_identity(row)
        question_key = normalized_question(row)
        if key in seen or question_key in seen_questions:
            continue
        seen.add(key)
        seen_questions.add(question_key)
        matching.append(row)

    # Seeded deterministic sampling across algorithm/grade/difficulty, without
    # modulo wrap-around or duplication when fewer items exist than requested.
    rng = random.Random(request.seed)
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in matching:
        key = f"{row['algorithm']}|{row.get('difficulty', '')}|{row.get('topic', '')}"
        groups.setdefault(key, []).append(row)
    keys = sorted(groups)
    rng.shuffle(keys)
    for key in keys:
        groups[key].sort(key=stable_identity)
        rng.shuffle(groups[key])

    selected: list[dict[str, Any]] = []
    while keys and len(selected) < request.size:
        still: list[str] = []
        for key in keys:
            if groups[key]:
                selected.append(groups[key].pop())
            if groups[key]:
                still.append(key)
            if len(selected) == request.size:
                break
        keys = still
    missing = request.size - len(selected)
    return SubjectTicketResult(
        questions=selected, requested=request.size,
        available=len(matching), missing=missing, is_complete=missing == 0,
        diagnostics=([f"{request.subject}: {missing} VERIFIED questions missing for "
                      f"{request.kind} ticket; no unrelated subject/topic substituted"]
                     if missing else []),
    )
