"""Generic fact-based items: coverage for subjects without formula families.

Most subjects (huquq, informatika, musiqa, tillar, tarixiy fanlar ...) have a rich
**facts** layer but no numeric rules. This module turns those facts into cloze
multiple-choice items:

* question = the real textbook sentence with the term blanked (`«______»`);
* correct answer = the fact's own `name`, distractors = other terms of the same
  subject and fact kind (never random words);
* evidence = the verbatim sentence, its book and page;
* validator = independent check that the answer really occurs in the source
  sentence (the blank can be filled back).

No fact is rewritten and no sentence is invented: an item that cannot be rebuilt
from its fact is rejected.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contentlib import jsonio, paths  # noqa: E402
from itemgen.contracts import Item, ItemError
from itemgen.evidence import page_of_quote  # noqa: E402
from itemgen.registry import algorithm, algorithms_for, attach_validator  # noqa: E402

BATCH = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})
MIN_STATEMENT = 60
MAX_STATEMENT = 260
MAX_NAME = 40
CYRILLIC = __import__("re").compile(r"[\u0400-\u04ff]")


@dataclass(frozen=True)
class Fact:
    """One usable textbook fact: a term and the sentence it came from."""

    subject: str
    kind: str
    name: str
    statement: str
    book: str
    page: int
    grade: int


def _facts_from(path: Path, subject: str) -> list[Fact]:
    payload = jsonio.load_json(path, [])
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("items") or payload.get("facts") or []
    else:
        rows = []
    result: list[Fact] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        statement = str(row.get("statement") or row.get("evidence") or "").strip()
        book = str(row.get("book") or "")
        page = int(row.get("page") or 0)
        if not name or not 3 <= len(name) <= MAX_NAME:
            continue
        if not MIN_STATEMENT <= len(statement) <= MAX_STATEMENT:
            continue
        if len(statement.split()) < 8 or "  " in statement:
            continue
        if CYRILLIC.search(statement) or CYRILLIC.search(name):
            continue
        if any(marker in statement for marker in ("/", "?", "?", "___")):
            continue
        if name.lower() not in statement.lower() or not book or page < 1:
            continue
        result.append(Fact(subject=subject, kind=str(row.get("kind") or "fact"), name=name,
                           statement=statement, book=book, page=page,
                           grade=int(row.get("grade") or 0)))
    return result


def facts_for(subject: str) -> tuple[Fact, ...]:
    """All usable facts of a subject, stable order (cached per process).

    The page recorded by the extractor is the page the *topic* starts on, so a
    fact whose sentence sits further inside the topic would fail the verbatim
    source check. The real page is looked up in the book text; a fact whose
    sentence cannot be found anywhere is dropped instead of shipping a wrong page.
    """
    cached = _CACHE.get(subject)
    if cached is not None:
        return cached
    result: list[Fact] = []
    for book_dir in paths.book_dirs(paths.CONTENT / subject):
        fact_dir = book_dir / "facts"
        if not fact_dir.exists():
            continue
        found: list[Fact] = []
        for path in sorted(fact_dir.glob("*.json")):
            found.extend(_facts_from(path, subject))
        for fact in found:
            page = page_of_quote(subject, fact.book, fact.statement)
            if page is None:
                continue
            result.append(fact if page == fact.page else replace(fact, page=page))
    _CACHE[subject] = tuple(result)
    return _CACHE[subject]


_CACHE: dict[str, tuple[Fact, ...]] = {}


def cloze_statement(fact: Fact) -> str:
    """The sentence with the term replaced by a blank (first occurrence only)."""
    position = fact.statement.lower().find(fact.name.lower())
    if position < 0:
        raise ItemError(f"{fact.name}: gap topilmadi")
    return (fact.statement[:position] + "______" + fact.statement[position + len(fact.name):])


def build_item(fact: Fact, distractors: list[str], rng) -> Item:
    blanked = cloze_statement(fact)
    # Option uniqueness is case-insensitive: «Natija» and «natija» are one option.
    options = [fact.name]
    seen = {fact.name.lower()}
    for candidate in distractors:
        lowered = candidate.strip().lower()
        if lowered and lowered not in seen:
            options.append(candidate)
            seen.add(lowered)
    if len(options) < 4:
        raise ItemError(f"{fact.name}: 4 variant uchun yetarli tushuncha yo'q")
    rng.shuffle(options)
    return Item(subject=fact.subject, algorithm=f"{fact.subject}-facts", grade=fact.grade,
                question=f"Bo'sh joyga mos tushunchani tanlang: «{blanked}»",
                options=tuple(options), answer_index=options.index(fact.name),
                explanation=f"Manba gap: «{fact.statement}» — shu yerda «{fact.name}» ishlatilgan.",
                evidence=_evidence(fact), difficulty="medium", topic=fact.kind,
                competency=f"{fact.subject}.{fact.kind}", seed="",
                tags=(f"fact_name={fact.name}", f"fact_kind={fact.kind}"))


def _evidence(fact: Fact):
    from itemgen.contracts import Evidence

    return Evidence(book=fact.book, page=fact.page, quote=fact.statement[:240])


def register_subject(subject: str) -> int:
    """Register one `-facts` algorithm for a subject; returns usable fact count."""
    usable = facts_for(subject)
    if not usable:
        return 0
    if any(entry.code == f"{subject}-facts" for entry in algorithms_for(subject)):
        return len(usable)
    by_kind: dict[str, list[str]] = {}
    for fact in usable:
        bucket = by_kind.setdefault(fact.kind, [])
        if fact.name.lower() not in {name.lower() for name in bucket}:
            bucket.append(fact.name)

    @algorithm(f"{subject}-facts", subject, "Darslik faktlari (cloze)", "medium", BATCH,
               competence=f"{subject}.faktlar")
    def builder(rng, level="medium"):
        fact = rng.choice(list(usable))
        pool = [name for name in by_kind.get(fact.kind, [])
                if name.lower() != fact.name.lower()]
        rng.shuffle(pool)
        if len(pool) < 3:
            others = [name for name in by_kind_output(by_kind)
                      if name.lower() != fact.name.lower()]
            rng.shuffle(others)
            pool = pool + others
        return build_item(fact, pool[:3], rng)

    @attach_validator(f"{subject}-facts")
    def validator(item: Item) -> str:
        tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
        name = tags.get("fact_name", "")
        quote = item.evidence.quote
        if not name or name.lower() not in quote.lower():
            raise ItemError(f"{item.algorithm}: javob manba gapda yo'q")
        return name

    return len(usable)


def by_kind_output(by_kind: dict[str, list[str]]) -> list[str]:
    return [name for names in by_kind.values() for name in names]


__all__ = ["Fact", "build_item", "cloze_statement", "facts_for", "register_subject"]
