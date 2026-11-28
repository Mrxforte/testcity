"""Offline assessment-quality gates inspired by TarixUstoz's bank generator.

Historical reference: TarixUstoz/testcity/content/tools/generate_questions.py
prefers neighboring chapter facts, plausible nearby years, permutation matching,
and chronological reasoning. These are *assessment principles*, not universal
History templates: every subject applies them to its own competency.

This module never accesses a database or network.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from statistics import median

_MATCH = re.compile(r"^1-([A-D]),\s*2-([A-D]),\s*3-([A-D]),\s*4-([A-D])$")
_YEAR = re.compile(r"^(?:mil\.\s*avv\.\s*)?(\d{2,4})(?:-yil(?:da)?)?$", re.IGNORECASE)
_NUMBER = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
_RANGE = re.compile(r"^(\d{2,4})\s*[–-]\s*(\d{2,4})(?:-yillar)?$")


def matching_permutation(option: str) -> tuple[str, ...] | None:
    found = _MATCH.fullmatch(option.strip())
    if not found or set(found.groups()) != set("ABCD"):
        return None
    return found.groups()


def near_numeric_distractors(correct: int, candidates: list[int], *,
                             max_distance: int, min_distance: int = 1) -> list[int]:
    """Rank credible near misses; NEVER auto-accept an unverified true alternative.

    Candidates must already be known to be wrong for the particular question
    (e.g. other measurements from the same chapter or mathematical misconceptions).
    """
    return sorted({n for n in candidates if n != correct and
                   min_distance <= abs(n - correct) <= max_distance},
                  key=lambda n: (abs(n - correct), n))


def numeric_option_values(options: list[str]) -> list[float] | None:
    values = []
    for item in options:
        if not _NUMBER.fullmatch(item.strip()):
            return None
        values.append(float(item.replace(",", ".")))
    return values


def date_option_values(options: list[str]) -> list[int] | None:
    parsed = []
    for item in options:
        match = _YEAR.fullmatch(item.strip())
        if not match:
            return None
        value = int(match.group(1))
        if "avv" in item.lower():
            value = -value
        parsed.append(value)
    return parsed


def date_range_values(options: list[str]) -> list[tuple[int, int]] | None:
    parsed = []
    for item in options:
        match = _RANGE.fullmatch(item.strip())
        if not match:
            return None
        start, end = int(match.group(1)), int(match.group(2))
        if end < start:
            return None
        parsed.append((start, end))
    return parsed


def quality_issues(record: dict, *, strict_numeric: bool = False) -> list[str]:
    """Check mechanical plausibility; cannot replace independent fact validation.

    Values must share units, date precision, and response length. For numerics,
    'close' is relative to competency and never an absolute +/- 3 rule.
    """
    problems = []
    opts = [str(o).strip() for o in (record.get("options") or [])]
    if len(opts) != 4 or any(not x for x in opts):
        return ["invalid_option_count_or_empty"]
    answer = record.get("answer_index")
    if type(answer) is not int or not 0 <= answer < 4:
        return ["invalid_answer_index"]
    normalized = [x.casefold() for x in opts]
    if len(set(normalized)) != 4:
        problems.append("duplicate_options")
    alg = str(record.get("algorithm") or "")
    if alg.endswith("-matching") or record.get("item_format") == "matching_mcq4":
        perms = [matching_permutation(x) for x in opts]
        if any(p is None for p in perms):
            problems.append("invalid_matching_permutation")
        elif len(set(perms)) != 4:
            problems.append("matching_duplicate_permutations")
    lengths = [len(x) for x in opts]
    # Long-form options should be reasonably balanced; do not penalize numeric MCQs.
    if max(lengths) >= 65 and min(lengths) >= 15 and max(lengths) > 2.8 * median(lengths):
        problems.append("option_length_outlier")
    years = date_option_values(opts)
    if years is not None:
        if any(("avv" in x.lower()) != ("avv" in opts[answer].lower()) for x in opts):
            problems.append("mixed_bce_ce_precision")
        if strict_numeric:
            target = years[answer]
            limit = max(10, min(50, round(abs(target) * 0.04)))
            if any(abs(n - target) > limit for n in years):
                problems.append("implausibly_distant_year_distractor")
    numbers = numeric_option_values(opts)
    if numbers is not None and strict_numeric:
        # Use conservative warnings only: widely spread options can be legitimate.
        correct = abs(numbers[answer])
        if correct > 0 and max(abs(n) for n in numbers) > 10 * correct:
            problems.append("extreme_numeric_distractor")
    spans = date_range_values(opts)
    if spans is not None:
        durations = [end - start for start, end in spans]
        if max(durations) != min(durations):
            problems.append("inconsistent_range_width")
    return problems
