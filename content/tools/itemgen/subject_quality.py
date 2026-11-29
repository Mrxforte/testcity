"""Subject-aware premium validation for non-History question candidates.

These gates are deliberately a second layer on top of itemgen/contracts.py.
A plausible distractor is not necessarily wrong: final VERIFIED promotion still
requires a subject-specific independent answer checker and editorial sampling.
"""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

NON_HISTORY_SUBJECTS = (
    "matematika", "ona-tili", "adabiyot", "ingliz-tili", "rus-tili",
    "fizika", "kimyo", "biologiya", "geografiya", "informatika",
    "fransuz-tili", "nemis-tili", "ozbek-tili", "astronomiya",
    "tabiatshunoslik", "tabiiy-fanlar", "dunyo-dinlari-tarixi",
    "huquq", "manaviyat-asoslari", "milliy-istiqlol-goyasi",
    "odobnoma", "tarbiya", "vatan-tuygusi",
    "chaqiruv-tayyorgarligi", "chizmachilik",
    "jismoniy-tarbiya", "musiqa", "tasviriy-sanat",
    "texnologiya", "iqtisod",
)

@dataclass(frozen=True)
class SubjectQualityPolicy:
    subject: str
    numeric_nearness_ratio: Decimal | None
    text_length_ratio: float
    minimum_competence_code: bool
    requires_question_asset_for_visual: bool
    misconception_types: tuple[str, ...]


# The ratio is only a candidate-review signal, not a blanket method for
# inventing +/- N numerical distractors, or proof they are false.
POLICIES = {
    "matematika": SubjectQualityPolicy("matematika", Decimal("0.25"), 1.6, True, True,
        ("sign", "wrong_operation", "formula", "substitution", "domain")),
    "ona-tili": SubjectQualityPolicy("ona-tili", None, 1.5, True, False,
        ("imlo", "qoshimcha", "soz_turkumi", "sintaksis", "tinish")),
    "adabiyot": SubjectQualityPolicy("adabiyot", None, 1.55, True, False,
        ("asar", "qahramon", "janr", "badiiy_vosita", "matn_talqini")),
    "ingliz-tili": SubjectQualityPolicy("ingliz-tili", None, 1.5, True, False,
        ("tense", "agreement", "preposition", "collocation", "inference")),
    "rus-tili": SubjectQualityPolicy("rus-tili", None, 1.5, True, False,
        ("padezh", "spryazhenie", "orfografiya", "punktuatsiya", "leksika")),
    "fizika": SubjectQualityPolicy("fizika", Decimal("0.25"), 1.55, True, True,
        ("unit", "inverted_formula", "missing_square", "sign", "rounding")),
    "kimyo": SubjectQualityPolicy("kimyo", Decimal("0.20"), 1.55, True, True,
        ("mole_ratio", "coefficient", "molar_mass", "dilution", "oxidation_state")),
    "biologiya": SubjectQualityPolicy("biologiya", Decimal("0.30"), 1.55, True, True,
        ("inheritance", "organelle", "cell_cycle", "classification", "experiment")),
    "geografiya": SubjectQualityPolicy("geografiya", Decimal("0.25"), 1.55, True, True,
        ("scale", "coordinate", "time_zone", "unit", "chart")),
    "informatika": SubjectQualityPolicy("informatika", Decimal("0.25"), 1.55, True, True,
        ("off_by_one", "operator_precedence", "binary_base", "type", "algorithm_trace")),
}

# Independent discipline policies for subjects not yet visible in the mobile catalogue.
# Policies are audit rules, not proof that 20 generation algorithms exist.
_ADDITIONAL_POLICIES = {
    "fransuz-tili": (None, 1.5, False, ("accord", "genre", "temps", "preposition", "register")),
    "nemis-tili": (None, 1.5, False, ("kasus", "genus", "wortstellung", "konjugation", "artikel")),
    "ozbek-tili": (None, 1.5, False, ("imlo", "kelishik", "zamon", "gap_bolagi", "tinish")),
    "astronomiya": (Decimal("0.25"), 1.6, True, ("orbital_period", "coordinates", "scale", "units")),
    "tabiatshunoslik": (Decimal("0.25"), 1.55, True, ("classification", "process", "cause", "measurement")),
    "tabiiy-fanlar": (Decimal("0.25"), 1.55, True, ("experiment", "unit", "process", "graph")),
    "dunyo-dinlari-tarixi": (None, 1.6, False, ("source", "era", "tradition", "region")),
    "huquq": (None, 1.55, False, ("exception", "authority", "legal_scope", "rights")),
    "manaviyat-asoslari": (None, 1.55, False, ("values", "ethical_reasoning", "case", "context")),
    "milliy-istiqlol-goyasi": (None, 1.55, False, ("principle", "document", "chronology", "cause")),
    "odobnoma": (None, 1.55, False, ("etiquette", "context", "consequence", "empathy")),
    "tarbiya": (None, 1.55, False, ("responsibility", "choice", "context", "consequence")),
    "vatan-tuygusi": (None, 1.55, False, ("region", "heritage", "symbol", "source")),
    "chaqiruv-tayyorgarligi": (Decimal("0.25"), 1.55, True, ("safety", "procedure", "orientation", "first_aid")),
    "chizmachilik": (Decimal("0.25"), 1.55, True, ("projection", "dimension", "scale", "view")),
    "jismoniy-tarbiya": (Decimal("0.25"), 1.55, False, ("safety", "rule", "physiology", "technique")),
    "musiqa": (Decimal("0.25"), 1.55, True, ("notation", "rhythm", "interval", "form")),
    "tasviriy-sanat": (None, 1.55, True, ("composition", "perspective", "color", "technique")),
    "texnologiya": (Decimal("0.25"), 1.55, True, ("measurement", "material", "safety", "process")),
    "iqtisod": (Decimal("0.25"), 1.55, True, ("cost", "elasticity", "percent", "opportunity_cost")),
}
for _subject, (_ratio, _length, _visual, _errors) in _ADDITIONAL_POLICIES.items():
    POLICIES[_subject] = SubjectQualityPolicy(
        _subject, _ratio, _length, True, _visual, _errors
    )
