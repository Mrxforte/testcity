"""Strict, offline TestCity premium-question quality gates.

This is a **candidate quality audit**, not factual truth verification.
It cannot certify a question without an independently checked answer and
confirmed evidence linkage. Use before packaging 100k-item shards.

Never apply fixed ±2/±3-year or ±10/±15-number offsets globally:
wrong alternatives must be independently proven and domain appropriate.
"""
from __future__ import annotations

import re
import unicodedata
from statistics import median

_GENERIC = (
    "darslikda berilgan", "darslikka ko'ra", "darslikka koʻra",
    "manbada berilgan", "kitobda yozilgan", "matnda keltirilgan",
)
_WORDS = re.compile(r"\S+")
_YEAR = re.compile(r"^(?:mil\.\s*avv\.\s*)?(\d{3,4})(?:-yil(?:da)?)?$", re.I)
_NUMBER = re.compile(r"^([+-]?\d+(?:[.,]\d+)?)(?:\s*(cm|mm|dm|m|km|kg|g|s|soat|m²|cm²|cm³|m³|mol|ar|ha))?$", re.I)
_MATCH = re.compile(r"^1-([A-D]),\s*2-([A-D]),\s*3-([A-D]),\s*4-([A-D])$")
_STOP = {"yo‘q", "yoki", "emas", "hech", "faqat", "barcha", "to‘g‘ri", "noto‘g‘ri"}


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text or ""))
    return re.sub(r"\s+", " ", text).strip()


def option_length_issues(options: list[str]) -> list[str]:
    """Detect short-answer giveaways without demanding identical wording.

    Equivalent numeric answers and permutations are treated separately; the
    check applies only to natural-language alternatives.
    """
    if len(options) != 4:
        return ["four_options_required"]
    clean_options = [clean(x) for x in options]
    if any(not x for x in clean_options):
        return ["empty_option"]
    if all(_MATCH.fullmatch(x) for x in clean_options):
        return []
    parsed = [_NUMBER.fullmatch(x) for x in clean_options]
    if all(parsed):
        units = {x.group(2) or "" for x in parsed}
        return [] if len(units) == 1 else ["mixed_units_in_options"]
    lengths = [len(_WORDS.findall(x)) for x in clean_options]
    chars = [len(x) for x in clean_options]
    if max(lengths) < 4:
        return []   # names, single words, short numbers and labels
    issues = []
    if max(lengths) >= 7 and min(lengths) > 0 and max(lengths) / min(lengths) > 1.7:
        issues.append("unbalanced_word_length")
    if max(chars) >= 48 and min(chars) > 0 and max(chars) / min(chars) > 1.8:
        issues.append("unbalanced_character_length")
    return issues


def evidence_issues(row: dict) -> list[str]:
    issues = []
    e = row.get("evidence") or {}
    if not isinstance(e, dict) or not clean(e.get("book")):
        return ["missing_book"]
    if type(e.get("page")) is not int or e["page"] < 1:
        issues.append("missing_page")
    if len(clean(e.get("quote"))) < 12:
        issues.append("missing_source_quote")
    ref = row.get("source_object") or {}
    if not isinstance(ref, dict) or not clean(ref.get("id")):
        issues.append("missing_source_object_id")
    if not clean(row.get("topic")):
        issues.append("missing_topic")
    # The main UI's directions are distinct from quiz formats or exam tags.
    if not clean(row.get("direction_code")):
        issues.append("missing_direction_code")
    if not clean(row.get("chapter")):
        issues.append("missing_chapter_or_explicit_chapterless_marker")
    if not clean(row.get("explanation")):
        issues.append("missing_explanation")
    else:
        text = clean(row["explanation"]).casefold().replace("’", "'").replace("ʻ", "'")
        if any(phrase in text for phrase in _GENERIC):
            issues.append("generic_textbook_explanation")
        if len(text) < 50:
            issues.append("insufficient_explanation_detail")
    return issues


def reasoning_issues(row: dict) -> list[str]:
    issues = []
    options = row.get("options")
    if not isinstance(options, list) or len(options) != 4:
        return ["wrong_option_count"]
    if len({clean(x).casefold() for x in options}) != 4:
        issues.append("duplicate_options")
    if type(row.get("answer_index")) is not int or row["answer_index"] not in range(4):
        issues.append("invalid_answer_index")
    issues.extend(option_length_issues(options))
    if row.get("item_format") == "matching_mcq4" or str(row.get("algorithm","")).endswith("-matching"):
        permutations = []
        for option in options:
            match = _MATCH.fullmatch(clean(option))
            if match is None or set(match.groups()) != set("ABCD"):
                issues.append("invalid_bijective_matching")
                break
            permutations.append(match.groups())
        if permutations and len(set(permutations)) != 4:
            issues.append("duplicate_matching_permutations")
    if row.get("review_status") == "VERIFIED" and not row.get("independent_review"):
        issues.append("unproven_verified_status")
    return issues


def distractor_issues(row: dict) -> list[str]:
    """Warnings for suspicious alternatives; never pretend a distance is proof."""
    options = row.get("options") or []
    index = row.get("answer_index")
    if len(options) != 4 or type(index) is not int or index not in range(4):
        return []
    issues = []
    parsed = [_NUMBER.fullmatch(clean(x)) for x in options]
    if all(parsed):
        units = {m.group(2) or "" for m in parsed}
        if len(units) != 1:
            issues.append("incomparable_numeric_units")
        else:
            values = [float(m.group(1).replace(",", ".")) for m in parsed]
            target = values[index]
            scale = max(abs(target), 1.0)
            if max(abs(x-target) for i,x in enumerate(values) if i != index) > max(10, scale * 0.35):
                issues.append("far_numeric_distractor_review")
    dates = [_YEAR.fullmatch(clean(x)) for x in options]
    if all(dates):
        years = [int(m.group(1)) for m in dates]
        if max(years)-min(years) > 100:
            issues.append("far_year_distractor_review")
    if row.get("item_format") in ("mcq4", "matching_mcq4"):
        analysis = row.get("distractor_analysis")
        if not isinstance(analysis, dict) or len(analysis) < 3:
            issues.append("no_explanation_for_three_distractors")
        elif any(not clean(x) for x in analysis.values()):
            issues.append("blank_distractor_reason")
    return issues


def audit(row: dict) -> dict:
    errors = evidence_issues(row) + reasoning_issues(row)
    warnings = distractor_issues(row)
    return {
        "errors": sorted(set(errors)), "warnings": sorted(set(warnings)),
        "mechanical_gate_pass": not errors,
        "editorial_validation_required": True,
        "can_mark_verified": False,
    }
