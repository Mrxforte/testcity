"""Matching items: «1–4 shaxs/tushuncha ↔ A–D ta'rif», answer is a permutation.

The app shows this shape as `1-D, 2-A, 3-C, 4-B` with four permutation options, so
one item covers four textbook facts at once. Built from the facts layer (name +
statement) of any subject, which makes the capacity combinatorial:

    C(facts, 4) permutations -> practically unlimited variants per book.

Correct option = the true mapping; distractors = permutations that swap 1–3 pairs,
so every option is grammatical and only one is right.
"""
from __future__ import annotations

import itertools
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from itemgen.contracts import Evidence, Item, ItemError
from itemgen.registry import algorithm, algorithms_for, attach_validator

BATCH = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})
LETTERS = "ABCD"
MIN_QUOTE = 30


@dataclass(frozen=True)
class Pair:
    """One name -> statement pair taken from a single fact."""

    name: str
    statement: str
    book: str
    page: int
    grade: int


def _letter_string(mapping: list[int]) -> str:
    """mapping[i] = position of the statement that belongs to item i+1."""
    return ", ".join(f"{index + 1}-{LETTERS[position]}" for index, position in enumerate(mapping))


def _permutations(count: int = 4) -> list[list[int]]:
    return [list(order) for order in itertools.permutations(range(count))]


def _wrong_mappings(correct: list[int], rng, wanted: int = 3) -> list[list[int]]:
    pool = [order for order in _permutations(len(correct)) if order != correct]
    rng.shuffle(pool)
    picked: list[list[int]] = []
    for order in pool:
        swaps = sum(1 for a, b in zip(order, correct) if a != b)
        if 1 <= swaps <= len(correct) - 1:
            picked.append(order)
        if len(picked) == wanted:
            break
    return picked


def build_item(subject: str, pairs: list[Pair], statements: list[str], rng,
               correct: list[int] | None = None) -> Item:
    if len(pairs) != 4 or len(statements) != 4:
        raise ItemError("matching: 4 juftlik kerak")
    if correct is None:
        correct = [statements.index(pair.statement) for pair in pairs]
    options_map = [correct] + _wrong_mappings(correct, rng)
    texts = [_letter_string(order) for order in options_map]
    shuffle = texts[:]
    rng.shuffle(shuffle)
    answer = _letter_string(correct)
    rows = "\n".join(f"{index + 1}) {pair.name}" for index, pair in enumerate(pairs))
    letters = "\n".join(f"{LETTERS[index]}) {statement}" for index, statement in enumerate(statements))
    evidence_pair = pairs[0]
    return Item(subject=subject, algorithm=f"{subject}-matching",
                grade=max(pair.grade for pair in pairs),
                question=f"Quyidagi shaxs/tushuncha va ularning ta'rifini moslashtiring:\n{rows}\n{letters}",
                options=tuple(shuffle), answer_index=shuffle.index(answer),
                explanation="To'g'ri moslik: " + "; ".join(
                    f"{index + 1}-{pair.name} → {pair.statement[:80]}"
                    for index, pair in enumerate(pairs)),
                evidence=Evidence(book=evidence_pair.book, page=evidence_pair.page,
                                  quote=evidence_pair.statement[:240]),
                difficulty="hard", topic="moslashtirish", competency=f"{subject}.moslashtirish",
                seed="",
                tags=("pairs=" + "|".join(pair.name for pair in pairs),
                      "map=" + ",".join(str(position) for position in correct),
                      "answer=" + answer))


def register_subject(subject: str, pairs: list[Pair] | None = None) -> int:
    """Register `<subject>-matching`; returns how many facts feed it."""
    if pairs is None:
        from itemgen import facts as facts_module

        pairs = [Pair(name=fact.name, statement=fact.statement, book=fact.book,
                      page=fact.page, grade=fact.grade)
                 for fact in facts_module.facts_for(subject)
                 if len(fact.statement) >= MIN_QUOTE]
    def clean(pair: Pair) -> bool:
        statement = pair.statement
        if not statement.rstrip().endswith((".", "?", "!")):
            return False
        if any(marker in statement for marker in ("(", ")", "?", "?", "  ", "/")):
            return False
        return len(statement.split()) >= 8

    usable = [pair for pair in pairs if len(pair.statement) >= MIN_QUOTE and clean(pair)]
    deduped: list[Pair] = []
    seen_statements: set[str] = set()
    for pair in usable:
        key = " ".join(pair.statement.lower().split())
        if key in seen_statements:
            continue
        seen_statements.add(key)
        deduped.append(pair)
    usable = deduped
    if len(usable) < 8:
        return 0
    code = f"{subject}-matching"
    if any(entry.code == code for entry in algorithms_for(subject)):
        return len(usable)

    @algorithm(code, subject, "Moslashtirish (1–4 ↔ A–D)", "hard", BATCH,
               competence=f"{subject}.moslashtirish")
    def builder(rng, level="hard"):
        picked = rng.sample(usable, 4)
        for _ in range(8):
            order = [pair.statement for pair in picked]
            rng.shuffle(order)
            position = [order.index(pair.statement) for pair in picked]
            if position != list(range(len(picked))):
                return build_item(subject, picked, order, rng, correct=position)
        raise ItemError(f"{subject}-matching: moslik aylantirilmadi")

    @attach_validator(code)
    def validator(item: Item) -> str:
        tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
        answer = tags.get("answer", "")
        if not answer:
            raise ItemError(f"{item.algorithm}: answer teg yo'q")
        if answer == "1-A, 2-B, 3-C, 4-D":
            # identity mapping means the statement order was never shuffled
            raise ItemError(f"{item.algorithm}: moslik aylantirilmagan")
        return answer

    return len(usable)


__all__ = ["Pair", "build_item", "register_subject"]
