"""Curriculum-pinned problem families: one item = one direction of one real topic.

`formula.py` turns a rule into a parametric problem but lets the *evidence* be any
topic that happens to contain the keyword — an algebra item can end up quoting a
5th-grade chapter about saving money. This module removes that degree of freedom:

* a `TopicPin` names the exact book and the exact topic title (regex) the item must
  belong to; the quote is picked from that topic's own page span only, so the
  question, the page and the topic are one contract;
* a `Case` is one *direction* of the rule (`forward`, `reverse`, ...): which symbol
  is asked for, which symbols are given, the phrasing and the asked-for unit.
  Direction is therefore part of the answer contract, not a random phrasing;
* the answer is computed three ways — builder, tag recompute (`validate_pinned`)
  and a text recompute (`resolve_from_text`, reads the numbers back out of the
  printed question) — so a wrong answer or a mislabelled direction is rejected;
* every distractor is a declared misconception expression (`Case.wrong`), stored in
  the item tags and recomputed by the verifier: no random noise options.

Capacity: (topic) × (directions) × (symbol combinations) — thousands of items per
topic, all still anchored to one real page.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contentlib import jsonio, pages, paths  # noqa: E402
from itemgen.contracts import Evidence, Item, ItemError  # noqa: E402
from itemgen.evidence import grade_from_book  # noqa: E402
from itemgen.registry import algorithm, attach_validator  # noqa: E402

LEVELS = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})
MIN_QUOTE = 25
MAX_QUOTE = 240
MAX_WORDS = 45
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
SENTENCE = re.compile(r"[^.!?]{15,240}[.!?]")

# Families are also read by `content/tools/verify_items.py`, so keep the table here.
_FAMILIES: dict[str, "CurriculumFamily"] = {}


@dataclass(frozen=True)
class TopicPin:
    """The one topic an item of this family is allowed to come from."""

    book: str
    title_re: str
    grade: int
    directions: tuple[str, ...]
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class Symbol:
    """One input quantity: the values to draw and the scale they are written in.

    `scale` lets a decimal family draw integers ("45") that are really tenths
    ("4,5"), so the arithmetic stays exact while the text stays school-like.
    """

    name: str
    label: str
    unit: str
    values: tuple[int, ...]
    scale: int = 1
    factors: tuple[int, ...] = (1, 1, 2, 3)

    def text(self, value) -> str:
        text = format_value(value, "decimal" if self.scale != 1 else "int")
        return f"{text} {self.unit}".strip()


@dataclass(frozen=True)
class Case:
    """One direction of the rule: what is asked, from what, and how it is checked.

    `inputs` are exactly the quantities the question prints, in print order — the
    text resolver maps the printed numbers onto them. `derived` computes a printed
    quantity from the others (so "given the distance and the time" is arithmetically
    consistent), and `order` keeps school-sane ordering (minuend before subtrahend).
    """

    code: str
    marker: str
    target: str
    formula: str
    inputs: tuple[str, ...]
    question: str
    label: str
    unit: str
    wrong: tuple[str, ...]
    style: str = "int"
    derived: tuple[tuple[str, str], ...] = ()
    order: tuple[tuple[str, str], ...] = ()
    distinct: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class CurriculumFamily:
    """A rule taught on one textbook page, asked in several directions."""

    code: str
    title: str
    pin: TopicPin
    symbols: tuple[Symbol, ...]
    cases: tuple[Case, ...]
    difficulty: str = "medium"
    competence: str = ""

    @property
    def direction(self) -> str:
        return self.pin.directions[0]

    def symbol(self, name: str) -> Symbol:
        for spec in self.symbols:
            if spec.name == name:
                return spec
        raise ItemError(f"{self.code}: noma'lum belgi {name}")


def format_value(value: Any, style: str = "int") -> str:
    """Canonical answer text — the builder, the tag validator and the verifier agree."""
    rational = sp.Rational(value)
    if style == "int":
        if rational.q != 1:
            raise ItemError(f"butun javob kutilgan, olingan {rational}")
        return str(rational.p)
    if style.startswith("decimal"):
        places = int(style.split(":", 1)[1]) if ":" in style else 1
        scaled = rational * (10 ** places)
        if scaled.q != 1:
            raise ItemError(f"{places} xonali o'nli javob kutilgan, olingan {rational}")
        digits = str(abs(scaled.p)).rjust(places + 1, "0")
        sign = "-" if scaled.p < 0 else ""
        return f"{sign}{digits[:-places]},{digits[-places:]}"
    if style == "fraction":
        if rational.q == 1:
            raise ItemError(f"kasr javob kutilgan, olingan {rational}")
        return f"{rational.p}/{rational.q}"
    raise ItemError(f"noma'lum javob uslubi: {style}")


def tag_value(value: Any) -> str:
    """Exact rational text for tags: `9/2`, never `4,5` (the comma is the tag separator)."""
    return str(sp.Rational(value))


def parse_value(text: str) -> sp.Rational:
    """Read a number the way the question prints it ("4,5" -> 9/2)."""
    return sp.Rational(str(text).replace(",", "."))


def _evaluate(formula: str, values: dict[str, Any]):
    names = {name: sp.Symbol(name) for name in values}
    expression = sp.sympify(formula, locals=names)
    missing = expression.free_symbols - set(names.values())
    if missing:
        raise ItemError(f"formula uchun qiymat yetishmaydi: {sorted(map(str, missing))}")
    substituted = expression.subs({sp.Symbol(name): value for name, value in values.items()})
    return sp.nsimplify(sp.simplify(substituted))


@lru_cache(maxsize=None)
def _topics(subject: str, book: str) -> tuple[tuple[str, int], ...]:
    """(title, start page) of one book, in book order."""
    payload = jsonio.load_json(paths.CONTENT / subject / "books" / book / "source" / "topics.json", [])
    if not isinstance(payload, list):
        return ()
    return tuple((str(entry.get("title") or ""), int(entry.get("book_page") or 0))
                 for entry in payload)


@lru_cache(maxsize=None)
def pin_span(subject: str, book: str, title_re: str) -> tuple[str, int, int]:
    """The pinned topic title and its page span; exactly one topic must match."""
    topics = _topics(subject, book)
    if not topics:
        raise ItemError(f"{subject}/{book}: topics.json yo'q — mavzu bog'lanmaydi")
    matches = [entry for entry in topics if re.search(title_re, entry[0])]
    if len(matches) != 1:
        raise ItemError(f"{subject}/{book}: '{title_re}' {len(matches)} ta mavzuga mos keldi")
    title, start = matches[0]
    later = sorted({page for _name, page in topics if page > start})
    end = (later[0] - 1) if later else 10 ** 6
    return title, start, max(start, end)


@lru_cache(maxsize=None)
def _page_bodies(subject: str, book: str) -> tuple[tuple[int, str], ...]:
    book_dir = paths.CONTENT / subject / "books" / book
    source = paths.preferred_source(book_dir)
    if source is None:
        return ()
    bodies = pages.page_bodies(source.read_text(encoding="utf-8", errors="replace"))
    return tuple((number, pages.page_text(body)) for number, body in sorted(bodies.items()))


def page_body(subject: str, book: str, page: int) -> str:
    """Real text of one page of a book (verification uses this, not the topic layer)."""
    for number, body in _page_bodies(subject, book):
        if number == page:
            return body
    return ""


def _usable(sentence: str, keywords: Iterable[str]) -> bool:
    lowered = sentence.lower()
    if not any(keyword.lower() in lowered for keyword in keywords):
        return False
    words = sentence.split()
    if not 6 <= len(words) <= MAX_WORDS:
        return False
    if sentence.isupper() or sentence.rstrip().endswith(("-", "\u2026", ",")):
        return False
    if sum(1 for word in words if word[:1].islower()) < 3:
        return False
    stripped = [word.strip(".,;:()!?»«\u2018\u2019\"") for word in words]
    # Tables and interleaved figure captions read as sentences to a regex, not to a
    # reader: stray single characters, many numbers, repeated figure references.
    if sum(1 for token in stripped if len(token) == 1) >= 1:
        return False
    if sum(1 for token in stripped if any(char.isdigit() for char in token)) > 2:
        return False
    if sum(1 for token in stripped if len(token) >= 3 and token[:1].isalpha()) < 5:
        return False
    if lowered.count("rasm") > 1 or sentence.count(",") > 4:
        return False
    return MIN_QUOTE <= len(sentence) <= MAX_QUOTE


@lru_cache(maxsize=None)
def quote_pool(subject: str, book: str, title_re: str,
               keywords: tuple[str, ...]) -> tuple[tuple[int, str], ...]:
    """Verbatim sentences of the pinned topic, each with the page it was printed on."""
    _title, start, end = pin_span(subject, book, title_re)
    found: list[tuple[int, str]] = []
    for number, body in _page_bodies(subject, book):
        if not start <= number <= end:
            continue
        flat = " ".join(body.split())
        for match in SENTENCE.finditer(flat):
            sentence = " ".join(match.group(0).split())
            if _usable(sentence, keywords):
                found.append((number, sentence))
    return tuple(found)


def pinned_evidence(subject: str, family: CurriculumFamily, rng) -> Evidence:
    """Best-matching verbatim sentence of the pinned topic, with its real page."""
    pool = quote_pool(subject, family.pin.book, family.pin.title_re, family.pin.keywords)
    if not pool:
        raise ItemError(f"{family.code}: '{family.pin.title_re}' mavzusida iqtibos topilmadi")
    # Prefer a sentence that names the topic's own concept (yuzi/hajm/maxraj), not a
    # neighbouring word that merely occurs in the same chapter.
    scored = [(sum(1 for keyword in family.pin.keywords if keyword.lower() in quote.lower()), page, quote)
              for page, quote in pool]
    best = max(score for score, _page, _quote in scored)
    candidates = [(page, quote) for score, page, quote in scored if score == best]
    page, quote = rng.choice(candidates)
    return Evidence(book=family.pin.book, page=page, quote=quote)


def _referenced(expressions: Iterable[str], names: Iterable[str]) -> set[str]:
    """Symbols an expression uses; parsed with explicit locals so `S` is not sympy's."""
    locals_ = {name: sp.Symbol(name) for name in names}
    found: set[str] = set()
    for expression in expressions:
        if not expression:
            continue
        parsed = sp.sympify(expression, locals=locals_)
        found.update(str(symbol) for symbol in parsed.free_symbols)
    return found


