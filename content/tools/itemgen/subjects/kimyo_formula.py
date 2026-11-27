"""Chemistry by formula (H2O-style): molar mass straight from the periodic table.

The owner's example: a question must be *about* `H2O`, not only about numbers. These
two algorithms build items around a real compound and tag the item with `formula=`,
so `itemgen.objects` turns it into a filterable `formula` object and the validator
recomputes the molar mass from element masses instead of trusting a table value.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import re

from itemgen.contracts import Item, ItemError
from itemgen.evidence import evidence_for, grade_from_book
from itemgen.registry import algorithm, attach_validator

SUBJECT = "kimyo"
GRID = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})

MASSES = {
    "H": 1, "C": 12, "N": 14, "O": 16, "Na": 23, "Mg": 24, "Al": 27, "S": 32, "Cl": 35.5,
    "K": 39, "Ca": 40, "Fe": 56, "Cu": 64, "Zn": 65, "Ag": 108, "Ba": 137,
}
COMPOUNDS = ("H2O", "CO2", "CO", "NaCl", "NaOH", "KOH", "H2SO4", "HNO3", "HCl", "NH3",
             "CH4", "O2", "N2", "CaCO3", "CaO", "MgO", "Al2O3", "Fe2O3", "CuO", "SO2",
             "KNO3", "Na2CO3", "C6H12O6", "ZnO", "BaSO4")
MASS_RE = re.compile(r"([A-Z][a-z]?)(\d*)")


def molar_mass(formula: str) -> float:
    total = 0.0
    position = 0
    for match in MASS_RE.finditer(formula):
        if match.start() != position:
            raise ItemError(f"{formula}: formula o'qilmadi")
        position = match.end()
        symbol, count = match.group(1), match.group(2)
        if symbol not in MASSES:
            raise ItemError(f"{formula}: element noma'lum: {symbol}")
        total += MASSES[symbol] * (int(count) if count else 1)
    if position != len(formula) or total <= 0:
        raise ItemError(f"{formula}: formula to'liq o'qilmadi")
    return total


def _fmt(value: float) -> str:
    return str(int(value)) if abs(value - round(value)) < 1e-9 else f"{value:g}"


def _options(answer: str, wrong: list[str], rng) -> tuple[tuple[str, ...], int]:
    picked: list[str] = []
    seen = {answer}
    for candidate in wrong:
        if candidate in seen:
            continue
        seen.add(candidate)
        picked.append(candidate)
        if len(picked) == 3:
            break
    filler = 2
    while len(picked) < 3:
        candidate = _fmt(float(answer) + filler) if answer.replace(".", "").isdigit() else str(filler)
        if candidate not in seen:
            seen.add(candidate)
            picked.append(candidate)
        filler += 1
    options = [answer] + picked
    rng.shuffle(options)
    return tuple(options), options.index(answer)


def _item(code: str, question: str, answer: str, wrong: list[str], formula: str,
          explanation: str, difficulty: str, rng, tags: tuple[str, ...]) -> Item:
    options, index = _options(answer, wrong, rng)
    evidence = evidence_for(SUBJECT, ("molyar massa", "mol"))
    return Item(subject=SUBJECT, algorithm=code, grade=grade_from_book(evidence.book),
                question=question, options=options, answer_index=index,
                explanation=explanation, evidence=evidence, difficulty=difficulty,
                topic="molyar massa", seed="", tags=tags + (f"formula={formula}",))


@algorithm("kimyo-21", SUBJECT, "Molyar massa (formuladan)", "medium", GRID,
           competence="mol.molyar massa")
def molar_mass_question(rng, level="medium"):
    formula = rng.choice(list(COMPOUNDS))
    mass = molar_mass(formula)
    answer = _fmt(mass)
    wrong = [_fmt(mass * 2), _fmt(mass + 18), _fmt(round(mass / 2, 1))]
    return _item("kimyo-21", f"{formula} moddasining molyar massasi qancha?",
                 answer, wrong, formula,
                 f"{formula} tarkibidagi elementlar massalari yig'indisi {answer} g/mol bo'ladi.",
                 "easy" if mass < 60 else "medium", rng, (f"formula={formula}",))


@algorithm("kimyo-22", SUBJECT, "Modda miqdori (formuladan)", "medium", GRID,
           competence="mol.modda miqdori")
def moles_from_formula(rng, level="medium"):
    formula = rng.choice([name for name in COMPOUNDS if molar_mass(name) <= 180])
    mass = molar_mass(formula)
    portion = rng.choice([1, 2, 3, 4, 5]) * (10 if mass <= 60 else 5)
    grams = round(mass * portion / 10, 1)
    answer = _fmt(round(grams / mass, 2))
    wrong = [_fmt(round(grams * mass, 2)), _fmt(round(mass / grams, 2)),
             _fmt(round(grams / mass * 10, 2))]
    return _item("kimyo-22", f"{_fmt(grams)} g {formula} moddasi necha mol?",
                 answer, wrong, formula,
                 f"M = {_fmt(mass)} g/mol, n = m / M = {_fmt(grams)} / {_fmt(mass)} = {answer} mol.",
                 "medium", rng, (f"formula={formula}", f"m={_fmt(grams)}"))


@attach_validator("kimyo-21", "kimyo-22")
def validate_kimyo_formula(item: Item) -> str:
    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    formula = tags.get("formula", "")
    if not formula:
        raise ItemError(f"{item.algorithm}: formula teg yo'q")
    mass = molar_mass(formula)
    if item.algorithm == "kimyo-21":
        return _fmt(mass)
    if item.algorithm == "kimyo-22":
        grams = float(tags.get("m", "0"))
        if grams <= 0:
            raise ItemError(f"{item.algorithm}: m teg yo'q")
        return _fmt(round(grams / mass, 2))
    raise ItemError(f"{item.algorithm}: validator yo'q")