assert set(POLICIES) == set(NON_HISTORY_SUBJECTS), "Every non-History subject needs a quality policy"

_NUMERIC = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*(.*?)\s*$")
_YEAR = re.compile(r"^\s*(mil\.\s*avv\.\s*)?(\d{3,4})(?:\s*[-–]?\s*yil(?:da)?)?\s*$", re.I)
_NUMBER_UNITS = frozenset({"", "m", "km", "sm", "mm", "m²", "sm²", "m³", "sm³",
    "g", "kg", "mol", "g/mol", "l", "ml", "s", "sek", "soat", "%", "°c",
    "m/s", "m/s²", "n", "j", "w", "pa", "kpa", "v", "a", "om", "hz", "bit", "bayt"})


def _number(text: str) -> tuple[Decimal, str] | None:
    match = _NUMERIC.fullmatch(text.strip())
    if not match:
        return None
    unit = match.group(2).strip().casefold()
    if unit not in _NUMBER_UNITS:
        return None
    try:
        return Decimal(match.group(1).replace(",", ".")), unit
    except InvalidOperation:
        return None


def audit_subject_item(row: dict[str, Any]) -> list[str]:
    """Return mechanical review failures; do not certify correctness."""
    subject = str(row.get("subject") or "")
    if subject not in POLICIES:
        return ["unsupported_or_history_subject"]
    policy = POLICIES[subject]
    issues: list[str] = []
    options = row.get("options") or []
    if len(options) != 4 or any(not str(v).strip() for v in options):
        return ["exactly_four_nonempty_options_required"]
    options = [str(v).strip() for v in options]
    correct = row.get("answer_index")
    if type(correct) is not int or correct not in range(4):
        return ["invalid_answer_index"]
    if len({re.sub(r"\s+", " ", v).casefold() for v in options}) != 4:
        issues.append("duplicate_options")
    source = row.get("evidence") or {}
    if not source.get("book") or not isinstance(source.get("page"), int) or source["page"] < 1:
        issues.append("unverified_book_page")
    if not str(source.get("quote") or "").strip():
        issues.append("missing_source_excerpt")
    if not row.get("topic"):
        issues.append("missing_topic")
    if not row.get("algorithm"):
        issues.append("missing_algorithm_code")
    if policy.minimum_competence_code and not row.get("competency"):
        issues.append("missing_competency")
    # Source-grade-topic association must be independently audited: no
    # speculative automatic assignment from a keyword match.
    grade = row.get("grade")
    if type(grade) is not int or grade not in range(1, 12):
        issues.append("unknown_grade")
    if policy.requires_question_asset_for_visual and row.get("item_format") in {
        "image", "diagram", "graph", "map", "table"
    } and not (row.get("asset") or row.get("assets")):
        issues.append("missing_visual_asset")

    nums = [_number(v) for v in options]
    if all(x is not None for x in nums):
        units = {x[1] for x in nums}
        if len(units) != 1:
            issues.append("mixed_numeric_units")
        else:
            values = [x[0] for x in nums]
            answer = values[correct]
            if policy.numeric_nearness_ratio is not None:
                # An absolute floor of one prevents zero answers from requiring
                # impossible distance=0; scale is unit/domain dependent.
                scale = max(abs(answer), Decimal("1"))
                if any(abs(v - answer) > scale * policy.numeric_nearness_ratio
                       for i, v in enumerate(values) if i != correct):
                    issues.append("numeric_distractors_require_subject_review")
            decimals = [len(v.split(".", 1)[1]) if "." in v else
                        len(v.split(",", 1)[1]) if "," in v else 0
                        for v in options]
            if max(decimals) - min(decimals) > 1:
                issues.append("numeric_precision_mismatch")
    else:
        lengths = [len(v.split()) for v in options]
        # A one-word / short phrase question is different from long prose MCQ.
        if max(lengths) >= 5 and min(lengths) and (
            max(lengths) / min(lengths) > policy.text_length_ratio
        ):
            issues.append("unbalanced_option_lengths")
        if max(map(len, options)) >= 50:
            sizes = [len(v) for v in options]
            if min(sizes) and max(sizes) / min(sizes) > policy.text_length_ratio:
                issues.append("unbalanced_option_characters")

    # Format and explanation are necessary, but only a verified domain solver
    # can prove all 3 distractors actually false.
    if not str(row.get("explanation") or "").strip():
        issues.append("missing_worked_explanation")
    return list(dict.fromkeys(issues))


def can_promote_to_verified(row: dict[str, Any]) -> bool:
    """Conservative quality gate. Cannot self-attest independent review."""
    return (
        not audit_subject_item(row)
        and bool(row.get("independent_answer_check"))
        and bool(row.get("independent_review"))
        and bool(row.get("source_topic_verified"))
        and bool(row.get("distractors_proven_wrong"))
    )