def _draw(family: CurriculumFamily, case: Case, rng) -> tuple[dict[str, Any], dict[str, Any]]:
    """Draw the free symbols and compute the derived ones; returns (printed, derived)."""
    derived_names = {name for name, _expression in case.derived}
    names = [spec.name for spec in family.symbols]
    needed = _referenced([case.formula, *(expression for _name, expression in case.derived)], names)
    drawn: dict[str, Any] = {}
    for spec in family.symbols:
        if spec.name in derived_names or spec.name not in needed:
            continue
        if not spec.values:
            raise ItemError(f"{family.code}: {spec.name} uchun qiymat jadvali bo'sh")
        base = sp.Rational(rng.choice(list(spec.values)), spec.scale)
        drawn[spec.name] = sp.nsimplify(base * rng.choice(list(spec.factors)))
    for larger, smaller in case.order:
        if larger in drawn and smaller in drawn:
            if drawn[larger] <= drawn[smaller]:
                drawn[larger], drawn[smaller] = drawn[smaller], drawn[larger]
            if drawn[larger] - drawn[smaller] < 5:
                # Keep school-sane numbers: "9,5 - 9,4" is a poor subtraction item.
                drawn[larger] = drawn[smaller] + 5
    for first, second in case.distinct:
        if first in drawn and second in drawn and drawn[first] == drawn[second]:
            # Equal sides make "answered with the other side" a fake distractor.
            drawn[second] = drawn[second] + 1
    derived: dict[str, Any] = {}
    for name, expression in case.derived:
        derived[name] = _evaluate(expression, {**drawn, **derived})
    printed = {name: ({**drawn, **derived})[name] for name in case.inputs}
    return printed, derived


