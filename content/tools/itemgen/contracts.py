"""The question-item contract: what a generated question must contain."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

MIN_EVIDENCE = 12
OPTION_COUNT = 4


class ItemError(ValueError):
    """Raised when a generated item breaks the contract."""


@dataclass(frozen=True)
class Evidence:
    """Where the item comes from: book, page and the verbatim textbook quote."""

    book: str
    page: int
    quote: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Item:
    """One assessment item (4-option MCQ by default)."""

    subject: str
    algorithm: str
    grade: int
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str
    evidence: Evidence
    difficulty: str = "medium"
    topic: str = ""
    competency: str = ""
    seed: str = ""
    item_format: str = "mcq4"
    tags: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["options"] = list(self.options)
        payload["tags"] = list(self.tags)
        payload["evidence"] = self.evidence.to_dict()
        return payload

    @property
    def answer(self) -> str:
        return self.options[self.answer_index]


def validate_item(item: Item, recompute=None) -> None:
    """Raise `ItemError` unless the item is well-formed and self-consistent.

    `recompute` is an optional callable(item) -> str returning the answer computed
    independently of the item builder; when given, it must match.
    """
    if len(item.options) != OPTION_COUNT:
        raise ItemError(f"{item.algorithm}: {OPTION_COUNT} variant kerak, "
                        f"{len(item.options)} berilgan")
    if not 0 <= item.answer_index < OPTION_COUNT:
        raise ItemError(f"{item.algorithm}: answer_index {item.answer_index} chegaradan tashqarida")
    normalized = [option.strip().lower() for option in item.options]
    if len(set(normalized)) != OPTION_COUNT:
        raise ItemError(f"{item.algorithm}: variantlar takrorlanadi: {item.options}")
    if len(item.question.strip()) < 15:
        raise ItemError(f"{item.algorithm}: savol matni juda qisqa")
    if len(item.explanation.strip()) < 15:
        raise ItemError(f"{item.algorithm}: izoh juda qisqa")
    if len(item.evidence.quote.strip()) < MIN_EVIDENCE:
        raise ItemError(f"{item.algorithm}: dalil iqtibosi juda qisqa")
    if item.evidence.page < 1:
        raise ItemError(f"{item.algorithm}: sahifa raqami noto'g'ri")
    if item.difficulty not in ("easy", "medium", "hard"):
        raise ItemError(f"{item.algorithm}: noma'lum qiyinlik {item.difficulty}")
    if recompute is not None:
        expected = str(recompute(item)).strip()
        actual = item.answer.strip()
        if expected != actual:
            raise ItemError(f"{item.algorithm}: javob mos emas: kutilgan {expected!r}, "
                            f"olingan {actual!r}")
