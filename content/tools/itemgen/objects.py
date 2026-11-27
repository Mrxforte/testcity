"""Machine-readable objects inside a question — for every subject, not just chemistry.

A generated item is text, but a bank needs to be *selectable*: "give me the items
about H2O", "items with a m/s quantity", "items about 1961". This module extracts
those objects deterministically (no ML, no guessing) from the item text and its
tags, so any subject gets the same structural layer:

* `formula`  — chemical formula validated against real element symbols (`H2O`, `CaCO3`);
* `quantity` — number + unit (`25 m/s`, `500 g`, `20 °C`, `3.5 mol/l`);
* `equation` — equation/inequality carried in the item tags (`5*(x-1)+4=3*x`);
* `year`     — historical year written as `1961-yil` / `1961 yil`.

Anything else is deliberately NOT extracted: a wrong object is worse than none.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

ELEMENTS = frozenset("""
H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr
Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm
Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr
""".split())

FORMULA_CANDIDATE = re.compile(r"\b[A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*){1,}\b")
FORMULA_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)")
UNITS = (
    "km/soat", "kg/m³", "kg/m3", "g/mol", "mol/l", "kJ/(kg·°C)", "km/s", "m/s²", "m/s2",
    "m/s", "km²", "km2", "m²", "m2", "m³", "m3", "°C", "kJ", "Pa", "Nm", "kW", "ml",
    "km", "sm", "mm", "nm", "kg", "mg", "mol", "mmol", "Da", "a.b.", "pc", "kW", "W",
    "J", "N", "l", "m", "s", "g", "%",
)
QUANTITY = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(" + "|".join(re.escape(unit) for unit in UNITS) + r")(?![\w])")
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\s*-?\s*yil", re.IGNORECASE)


def _number(text: str) -> str:
    return text.replace(",", ".")


def formulas(text: str) -> list[str]:
    """Valid element sequences only: 'Matematika' is rejected, 'H2O' is kept."""
    found: list[str] = []
    for candidate in FORMULA_CANDIDATE.findall(text):
        tokens = FORMULA_TOKEN.findall(candidate)
        if len(tokens) < 2 or any(symbol not in ELEMENTS for symbol, _ in tokens):
            continue
        if len(candidate) < 3:
            continue
        if candidate not in found:
            found.append(candidate)
    return found


def quantities(text: str) -> list[dict[str, str]]:
    seen: list[dict[str, str]] = []
    for value, unit in QUANTITY.findall(text):
        entry = {"type": "quantity", "value": f"{_number(value)} {unit}".strip(),
                 "normalized": f"{_number(value)}|{unit}"}
        if entry["normalized"] not in {row["normalized"] for row in seen}:
            seen.append(entry)
    return seen


def years(text: str) -> list[int]:
    return sorted({int(year) for year in YEAR.findall(text)})


EQUATION_KEYS = ("eq", "ineq", "fx")
EXPRESSION_KEYS = ("param", "legs", "pts", "fact", "dom", "sqrt", "pow", "ap", "gp", "cyl",
                   "comb", "prob", "mean", "pct", "par", "fn", "vals")


def equations(tags: Iterable[str]) -> list[str]:
    """Tags carry the machine-readable form; equations first, other expressions after."""
    return [entry["value"] for entry in tagged(tags)]


def tagged(tags: Iterable[str]) -> list[dict[str, str]]:
    """Every numeric tag becomes an object: `equation` or `expression`."""
    found: list[dict[str, str]] = []
    for tag in tags:
        key, _, value = tag.partition("=")
        if not value or not any(char.isdigit() for char in value) and key not in EQUATION_KEYS:
            continue
        if key in EQUATION_KEYS:
            kind = "equation"
        elif key in EXPRESSION_KEYS:
            kind = "expression"
        else:
            continue
        found.append({"type": kind, "value": value, "normalized": value.casefold()})
    return found


def extract(item: dict[str, Any]) -> list[dict[str, Any]]:
    """All objects of one item, in a stable order (formula, quantity, equation, year)."""
    evidence = item.get("evidence") or {}
    text = " ".join(str(item.get(key, "")) for key in ("question", "explanation"))
    evidence_text = str(evidence.get("quote", ""))
    objects: list[dict[str, Any]] = [
        {"type": "formula", "value": formula, "normalized": formula.casefold()}
        for formula in formulas(text)
    ]
    objects.extend(quantities(text))
    objects.extend(tagged(item.get("tags") or ()))
    objects.extend({"type": "year", "value": str(year), "normalized": str(year)}
                   for year in years(text))
    # A textbook sentence may name the compound/quantity the item is anchored to.
    known = {entry["normalized"] for entry in objects}
    for formula in formulas(evidence_text):
        if formula.casefold() not in known:
            known.add(formula.casefold())
            objects.append({"type": "formula", "value": formula, "normalized": formula.casefold()})
    for entry in quantities(evidence_text):
        if entry["normalized"] not in known:
            known.add(entry["normalized"])
            objects.append(entry)
    return objects


def index(items: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    """object value -> item questions that mention it (used by the filter/report)."""
    result: dict[str, list[str]] = {}
    for item in items:
        for entry in item.get("objects") or extract(item):
            result.setdefault(entry["normalized"], []).append(str(item.get("question", "")))
    return result


def summary(items: Iterable[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        for entry in item.get("objects") or extract(item):
            counts[entry["type"]] = counts.get(entry["type"], 0) + 1
    return dict(sorted(counts.items()))


__all__ = ["ELEMENTS", "equations", "extract", "formulas", "index", "quantities", "summary",
           "tagged", "years"]