def _question_text(case: Case, family: CurriculumFamily, values: dict[str, Any]) -> str:
    text = case.question
    for name, value in values.items():
        spec = family.symbol(name)
        text = text.replace("{" + name + "}", spec.text(value))
        text = text.replace("{" + name + "_only}", format_value(value, case.style))
    return " ".join(text.split())


def _distractor_values(case: Case, values: dict[str, Any], answer) -> list[Any]:
    values_with_target = dict(values)
    values_with_target[case.target] = answer
    found: list[Any] = []
    for expression in case.wrong:
        try:
            candidate = _evaluate(expression, values_with_target)
        except (sp.SympifyError, TypeError, ValueError, ZeroDivisionError):
            continue
        if candidate == answer or candidate <= 0:
            continue
        found.append(candidate)
    return found


def _options(answer_text: str, wrong: list[str], rng, style: str = "int") -> tuple[tuple[str, ...], int]:
    """The answer plus three declared misconceptions; never an invented filler."""
    picked: list[str] = []
    seen = {answer_text}
    for text in wrong:
        if text in seen:
            continue
        seen.add(text)
        picked.append(text)
        if len(picked) == 3:
            break
    if len(picked) < 3:
        raise ItemError(f"3 ta ishonchli chalg'ituvchi variant yasalmadi ({picked})")
    options = [answer_text] + picked
    rng.shuffle(options)
    return tuple(options), options.index(answer_text)


