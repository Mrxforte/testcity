"""Solve DTM questions where the pattern is provable, and prove it by option match.

No answer is written unless the independently computed number equals one printed
option. A solver therefore does two jobs at once: it fills `answer`, and its
match proves the pattern is implementable — the same pattern then becomes an
infinite generator family.

Answer metadata written per question:

    answer: "B"                # matched option letter
    answer_value: 60           # computed value
    answer_method: "om_qonuni" # solver that produced it
    answer_source: "computed"  # never "guessed"
    answer_options_matched: 1  # must be exactly 1; ambiguity -> unresolved

Usage:
    python content/tools/dtm_solve.py content/exams/dtm-2019 --subject fizika
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

LETTERS = "ABCD"
SCI = re.compile(r"(\d+(?:[.,]\d+)?)\s*[·*x×]?\s*10\s*\^?\s*(-?\d+)")
NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def parse_number(text: str) -> float | None:
    """`1,5` -> 1.5, `5 · 1019` -> 5e19, `3/2` -> 1.5, `−6` -> -6."""
    raw = str(text).strip().replace("−", "-").replace("\u2212", "-")
    sci = SCI.fullmatch(raw)
    if sci:
        exponent = sci.group(2)
        if len(exponent) > 2 and exponent.startswith("10"):
            exponent = exponent[2:]
        try:
            return float(sci.group(1).replace(",", ".")) * 10 ** int(exponent)
        except ValueError:
            return None
    fraction = re.fullmatch(r"-?\d+\s*/\s*\d+", raw)
    if fraction:
        numerator, denominator = raw.split("/")
        try:
            return int(numerator) / int(denominator)
        except ZeroDivisionError:
            return None
    number = NUM.fullmatch(raw)
    if number:
        return float(number.group(0).replace(",", "."))
    return None


def option_values(options: list[str]) -> list[float | None]:
    return [parse_number(option) for option in options]


def match_option(values: list[float | None], answer: float) -> list[int]:
    """Indexes whose printed option equals the computed answer (relative 0.5%)."""
    found = []
    for index, value in enumerate(values):
        if value is None:
            continue
        if abs(value - answer) <= max(abs(answer) * 0.005, 1e-9):
            found.append(index)
    return found


def _num(text: str, pattern: str, flags: int = re.I) -> float | None:
    match = re.search(pattern, text, flags)
    return parse_number(match.group(1)) if match else None


@dataclass
class Solution:
    value: float
    method: str


Solver = Callable[[str, str], Solution | None]


def _s_extraction_heat(text: str, topic: str) -> Solution | None:
    """Q = ΔU for an isochoric process."""
    if "izoxorik" not in text.lower():
        return None
    value = _num(text, r"ichki energiyasi\s+([\d.,]+)")
    return Solution(value, "izoxorik_Q_du") if value is not None else None


def _s_jet_thrust(text: str, topic: str) -> Solution | None:
    """F = (dm/dt)·v, answer in kN: 'har sekundda 12 kg gaz 3200 m/s ... tortish kuchi (kN)'."""
    if "har sekundda" not in text.lower() or "tezlik" not in text.lower():
        return None
    mass = _num(text, r"har sekundda\s+([\d.,]+)\s*kg")
    speed = _num(text, r"([\d.,]+)\s*m/s")
    if mass is None or speed is None:
        return None
    value = mass * speed
    if "(kn)" in text.lower() or "kn)" in text.lower():
        value /= 1000
    return Solution(value, "reaktiv_tortish")


def _s_lens_magnified_image(text: str, topic: str) -> Solution | None:
    """Virtual, k-times magnified image of a converging lens: d = f(1-1/k), L = d(1+k)."""
    lowered = text.lower()
    if "linza" not in lowered or "mavhum tasvir" not in lowered:
        return None
    focal = _num(text, r"fokus masofasi\s+([\d.,]+)\s*sm")
    factor = _num(text, r"([\d.,]+)\s*marta kattalashgan")
    if focal is None or factor is None or factor <= 1:
        return None
    distance = focal * (1 - 1 / factor)
    return Solution(distance * (1 + factor), "linza_kattalashtirish")


def _s_harmonic_velocity(text: str, topic: str) -> Solution | None:
    """v_max = A·ω from x = A·sin(k·t) — ω = k (coefficient of t)."""
    lowered = text.lower()
    if "garmonik tebranish" not in lowered or "maksimal tezlik" not in lowered:
        return None
    match = re.search(r"sin\s*\(\s*([^)]*?)\s*t\s*\)", text, re.I)
    if not match:
        return None
    coefficient = match.group(1).strip()
    if coefficient in ("", "π", "pi"):
        omega = 3.141592653589793
    else:
        fraction = re.fullmatch(r"(π|pi)?\s*/?\s*(\d+)", coefficient)
        if fraction:
            omega = 3.141592653589793 / float(fraction.group(2))
        else:
            value = _num(coefficient, r"([\d.,]+)")
            if value is None:
                return None
            omega = value * 3.141592653589793 if "π" in coefficient else value
    return Solution(omega, "garmonik_v_max")


def _s_ohm(text: str, topic: str) -> Solution | None:
    """U = I·R with I = q/t (time converted from minutes)."""
    lowered = text.lower()
    if "kuchlanish" not in lowered or "zaryad" not in lowered or "qarshilig" not in lowered:
        return None
    charge = _num(text, r"([\d.,]+)\s*C\s+zaryad")
    resistance = _num(text, r"qarshiligi\s+([\d.,]+)\s*(?:Ω|Om|om)")
    minutes = _num(text, r"([\d.,]+)\s*(?:minut|daqiqa)")
    seconds = _num(text, r"([\d.,]+)\s*(?:s|sekund)\b")
    if charge is None or resistance is None or (minutes is None and seconds is None):
        return None
    time_s = minutes * 60 if minutes is not None else seconds
    return Solution(charge / time_s * resistance, "om_qonuni")


def _s_power(text: str, topic: str) -> Solution | None:
    """P = U·I — kuchlanish (V) and tok kuchi (A) given."""
    lowered = text.lower()
    if "quvvat" not in lowered:
        return None
    voltage = _num(text, r"([\d.,]+)\s*V\b")
    current = _num(text, r"([\d.,]+)\s*A\s*(?:tok|kuch)?")
    if voltage is None or current is None:
        return None
    return Solution(voltage * current, "quvvat_ui")


def _s_wave_length(text: str, topic: str) -> Solution | None:
    """λ = v/ν for sound."""
    lowered = text.lower()
    if "to'lqin uzunligi" not in lowered and "to‘lqin uzunligi" not in lowered:
        return None
    speed = _num(text, r"([\d.,]+)\s*m/s")
    freq = _num(text, r"([\d.,]+)\s*Hz")
    if speed is None or freq is None:
        return None
    return Solution(speed / freq, "tolqin_uzunligi")


def _s_weight(text: str, topic: str) -> Solution | None:
    """F = m·g."""
    lowered = text.lower()
    if "og'irlik kuchi" not in lowered and "og‘irlik kuchi" not in lowered:
        return None
    mass = _num(text, r"massasi\s+([\d.,]+)")
    gravity = _num(text, r"g\s*=\s*([\d.,]+)")
    if mass is None or gravity is None:
        return None
    return Solution(mass * gravity, "ogirlik_kuchi")


def _s_molar_volume(text: str, topic: str) -> Solution | None:
    """V = n·M/ρ (litres) for 'necha hajmni (l)' questions."""
    lowered = text.lower()
    if "mol" not in lowered or "hajm" not in lowered:
        return None
    moles = _num(text, r"([\d.,]+)\s*mol")
    molar = _num(text, r"M\s*=\s*([\d.,]+)")
    density = _num(text, r"ρ\s*=\s*([\d.,]+)")
    if moles is None or molar is None or density is None:
        return None
    return Solution(moles * molar / density, "mol_hajm")


def _s_density_mass(text: str, topic: str) -> Solution | None:
    """ρ = m/V when mass (kg) and volume (m³) are given."""
    lowered = text.lower()
    if "zichlig" not in lowered or "hajm" not in lowered:
        return None
    mass = _num(text, r"massasi\s+([\d.,]+)\s*kg")
    volume = _num(text, r"hajmi\s+([\d.,]+)\s*m³")
    if mass is None or volume is None:
        return None
    return Solution(mass / volume, "zichlik")


SOLVERS: dict[str, tuple[Solver, ...]] = {
    "fizika": (_s_extraction_heat, _s_jet_thrust, _s_lens_magnified_image,
               _s_harmonic_velocity, _s_ohm, _s_power, _s_wave_length, _s_weight,
               _s_molar_volume, _s_density_mass),
}


def solve_question(question: dict) -> dict | None:
    """Return the answer fields, or None when no solver proves one option."""
    subject = question.get("subject", "")
    text = question.get("question", "")
    topic = question.get("topic", "")
    options = question.get("options") or []
    if len(options) != 4:
        return None
    values = option_values(options)
    if any(value is None for value in values):
        return None
    for solver in SOLVERS.get(subject, ()):
        try:
            solution = solver(text, topic)
        except (ValueError, ZeroDivisionError):
            continue
        if solution is None:
            continue
        matches = match_option(values, solution.value)
        if len(matches) == 1:
            return {
                "answer": LETTERS[matches[0]],
                "answer_value": round(solution.value, 6),
                "answer_method": solution.method,
                "answer_source": "computed",
                "answer_options_matched": 1,
            }
    return None


def solve_file(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    solved = 0
    for row in payload.get("questions", []):
        result = solve_question(row)
        if result:
            row.update(result)
            solved += 1
    payload["answered"] = solved
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return payload


def run(folder: Path, subject: str = "") -> dict:
    total = solved = 0
    methods: dict[str, int] = {}
    by_topic: dict[str, int] = {}
    for path in sorted(folder.rglob("*.json")):
        if path.name in ("index.json",) or "by-topic" in path.parts or "by-direction" in path.parts:
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if subject and payload.get("subject") != subject:
            continue
        for row in payload.get("questions", []):
            total += 1
            result = solve_question(row)
            if not result:
                continue
            row.update(result)
            solved += 1
            methods[result["answer_method"]] = methods.get(result["answer_method"], 0) + 1
            by_topic[row.get("topic", "")] = by_topic.get(row.get("topic", ""), 0) + 1
        payload["answered"] = sum(1 for row in payload["questions"] if row.get("answer"))
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"questions": total, "solved": solved, "methods": methods, "by_topic": by_topic}


def regroup(folder: Path) -> dict:
    """Rebuild by-topic/by-direction files and the `answered` counter after solving."""
    from collections import Counter

    from dtm_ingest import _write_group

    index_path = folder / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    for subj_dir in sorted(path for path in folder.iterdir() if path.is_dir()):
        rows: list[dict] = []
        for path in sorted(subj_dir.glob("*.json")):
            payload = json.loads(path.read_text(encoding="utf-8"))
            for row in payload.get("questions", []):
                rows.append({**row, "variant": payload.get("variant"), "file": path.name})
        if not rows:
            continue
        subject = subj_dir.name
        topics = Counter(row["topic"] for row in rows)
        directions = Counter(row["direction"] for row in rows)
        for topic in topics:
            _write_group(subj_dir / "by-topic" / f"{topic}.json", subject, "topic", topic,
                         [row for row in rows if row["topic"] == topic])
        for direction in directions:
            _write_group(subj_dir / "by-direction" / f"{direction}.json", subject,
                         "direction", direction,
                         [row for row in rows if row["direction"] == direction])
        stats = index.setdefault("analysis", {}).setdefault(subject, {})
        stats["questions"] = len(rows)
        stats["answered"] = sum(1 for row in rows if row.get("answer"))
        stats["topics"] = dict(sorted(topics.items(), key=lambda item: -item[1]))
        stats["directions"] = dict(sorted(directions.items(), key=lambda item: -item[1]))
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return index


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", help="content/exams/dtm-2019")
    parser.add_argument("--subject", default="")
    args = parser.parse_args(argv)
    report = run(Path(args.folder), args.subject)
    regroup(Path(args.folder))
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
