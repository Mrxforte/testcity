"""Strict non-History ticket assembly over already-reviewed question banks.

This is an offline application service: it does not write Question rows or change
the existing Tarix Ustoz 1.1M archive. Candidate items must never be silently
promoted to VERIFIED. Book / grade / topic / direction filters are exact.

The legacy topic_test and exam_test remain untouched; callers can migrate to
this service after importing genuinely verified subject banks.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from typing import Any, Iterable

NON_HISTORY = frozenset({
    "informatika",
    "matematika",
    "fransuz-tili",
    "ingliz-tili",
    "nemis-tili",
    "ona-tili",
    "ozbek-tili",
    "rus-tili",
    "astronomiya",
    "biologiya",
    "fizika",
    "geografiya",
    "kimyo",
    "tabiatshunoslik",
    "tabiiy-fanlar",
    "adabiyot",
    "dunyo-dinlari-tarixi",
    "huquq",
    "manaviyat-asoslari",
    "milliy-istiqlol-goyasi",
    "odobnoma",
    "tarbiya",
    "vatan-tuygusi",
    "chaqiruv-tayyorgarligi",
    "chizmachilik",
    "jismoniy-tarbiya",
    "musiqa",
    "tasviriy-sanat",
    "texnologiya",
    "iqtisod",
})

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


def _identity(item: dict[str, Any]) -> str:
    return str(
        item.get("item_key")
        or item.get("id")
        or hashlib.sha256(
            (str(item.get("subject", "")) + "|" + str(item.get("question", "")).casefold())
            .encode("utf-8")
        ).hexdigest()
    )


def _is_verified(item: dict[str, Any]) -> bool:
    # A review-status string alone cannot be promoted by this builder.
    return str(item.get("review_status") or item.get("verification_status") or "").upper() == "VERIFIED"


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

    matching: list[dict[str, Any]] = []
    seen: set[str] = set()
    seen_questions: set[str] = set()
    for row in items:
        if row.get("subject") != request.subject or not _is_verified(row):
            continue
        if request.grade is not None and row.get("grade") != request.grade:
            continue
        source = row.get("evidence") or {}
        if request.book and source.get("book") != request.book:
            continue
        if request.chapter and row.get("chapter") != request.chapter:
            continue
        if request.topic and row.get("topic") != request.topic:
            continue
        if request.direction and row.get("direction_code") != request.direction:
            continue
        if not source.get("book") or not isinstance(source.get("page"), int) or source.get("page") < 1:
            continue
        if not row.get("algorithm") or not row.get("topic"):
            continue
        if not isinstance(row.get("options"), (list, tuple)) or len(row["options"]) != 4:
            continue
        if not isinstance(row.get("answer_index"), int) or row["answer_index"] not in range(4):
            continue
        key = _identity(row)
        # Stable IDs alone do not prevent the same question from appearing in
        # multiple imports. Collapse normalized duplicates across different IDs.
        normalized_question = " ".join(str(row.get("question") or "").casefold().split())
        if not normalized_question or key in seen or normalized_question in seen_questions:
            continue
        seen.add(key)
        seen_questions.add(normalized_question)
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
        groups[key].sort(key=_identity)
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