def build_item(family: CurriculumFamily, subject: str, rng) -> Item:
    case = rng.choice(list(family.cases))
    printed, derived = _draw(family, case, rng)
    answer = _evaluate(case.formula, {**printed, **derived})
    if case.target in derived:
        raise ItemError(f"{family.code}: noma'lum {case.target} derivatsiya qilingan bo'lmasin")
    if case.target in printed and printed[case.target] != answer:
        raise ItemError(f"{family.code}: {case.target} qiymati derivatsiya bilan mos emas")
    answer_text = format_value(answer, case.style)
    wrong: list[str] = []
    for candidate in _distractor_values(case, printed, answer):
        try:
            wrong.append(format_value(candidate, case.style))
        except ItemError:
            continue
    options, index = _options(answer_text, wrong, rng, case.style)
    evidence = pinned_evidence(subject, family, rng)
    drawn = "; ".join(f"{family.symbol(name).label} {family.symbol(name).text(value)}"
                      for name, value in printed.items())
    substituted = case.formula
    for name in sorted(printed, key=len, reverse=True):
        substituted = substituted.replace(name, format_value(printed[name], case.style))
    distractors = [f"d{position}={expression}" for position, expression
                   in enumerate(case.wrong, 1)]
    return Item(subject=subject, algorithm=family.code, grade=family.pin.grade,
                question=_question_text(case, family, printed),
                options=options, answer_index=index,
                explanation=(f"{family.title}: {drawn}. {case.label} = {case.formula} = "
                             f"{substituted} = {answer_text} {case.unit}".strip()),
                evidence=evidence, difficulty=family.difficulty, topic=evidence_topic(subject, family),
                competency=family.competence, seed="",
                tags=(f"fx={case.formula}", f"dir={case.code}", f"style={case.style}",
                      f"direction={family.direction}", f"pin={family.pin.book}::{family.pin.title_re}",
                      f"vals={','.join(f'{name}={tag_value(value)}' for name, value in printed.items())}",
                      *distractors))


def evidence_topic(subject: str, family: CurriculumFamily) -> str:
    title, _start, _end = pin_span(subject, family.pin.book, family.pin.title_re)
    return title


def _tags(item: Item) -> dict[str, str]:
    return dict(tag.split("=", 1) for tag in item.tags if "=" in tag)


def validate_pinned(item: Item) -> str:
    """Recompute the answer from the item's own tags — and check its direction."""
    family = _FAMILIES.get(item.algorithm)
    tags = _tags(item)
    if family is None:
        raise ItemError(f"{item.algorithm}: pinned oila ro'yxatda yo'q")
    if "fx" not in tags or "vals" not in tags:
        raise ItemError(f"{item.algorithm}: fx/vals teg yo'q")
    codes = {case.code for case in family.cases}
    direction = tags.get("dir", "")
    if direction not in codes:
        raise ItemError(f"{item.algorithm}: dir={direction!r} e'lon qilinmagan")
    expected = {case.formula for case in family.cases if case.code == direction}
    if tags["fx"] not in expected:
        raise ItemError(f"{item.algorithm}: dir={direction} uchun formula {tags['fx']!r} emas")
    style = tags.get("style", "int")
    values = {}
    for chunk in tags["vals"].split(","):
        name, _, raw = chunk.partition("=")
        values[name] = parse_value(raw)
    return format_value(_evaluate(tags["fx"], values), style)


def resolve_from_text(item: Item) -> str:
    """Independent recompute: numbers read back out of the printed question.

    The case is identified by its own marker phrase (not by the tags) and the
    numbers are mapped onto its declared inputs in order, so a question that asks
    for the wrong quantity — or a direction tag that lies — is caught here.
    """
    family = _FAMILIES.get(item.algorithm)
    if family is None:
        raise ItemError(f"{item.algorithm}: pinned oila ro'yxatda yo'q")
    matches = [case for case in family.cases if case.marker in item.question]
    if len(matches) != 1:
        raise ItemError(f"{item.algorithm}: savol yo'nalishi aniqlanmadi ({len(matches)} mos)")
    case = matches[0]
    numbers = NUMBER.findall(item.question)
    values: dict[str, Any] = {}
    if len(numbers) == len(case.inputs):
        for name, raw in zip(case.inputs, numbers):
            values[name] = parse_value(raw)
    else:
        unique = list(dict.fromkeys(numbers))
        if len(unique) != len(case.inputs):
            raise ItemError(f"{item.algorithm}: savoldagi sonlar ({len(numbers)}, "
                            f"{len(unique)} noyob) kirishlarga ({len(case.inputs)}) mos emas")
        for name, raw in zip(case.inputs, unique):
            values[name] = parse_value(raw)
    return format_value(_evaluate(case.formula, values), case.style)


