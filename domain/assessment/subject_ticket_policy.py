"""Pure eligibility and identity rules for reviewed subject-question tickets.

The application layer owns ticket orchestration and sampling. This domain module
owns the invariants that prevent unreviewed, malformed, or unrelated questions
from being served. It depends only on Python's standard library (DIP/SRP).

Do not add ORM, HTTP, content generation, or filesystem access here.
History is intentionally excluded: its legacy ticket service is independent.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Mapping

NON_HISTORY_SUBJECTS = frozenset({
    "informatika", "matematika", "fransuz-tili", "ingliz-tili",
    "nemis-tili", "ona-tili", "ozbek-tili", "rus-tili",
    "astronomiya", "biologiya", "fizika", "geografiya",
    "kimyo", "tabiatshunoslik", "tabiiy-fanlar", "adabiyot",
    "dunyo-dinlari-tarixi", "huquq", "manaviyat-asoslari",
    "milliy-istiqlol-goyasi", "odobnoma", "tarbiya",
    "vatan-tuygusi", "chaqiruv-tayyorgarligi", "chizmachilik",
    "jismoniy-tarbiya", "musiqa", "tasviriy-sanat",
    "texnologiya", "iqtisod",
})


@dataclass(frozen=True, slots=True)
class SubjectTicketCriteria:
    """Exact-match dimensions. An omitted dimension is not constrained."""

    subject: str
    grade: int | None = None
    book: str = ""
    chapter: str = ""
    topic: str = ""
    direction: str = ""


def normalized_question(item: Mapping[str, Any]) -> str:
    """Canonical text used for cross-import question deduplication."""
    return " ".join(str(item.get("question") or "").casefold().split())


def stable_identity(item: Mapping[str, Any]) -> str:
    """Prefer a persisted identity; otherwise hash the subject and question."""
    explicit = item.get("item_key") or item.get("id")
    if explicit is not None and str(explicit):
        return str(explicit)
    data = f"{item.get('subject', '')}|{normalized_question(item)}".encode("utf-8")
    return hashlib.sha256(data).hexdigest()


class VerifiedSubjectQuestionPolicy:
    """Validate review state, source provenance, response shape and exact filters.

    Any conflicting review/verification status fails closed. This policy checks
    structural eligibility, NOT correctness of the scientific content; an
    independent answer validator and editorial review are separate requirements.
    """

    @staticmethod
    def _approved(item: Mapping[str, Any]) -> bool:
        statuses = [
            str(item[field]).strip().upper()
            for field in ("review_status", "verification_status")
            if item.get(field) is not None and str(item[field]).strip()
        ]
        return bool(statuses) and all(status == "VERIFIED" for status in statuses)

    def eligible(
        self, item: Mapping[str, Any], criteria: SubjectTicketCriteria
    ) -> bool:
        if criteria.subject not in NON_HISTORY_SUBJECTS:
            return False
        if item.get("subject") != criteria.subject or not self._approved(item):
            return False
        if criteria.grade is not None and item.get("grade") != criteria.grade:
            return False

        evidence = item.get("evidence")
        if not isinstance(evidence, Mapping):
            return False
        book = evidence.get("book")
        page = evidence.get("page")
        if not isinstance(book, str) or not book.strip():
            return False
        if type(page) is not int or page < 1:
            return False
        if criteria.book and book != criteria.book:
            return False
        if criteria.chapter and item.get("chapter") != criteria.chapter:
            return False
        if criteria.topic and item.get("topic") != criteria.topic:
            return False
        if criteria.direction and item.get("direction_code") != criteria.direction:
            return False

        if not item.get("algorithm") or not str(item.get("topic") or "").strip():
            return False
        if not normalized_question(item):
            return False
        options = item.get("options")
        if not isinstance(options, (list, tuple)) or len(options) != 4:
            return False
        normalized = [
            " ".join(str(option or "").casefold().split()) for option in options
        ]
        if any(not value for value in normalized) or len(set(normalized)) != 4:
            return False
        index = item.get("answer_index")
        if type(index) is not int or index not in range(4):
            return False
        return True
