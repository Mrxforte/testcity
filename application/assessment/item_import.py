"""Map generated assessment items onto question-bank rows.

Pure layer: one item dict (the `itemgen` JSONL contract) becomes a dictionary of
`Question` column values plus a stable dedupe key. No Django or ORM imports, so
the application layer stays framework-free; the management command does the
database work and the idempotent bulk insert.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator

DIFFICULTY_CODES = {"easy": "EASY", "medium": "MEDIUM", "hard": "HARD", "exam": "EXAM"}
LETTERS = "ABCD"
OPTION_MAX = 255
SHORT_EXPLANATION_MAX = 255
GRADE_IN_NAME = re.compile(r"(\d{1,2})\s*-\s*sinf")
FIRST_SENTENCE = re.compile(r"[^.!?]{15,240}[.!?]?")


class ItemImportError(ValueError):
    """Raised when an item cannot be mapped onto a question row."""


def normalize_text(text: str) -> str:
    """Casefold, drop accents and squeeze whitespace so keys ignore formatting."""
    folded = unicodedata.normalize("NFKC", str(text)).casefold()
    return " ".join(folded.split())


def item_key(item: dict[str, Any]) -> str:
    """Stable identity of one item: re-running the importer never duplicates it."""
    options = "|".join(normalize_text(option) for option in item.get("options") or [])
    payload = "|".join((
        normalize_text(item.get("subject", "")),
        str(item.get("algorithm", "")),
        normalize_text(item.get("question", "")),
        options,
        str(item.get("answer_index", "")),
    ))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def grade_for(item: dict[str, Any]) -> int:
    """Grade from the item, else from the source book/topic name (`7-sinf-...`)."""
    grade = item.get("grade")
    if isinstance(grade, int) and 1 <= grade <= 11:
        return grade
    for name in (item.get("topic") or "", (item.get("evidence") or {}).get("book") or ""):
        match = GRADE_IN_NAME.search(str(name))
        if match:
            return int(match.group(1))
    return 0


def short_explanation(explanation: str) -> str:
    match = FIRST_SENTENCE.search(explanation.strip())
    text = (match.group(0) if match else explanation).strip()
    return text[:SHORT_EXPLANATION_MAX]


def row_for(item: dict[str, Any], *, subject_name: str, status: str = "CANDIDATE") -> dict[str, Any]:
    """Build the `Question` column values for one item."""
    options = [str(option).strip() for option in item.get("options") or []]
    if len(options) != len(LETTERS):
        raise ItemImportError(f"{item.get('algorithm')}: 4 variant kerak, {len(options)} berilgan")
    answer_index = item.get("answer_index")
    if not isinstance(answer_index, int) or not 0 <= answer_index < len(LETTERS):
        raise ItemImportError(f"{item.get('algorithm')}: answer_index noto'g'ri: {answer_index!r}")
    question = str(item.get("question") or "").strip()
    if len(question) < 15:
        raise ItemImportError(f"{item.get('algorithm')}: savol matni juda qisqa")
    evidence = item.get("evidence") or {}
    book, page = str(evidence.get("book") or ""), int(evidence.get("page") or 0)
    if not book or page < 1:
        raise ItemImportError(f"{item.get('algorithm')}: manba (kitob/sahifa) yo'q")
    explanation = str(item.get("explanation") or "").strip()
    topic = str(item.get("topic") or "")
    tags = [str(tag) for tag in item.get("tags") or [] if str(tag).strip()]
    if topic:
        tags.append(topic)

    return {
        "subject": subject_name,
        "grade": grade_for(item),
        "question_type": "SINGLE_CHOICE",
        "difficulty": DIFFICULTY_CODES.get(str(item.get("difficulty") or "medium"), "MEDIUM"),
        "text": question,
        "option_a": options[0][:OPTION_MAX],
        "option_b": options[1][:OPTION_MAX],
        "option_c": options[2][:OPTION_MAX],
        "option_d": options[3][:OPTION_MAX],
        "correct_option": LETTERS[answer_index],
        "explanation": explanation,
        "short_explanation": short_explanation(explanation) if explanation else "",
        "distractor_analysis": dict(item.get("distractor_analysis") or {}),
        "source_citation": f"{book} — {page}-bet"[:OPTION_MAX],
        "is_generated_practice": True,
        "generation_model": "itemgen-v1",
        "generation_config": {
            "algorithm": item.get("algorithm", ""),
            "seed": item.get("seed") or "",
            "topic": topic,
            "competency": item.get("competency") or "",
            "item_format": item.get("item_format") or "mcq4",
            "item_difficulty": item.get("difficulty") or "",
            "evidence_quote": str(evidence.get("quote") or "")[:500],
        },
        "verification_status": status,
        "tags": tags,
        "item_key": item_key(item),
    }


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Yield one item dict per non-blank line; bad JSON is reported by the caller.

    `*.xz` archives are streamed through lzma, so a book-level bank
    (`export/banks/<book>.ndjson.xz`) never has to be unpacked to disk first.
    """
    path = Path(path)
    if path.suffix == ".xz":
        with lzma.open(path, "rt", encoding="utf-8") as handle:
            yield from _iter_rows(handle, path)
        return
    with path.open("r", encoding="utf-8") as handle:
        yield from _iter_rows(handle, path)


def _iter_rows(handle: Iterable[str], path: Path) -> Iterator[dict[str, Any]]:
    for number, line in enumerate(handle, 1):
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ItemImportError(f"{path}:{number}: buzuq JSON ({exc.msg})") from exc
        if not isinstance(payload, dict):
            raise ItemImportError(f"{path}:{number}: obyekt kutilgan")
        yield payload


@dataclass
class ImportPlan:
    """Rows ready for insert plus what was dropped and why."""

    rows: list[dict[str, Any]] = field(default_factory=list)
    rejected: int = 0
    duplicates: int = 0
    errors: list[str] = field(default_factory=list)

    def add(self, row: dict[str, Any]) -> None:
        self.rows.append(row)

    def reject(self, message: str) -> None:
        self.rejected += 1
        if len(self.errors) < 50:
            self.errors.append(message)


def plan_rows(items: Iterable[dict[str, Any]], *, subject_name: str,
              status: str = "CANDIDATE", limit: int | None = None) -> ImportPlan:
    """Map items to rows, dropping invalid ones and in-batch duplicates."""
    plan = ImportPlan()
    seen: set[str] = set()
    for item in items:
        if limit is not None and len(plan.rows) >= limit:
            break
        try:
            row = row_for(item, subject_name=subject_name, status=status)
        except ItemImportError as exc:
            plan.reject(str(exc))
            continue
        if row["item_key"] in seen:
            plan.duplicates += 1
            continue
        seen.add(row["item_key"])
        plan.add(row)
    return plan