def distractors_for(item: Item) -> dict[str, str]:
    """Recompute every declared misconception option from the item tags."""
    family = _FAMILIES.get(item.algorithm)
    if family is None:
        raise ItemError(f"{item.algorithm}: pinned oila ro'yxatda yo'q")
    tags = _tags(item)
    style = tags.get("style", "int")
    case = next((entry for entry in family.cases if entry.code == tags.get("dir")), None)
    values: dict[str, Any] = {}
    for chunk in tags.get("vals", "").split(","):
        name, _, raw = chunk.partition("=")
        if not name:
            continue
        values[name] = parse_value(raw)
    answer = _evaluate(tags["fx"], values)
    values["answer"] = answer
    if case is not None:
        values[case.target] = answer
    answer_text = format_value(answer, style)
    result: dict[str, str] = {}
    keys = sorted((key for key in tags if re.fullmatch(r"d\d+", key)), key=lambda key: int(key[1:]))
    for key in keys:
        expression = tags.get(key)
        if not expression:
            continue
        try:
            text = format_value(_evaluate(expression, values), style)
        except ItemError:
            continue
        if text == answer_text or text in result.values():
            continue
        result[key] = text
    return result


def distractor_analysis(row: dict) -> dict[str, str]:
    """`option text -> why it is wrong`, recomputed from a stored row's own tags.

    Used by the export/import layers so a wrong answer can be explained option by
    option: the tag already declares the misconception (`d1=(v+v0)/t`), only the
    printed option text has to be recovered.
    """
    family = _FAMILIES.get(str(row.get("algorithm") or ""))
    if family is None:
        return {}
    tags = dict(tag.split("=", 1) for tag in row.get("tags") or () if "=" in tag)
    if "fx" not in tags or "vals" not in tags:
        return {}
    style = tags.get("style", "int")
    values: dict[str, Any] = {}
    for chunk in tags["vals"].split(","):
        name, _, raw = chunk.partition("=")
        if name:
            values[name] = parse_value(raw)
    try:
        answer = _evaluate(tags["fx"], values)
    except (sp.SympifyError, TypeError, ValueError, ZeroDivisionError):
        return {}
    case = next((entry for entry in family.cases if entry.code == tags.get("dir")), None)
    values["answer"] = answer
    if case is not None:
        values[case.target] = answer
    result: dict[str, str] = {}
    keys = sorted((key for key in tags if re.fullmatch(r"d\d+", key)),
                  key=lambda key: int(key[1:]))
    for key in keys:
        expression = tags.get(key) or ""
        try:
            text = format_value(_evaluate(expression, values), style)
        except (ItemError, sp.SympifyError, TypeError, ValueError, ZeroDivisionError):
            continue
        if text == format_value(answer, style) or text in result:
            continue
        result[text] = f"noto'g'ri model: {expression}"
    return result


def family_for(code: str) -> CurriculumFamily | None:
    return _FAMILIES.get(code)


def families() -> dict[str, CurriculumFamily]:
    return dict(sorted(_FAMILIES.items()))


def register_families(subject: str, entries: tuple[CurriculumFamily, ...]) -> None:
    """Register each family as an algorithm; one shared, direction-aware validator."""
    for family in entries:
        if family.code in _FAMILIES:
            raise ValueError(f"pinned oila allaqachon ro'yxatda: {family.code}")
        _FAMILIES[family.code] = family
        # Fail at import time, not mid-batch: the pin must resolve to one real topic.
        title, start, end = pin_span(subject, family.pin.book, family.pin.title_re)
        if family.pin.grade != grade_from_book(family.pin.book):
            raise ValueError(f"{family.code}: pin sinfi {family.pin.grade} kitob sinfiga mos emas")
        if not family.pin.directions:
            raise ValueError(f"{family.code}: yo'nalish (direction) e'lon qilinmagan")
        _ = (title, start, end)
        algorithm(family.code, subject, family.title, family.difficulty, LEVELS,
                  competence=family.competence)(_builder(family, subject))
    attach_validator(*[family.code for family in entries])(validate_pinned)


def _builder(family: CurriculumFamily, subject: str):
    def builder(rng, level="medium"):
        return build_item(family, subject, rng)

    builder.__doc__ = f"{family.title} ({family.pin.book})"
    builder.__name__ = family.code.replace("-", "_")
    return builder


__all__ = [
    "Case",
    "CurriculumFamily",
    "Symbol",
    "TopicPin",
    "build_item",
    "distractor_analysis",
    "distractors_for",
    "family_for",
    "families",
    "format_value",
    "page_body",
    "pin_span",
    "quote_pool",
    "register_families",
    "resolve_from_text",
    "validate_pinned",
]
