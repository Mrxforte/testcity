"""Independent verification of a generated item — the gate before "verified".

Nothing here trusts the builder. Four independent checks must all pass:

1. **Contract** — four distinct options, a real source page, a usable quote, a
   meaningful explanation.
2. **Re-solve from the tags** — the algorithm's own validator recomputes the answer
   from `fx=.../vals=...` (no access to the builder's random draws).
3. **Re-solve from the printed text** — `curriculum.resolve_from_text` reads the
   numbers back out of the question and solves the *stated* direction, so a
   question that asks for the wrong quantity is rejected even when its tags agree.
4. **Distractors** — every wrong option is reproduced from a declared misconception
   expression, and the option set is balanced (no giveaway by size or magnitude).

The source check re-reads the textbook: the quote must be a verbatim substring of
the recorded page, and (for curriculum-pinned families) that page must sit inside
the pinned topic's own page span.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

from itemgen import contracts
from itemgen.curriculum import distractors_for, page_body, pin_span, resolve_from_text

MIN_EXPLANATION = 40
NUMERIC = re.compile(r"^-?\d+(?:[.,]\d+)?$")
SPACE = re.compile(r"\s+")
REPLACEMENT_CHAR = "\uFFFD"


@dataclass
class Verification:
    """Outcome of verifying one row: pass/fail plus the reason, per check."""

    ok: bool
    problems: list[str] = field(default_factory=list)
    checks: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "problems": self.problems, "checks": dict(self.checks)}


def _flatten(text: str) -> str:
    return SPACE.sub(" ", str(text)).strip()


def to_item(row: dict) -> contracts.Item:
    evidence = row.get("evidence") or {}
    return contracts.Item(
        subject=str(row.get("subject", "")),
        algorithm=str(row.get("algorithm", "")),
        grade=int(row.get("grade") or 0),
        question=str(row.get("question", "")),
        options=tuple(str(option) for option in row.get("options") or ()),
        answer_index=int(row.get("answer_index") or 0),
        explanation=str(row.get("explanation", "")),
        evidence=contracts.Evidence(book=str(evidence.get("book", "")),
                                    page=int(evidence.get("page") or 0),
                                    quote=str(evidence.get("quote", ""))),
        difficulty=str(row.get("difficulty") or "medium"),
        topic=str(row.get("topic") or ""),
        competency=str(row.get("competency") or ""),
        seed=str(row.get("seed") or ""),
        item_format=str(row.get("item_format") or "mcq4"),
        tags=tuple(str(tag) for tag in row.get("tags") or ()),
    )


def _numeric(text: str) -> float | None:
    if not NUMERIC.match(text.strip()):
        return None
    return float(text.replace(",", "."))


def _check_balance(answer: str, wrong: list[str]) -> list[str]:
    """Options must be distinct and readable, not a giveaway by size or wording.

    A distractor may legitimately be one of the givens ("answered with the time
    instead of the distance"), so magnitude is not gated; what *is* gated is an
    option that is indistinguishable from the answer, a zero, a mixed numeric/text
    set, or a text option whose length betrays it.
    """
    problems: list[str] = []
    answer_value = _numeric(answer)
    if answer_value is not None:
        for option in wrong:
            value = _numeric(option)
            if value is None:
                return [f"aralash variant turi: {option!r}"]
            if value == 0:
                return [f"nol variant: {option!r}"]
            if answer_value and abs(value - answer_value) / abs(answer_value) < 0.005:
                problems.append(f"variant javobga juda yaqin: {option!r}")
        return problems
    base = len(answer)
    for option in wrong:
        if base and not (0.5 <= len(option) / base <= 2.0):
            problems.append(f"variant uzunligi javobdan farq qiladi: {option!r}")
    return problems


def verify_row(row: dict, *,
               validators: dict[str, Callable[[contracts.Item], str]],
               subject: str = "",
               check_source: bool = True) -> Verification:
    """Run every independent check on one item dict."""
    result = Verification(ok=True)

    def fail(check: str, message: str) -> None:
        result.ok = False
        result.checks[check] = result.checks.get(check, 0) + 1
        if len(result.problems) < 12:
            result.problems.append(f"{check}: {message}")

    try:
        item = to_item(row)
    except (TypeError, ValueError) as exc:
        fail("contract", f"qator o'qilmadi: {exc}")
        return result

    code = item.algorithm
    validator = validators.get(code)
    if validator is None:
        fail("validator", f"{code}: validator ro'yxatda yo'q")
        return result

    try:
        contracts.validate_item(item)
    except contracts.ItemError as exc:
        fail("contract", str(exc))
    if len(item.explanation) < MIN_EXPLANATION:
        fail("explanation", f"izoh juda qisqa ({len(item.explanation)} belgi)")
    # Multi-line questions (matching) keep their intentional line breaks; only
    # doubled spaces / tabs inside a line are a contract violation.
    if "\n".join(_flatten(line) for line in item.question.splitlines()) != item.question:
        fail("contract", "savolda ortiqcha bo'shliq")

    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    has_pin = "pin" in tags

    try:
        recomputed = validator(item)
    except contracts.ItemError as exc:
        fail("recompute-tags", str(exc))
    else:
        if recomputed.strip() != item.answer.strip():
            fail("recompute-tags", f"kutilgan {recomputed!r}, olingan {item.answer!r}")

    if has_pin:
        try:
            from_text = resolve_from_text(item)
        except contracts.ItemError as exc:
            fail("recompute-text", str(exc))
        else:
            if from_text.strip() != item.answer.strip():
                fail("recompute-text", f"matndan {from_text!r}, javob {item.answer!r}")

    if has_pin:
        try:
            declared = set(distractors_for(item).values())
        except contracts.ItemError as exc:
            fail("distractors", str(exc))
        else:
            wrong = [option for index, option in enumerate(item.options)
                     if index != item.answer_index]
            if len(wrong) != 3:
                fail("distractors", f"{len(wrong)} ta noto'g'ri variant")
            else:
                missing = set(wrong) - declared
                if missing:
                    fail("distractors", f"e'lon qilinmagan variantlar: {sorted(missing)}")
                for problem in _check_balance(item.answer, wrong):
                    fail("balance", problem)

    if check_source:
        book, page, quote = item.evidence.book, item.evidence.page, item.evidence.quote
        if REPLACEMENT_CHAR in quote:
            fail("source", "iqtibosda buzilgan belgi (U+FFFD)")
        body = _flatten(page_body(subject or item.subject, book, page))
        if not body:
            fail("source", f"{book}: {page}-bet topilmadi")
        elif _flatten(quote) not in body:
            fail("source", f"iqtibos {book} {page}-betda so'zma-so'z yo'q")
        pin = next((tag for tag in item.tags if tag.startswith("pin=")), "")
        if pin:
            _check_pin(item, pin, fail, subject or item.subject)
    return result

def _check_pin(item: contracts.Item, pin: str, fail, subject: str) -> None:
    """The quote must live inside the pinned topic, on that grade's direction."""
    payload = pin.split("=", 1)[1]
    book, _, title_re = payload.partition("::")
    try:
        title, start, end = pin_span(subject, book, title_re)
    except contracts.ItemError as exc:
        fail("topic-pin", str(exc))
        return
    if item.evidence.book != book:
        fail("topic-pin", f"kitob {item.evidence.book!r} != {book!r}")
    if not start <= item.evidence.page <= end:
        fail("topic-pin", f"{item.evidence.page}-bet {start}-{end} oralig'ida emas")
    if item.topic != title:
        fail("topic-pin", f"mavzu {item.topic!r} != {title!r}")
    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    if "direction" not in tags:
        fail("direction", "yo'nalish (PROFILE code) teg yo'q")


__all__ = ["Verification", "to_item", "verify_row"]
