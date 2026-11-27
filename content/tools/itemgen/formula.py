"""Data-driven formula families: one table entry = one algorithm.

Many school subjects (physics, chemistry, astronomy, geography, economics) share a
single shape: a rule `A = f(B, C)`, a numeric word problem, one asked quantity and
a unit. Instead of hand-writing twenty near-identical builders per subject, a
subject declares a table of `FormulaFamily` entries and this module turns each
entry into a registered algorithm:

* the builder draws symbol values with the seeded RNG, so every call is a new
  problem (`kam matn — ko'p kombinatsiya`);
* the answer is computed twice — `sympy` inside the builder and again inside the
  validator from `tags=("fx=...", "vals=...")`, so a wrong answer cannot slip in;
* distractors come from typical mistakes (inverted formula, forgotten square,
  unit slip), never from random noise;
* evidence is the real textbook quote returned by `evidence_for`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import sympy as sp

from itemgen.contracts import Item, ItemError
from itemgen.evidence import evidence_for, grade_from_book
from itemgen.registry import algorithm

LEVELS = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})


@dataclass(frozen=True)
class SymbolSpec:
    """One input of a formula: its name in the expression and the values to draw.

    `factors` multiplies a drawn value by a "nice" factor (1, 2, 3, 5) so a short
    value table still yields thousands of distinct problems. Values above
    `boost_limit` (densities, molar masses) are never multiplied — they would stop
    looking like school data.
    """

    name: str
    label: str
    unit: str
    values: tuple[float, ...]
    decimals: int = 0
    factors: tuple[int, ...] = (1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    offsets: tuple[int, ...] = (0, 0, 1, 2, 3, 5, -1, -2)
    boost_limit: float = 250


@dataclass(frozen=True)
class FormulaFamily:
    """One school rule turned into a parametric problem generator."""

    code: str
    title: str
    topic: str
    formula: str
    answer_label: str
    answer_unit: str
    question: str
    symbols: tuple[SymbolSpec, ...]
    grade: int
    difficulty: str = "medium"
    competence: str = ""
    wrong: tuple[str, ...] = ()
    phrasings: tuple[str, ...] = ()
    grades: tuple[int, ...] = ()
    keywords: tuple[str, ...] = field(default=())

    @property
    def lookup(self) -> tuple[str, ...]:
        return self.keywords or (self.topic,)


def _fmt(value: Any) -> str:
    """Canonical answer text; the builder and the validator must agree exactly."""
    number = sp.nsimplify(value) if not isinstance(value, sp.Basic) else value
    if isinstance(number, sp.Rational) and number.q == 1:
        return str(number.p)
    try:
        as_float = float(number)
    except (TypeError, ValueError):
        return str(number)
    if abs(as_float - round(as_float)) < 1e-9:
        return str(int(round(as_float)))
    return f"{round(as_float, 2):g}"


def _sympify(text: str, names) -> sp.Expr:
    """Parse with explicit symbols: `S`, `N`, `E` collide with sympy built-ins."""
    return sp.sympify(text, locals={str(name): sp.Symbol(str(name)) for name in names})


def _evaluate(family: FormulaFamily, values: dict[str, Any]):
    expr = _sympify(family.formula, values)
    substituted = expr.subs({sp.Symbol(name): value for name, value in values.items()})
    return sp.nsimplify(sp.simplify(substituted))


def _value_text(value: Any) -> str:
    number = value if isinstance(value, sp.Basic) else sp.nsimplify(value)
    if isinstance(number, sp.Rational) and number.q == 1:
        return str(number.p)
    return f"{float(number):g}"


def _draw(rng, family: FormulaFamily) -> dict[str, Any]:
    """Exact rational values: numbers stay printable and the recompute stays exact."""
    drawn: dict[str, Any] = {}
    for spec in family.symbols:
        base = sp.Rational(str(rng.choice(list(spec.values))))
        factor = rng.choice(list(spec.factors)) if spec.factors else 1
        if factor != 1 and abs(float(base)) > spec.boost_limit:
            factor = 1
        value = base * factor
        # Small offsets keep the numbers natural while multiplying combinations.
        if spec.offsets and abs(float(value)) <= spec.boost_limit:
            value += rng.choice(list(spec.offsets))
            if value <= 0:
                value = base
        drawn[spec.name] = value
    return drawn


def _substitute(template: str, family: FormulaFamily, values: dict[str, Any]) -> str:
    text = template
    for spec in family.symbols:
        text = text.replace("{" + spec.name + "}", f"{_value_text(values[spec.name])} {spec.unit}".strip())
        text = text.replace("{" + spec.name + "_only}", _value_text(values[spec.name]))
    return " ".join(text.split())


def _wrong_answers(family: FormulaFamily, values: dict[str, Any], answer) -> list[Any]:
    candidates: list[Any] = []
    for expression in family.wrong:
        try:
            expr = _sympify(expression, values)
            candidates.append(sp.nsimplify(expr.subs({sp.Symbol(name): value
                                                      for name, value in values.items()})))
        except (sp.SympifyError, TypeError, ValueError, ZeroDivisionError):
            continue
    for factor in (10, 2, sp.Rational(1, 2), 100):
        candidates.append(answer * sp.Rational(str(factor)))
    return candidates


def _tags(family: FormulaFamily, values: dict[str, Any]) -> tuple[str, ...]:
    joined = ",".join(f"{spec.name}={_value_text(values[spec.name])}" for spec in family.symbols)
    return (f"fx={family.formula}", f"vals={joined}")


def _options(answer_text: str, wrong: list[Any], rng) -> tuple[tuple[str, ...], int]:
    picked: list[str] = []
    seen = {answer_text}
    for candidate in wrong:
        text = _fmt(candidate)
        if text in seen or not text:
            continue
        seen.add(text)
        picked.append(text)
        if len(picked) == 3:
            break
    filler = 2
    while len(picked) < 3:
        text = _fmt(sp.Integer(answer_text) + filler) if answer_text.lstrip("-").isdigit() else f"{filler}"
        if text not in seen:
            seen.add(text)
            picked.append(text)
        filler += 1
    options = [answer_text] + picked
    rng.shuffle(options)
    return tuple(options), options.index(answer_text)


def _explanation(family: FormulaFamily, values: dict[str, Any], answer_text: str) -> str:
    parts = [f"{spec.label} {_value_text(values[spec.name])} {spec.unit}".strip()
             for spec in family.symbols]
    formula = family.formula
    for spec in sorted(family.symbols, key=lambda entry: -len(entry.name)):
        formula = formula.replace(spec.name, _value_text(values[spec.name]))
    return (f"{family.title}: {'; '.join(parts)}. "
            f"{family.answer_label} = {family.formula} = {formula} = "
            f"{answer_text} {family.answer_unit}".strip())


def build_family_item(family: FormulaFamily, subject: str, rng) -> Item:
    values = _draw(rng, family)
    answer = _evaluate(family, values)
    answer_text = _fmt(answer)
    options, index = _options(answer_text, _wrong_answers(family, values, answer), rng)
    grade = rng.choice(list(family.grades)) if family.grades else 0
    if grade:
        # A rule taught in several grades: cite that grade's book, fall back to a
        # real sentence from it when the topic layer has no keyword there.
        evidence = evidence_for(subject, family.lookup, grade=grade, allow_fallback=True)
    else:
        # Declared grade wins: the quote must come from that grade's book, never from
        # a lower grade that happens to contain the keyword.
        grade = family.grade
        evidence = (evidence_for(subject, family.lookup, grade=grade, allow_fallback=True)
                    if grade else evidence_for(subject, family.lookup))
        grade = grade or grade_from_book(evidence.book)
    template = rng.choice((family.question,) + family.phrasings)
    return Item(subject=subject, algorithm=family.code, grade=grade,
                question=_substitute(template, family, values),
                options=options, answer_index=index,
                explanation=_explanation(family, values, answer_text),
                evidence=evidence, difficulty=family.difficulty, topic=family.topic,
                competency=family.competence, seed="",
                tags=_tags(family, values))


def validate_family_item(item: Item) -> str:
    """Recompute the answer from the item's own tags (no family lookup needed)."""
    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    if "fx" not in tags or "vals" not in tags:
        raise ItemError(f"{item.algorithm}: formulali savol uchun fx/vals teg yo'q")
    values = {}
    for chunk in tags["vals"].split(","):
        name, _, raw = chunk.partition("=")
        try:
            values[name] = sp.Rational(raw)
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ItemError(f"{item.algorithm}: vals buzuq: {chunk!r}") from exc
    try:
        expr = _sympify(tags["fx"], values)
    except (SyntaxError, TypeError, ValueError, AttributeError) as exc:
        raise ItemError(f"{item.algorithm}: formulani o'qib bo'lmadi: {tags['fx']!r}") from exc
    missing = {str(symbol) for symbol in expr.free_symbols} - set(values)
    if missing:
        raise ItemError(f"{item.algorithm}: qiymat yetishmaydi: {sorted(missing)}")
    answer = sp.nsimplify(sp.simplify(expr.subs({sp.Symbol(name): value
                                                 for name, value in values.items()})))
    return _fmt(answer)


def register_families(subject: str, families: tuple[FormulaFamily, ...],
                      validator: Callable[[Item], str] = validate_family_item) -> None:
    """Register every family as an algorithm and attach the shared validator."""
    for family in families:
        builder = _make_builder(family, subject)
        algorithm(family.code, subject, family.title, family.difficulty, LEVELS,
                  competence=family.competence)(builder)
    attached = [family.code for family in families]

    def _validate(item: Item) -> str:
        if item.algorithm in attached:
            return validator(item)
        raise ItemError(f"{item.algorithm}: validator yo'q")

    from itemgen.registry import attach_validator

    attach_validator(*attached)(_validate)


def _make_builder(family: FormulaFamily, subject: str):
    def builder(rng, level="medium"):
        return build_family_item(family, subject, rng)

    builder.__doc__ = f"{family.title}: {family.formula} ({family.answer_unit})"
    builder.__name__ = family.code.replace("-", "_")
    return builder


__all__ = [
    "FormulaFamily",
    "SymbolSpec",
    "build_family_item",
    "register_families",
    "validate_family_item",
]
