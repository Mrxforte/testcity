"""Repair and gate a generated bank before it is published.

Two jobs, deliberately separate:

**Repair** — deterministic text fixes that cannot change the answer:
* `4` standing in for the apostrophe between letters (`bo4lgani`, `to4g4ri`,
  `o4lchangan`) — the dominant OCR artifact; `4` inside a formula
  (`KMnO4`, `sin8x`) is untouched because the rule needs a lowercase letter on
  both sides;
* leftover `+0` / `*1` / `-0` terms from the algebra builder (`4(x +0) +5` → `4x +5`);
* `A)` / `B)` prefixes baked into option text (the UI adds its own lettering);
* doubled spaces and `,,` / `..` run-ons.

**Gate** — reject what a student cannot read or cannot fail:
* a short, context-free arithmetic item, implausible numeric distractors
  (options spread more than `--max-ratio`), a picture reference with no picture,
  duplicate options, missing answer key, an explanation too short to teach.

Nothing is deleted: rejected rows go to `quarantine.ndjson` with the reason, so
the decision is reviewable and reversible.

    python content/tools/repair_bank.py --source round-01 --report
    python content/tools/repair_bank.py --source round-01 --apply --out content/batches/round-01/repaired
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import re
import sys
from pathlib import Path
from typing import Callable, Iterable, Iterator

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"

APOSTROPHE_IN_WORD = re.compile(r"(?<=[a-zà-ÿ])4(?=[a-zà-ÿ])")
LETTER_PREFIX = re.compile(r"^\s*([A-DА-Г])\s*[).:]\s+")
NOISE_TERM = re.compile(r"\s*([+\-])\s*0(?![.\d])|\s*\*\s*1(?![.\d])")
RUN_ON = re.compile(r",\s*,|\.\s*\.(?!\.)|;\s*;")
MULTISPACE = re.compile(r"[ \t]{2,}")
SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?])")
EMPTY_PARENS = re.compile(r"\(\s*([^()]{1,6}?)\s*\)")

LOWERCASE_DIGIT = re.compile(r"(?<=[a-zà-ÿ])[0-9](?=[a-zà-ÿ])")
IMAGE_REF = re.compile(r"(?i)\b(rasm|rasmda|rasmga|chizma|sxema|diagramma|grafik|xarita)\b")

MIN_QUESTION = 25
MIN_EXPLANATION = 40
MAX_NUMERIC_RATIO = 6.0
IN_SCOPE_GRADES = (5, 6, 7, 8, 9, 10, 11)

SOURCES: dict[str, str] = {
    "round-01": "batches/round-01/candidates/unit-*.jsonl",
    "generated": "*/generated/items.jsonl",
    "kitob-quiz": "*/books/*/knowledge/quiz_items.jsonl",
}
SKIP_SUBJECTS = {"tarix"}


def repair_text(text: str) -> str:
    if not text:
        return text
    fixed = APOSTROPHE_IN_WORD.sub("'", text)
    fixed = NOISE_TERM.sub("", fixed)
    fixed = EMPTY_PARENS.sub(r"(\1)", fixed)
    fixed = re.sub(r"(?<=\d)\(([a-zà-ÿ])\)", r"\1", fixed)  # 4(x) -> 4x
    fixed = re.sub(r"(?<![\d.,])1(?=[a-zA-Z²³])", "", fixed)  # 1x² -> x²
    fixed = RUN_ON.sub(lambda m: m.group(0)[0], fixed)
    fixed = MULTISPACE.sub(" ", fixed)
    fixed = SPACE_BEFORE_PUNCT.sub(r"\1", fixed)
    fixed = re.sub(r"\(\s+", "(", fixed)
    fixed = re.sub(r"\s+\)", ")", fixed)
    return fixed.strip()


def repair_option(option: str) -> str:
    return repair_text(LETTER_PREFIX.sub("", str(option)))


def options_of(row: dict) -> tuple[list[str], int | None]:
    options = [str(value) for value in row.get("options") or []]
    index = row.get("answer_index")
    if index is None:
        letter = str(row.get("correct_option") or "")
        index = "ABCD".find(letter) if letter in "ABCD" else None
    return options, index


def numeric(values: Iterable[str]) -> list[float]:
    found: list[float] = []
    for value in values:
        try:
            found.append(abs(float(str(value).replace(",", "."))))
        except (TypeError, ValueError):
            continue
    return found


def implausible_numeric(options: list[str], index: int | None) -> bool:
    """A size giveaway: `3` next to `300` lets a pupil answer without solving.

    Only positive option sets are judged — `x = -11` beside `-1` is a normal
    algebra item, and magnitude says nothing about plausibility there.
    """
    if index is None or len(options) != 4:
        return False
    values = numeric(options)
    if len(values) != 4 or min(values) <= 0:
        return False
    return max(values) / min(values) > MAX_NUMERIC_RATIO


def _as_number(text: str) -> float | None:
    try:
        return float(str(text).replace(" ", "").replace(",", "."))
    except (TypeError, ValueError):
        return None


def _format_like(sample: str, value: float) -> str:
    """Print `value` the way `sample` is printed (integer stays integer)."""
    sample = str(sample).strip()
    if "," in sample:
        places = len(sample.split(",", 1)[1])
        return f"{value:.{places}f}".replace(".", ",")
    if "." in sample:
        places = len(sample.split(".", 1)[1])
        return f"{value:.{places}f}"
    return str(int(round(value)))


def rebuild_distractors(options: list[str], index: int,
                        seed_text: str) -> tuple[list[str], int] | None:
    """Replace implausible numeric options with near-misses around the answer.

    The correct option and its text never change; only the three wrong options
    are rewritten, and they are re-shuffled so the answer position stays
    unpredictable. Returns `None` when the item is not a four-number item or no
    plausible set can be built — the caller then quarantines it.
    """
    if index is None or not 0 <= index < len(options):
        return None
    answer_text = options[index].strip()
    answer = _as_number(answer_text)
    if answer is None or answer <= 0:
        return None
    if any(_as_number(option) is None for option in options):
        return None

    candidates: list[str] = []
    for raw in (answer * 2, answer / 2, answer + 1, answer - 1, answer + 2,
                answer - 2, answer + 10, answer - 10, answer * 3, answer / 3,
                answer + 5, answer - 5, answer * 1.5, answer * 0.75):
        if raw is None or raw <= 0:
            continue
        if not answer / 5 <= raw <= answer * 5:
            continue
        if abs(raw - answer) <= answer * 0.02:
            continue
        text = _format_like(answer_text, raw)
        if text in candidates or text == answer_text:
            continue
        candidates.append(text)

    rng = random.Random(hash(seed_text) & 0xFFFFFFFF)
    rng.shuffle(candidates)
    picked: list[str] = []
    values = [answer]
    for text in candidates:
        value = _as_number(text) or 0
        trial = values + [value]
        if min(trial) > 0 and max(trial) / min(trial) > MAX_NUMERIC_RATIO:
            continue
        picked.append(text)
        values.append(value)
        if len(picked) == 3:
            break
    if len(picked) < 3:
        return None

    rebuilt = [answer_text] + picked
    rng.shuffle(rebuilt)
    return rebuilt, rebuilt.index(answer_text)


def _retag(row: dict) -> None:
    """The old `d1..dN` misconception tags describe options that no longer exist."""
    tags = [str(tag) for tag in row.get("tags") or [] if not re.fullmatch(r"d\d+=.*", str(tag))]
    tags = [tag for tag in tags if not tag.startswith("distractor_source=")]
    tags.append("distractor_source=rebuilt_near_miss")
    row["tags"] = tags
    options, index = options_of(row)
    row["distractor_analysis"] = {
        option: "javobga yaqin, lekin noto'g'ri qiymat (qayta yasalgan variant)"
        for position, option in enumerate(options) if position != index
    }


def normalize_row(row: dict) -> dict:
    """Bring every source shape onto the publish contract.

    Book quizzes store `text` + `option_a..option_d` + `correct_option`; generated
    items and batch candidates store `question` + `options` + `answer_index`.
    Publishing one schema means the importer, the filters and the app all see the
    same fields.
    """
    fixed = dict(row)
    if not fixed.get("question") and isinstance(fixed.get("text"), str):
        fixed["question"] = fixed["text"]
    if not isinstance(fixed.get("options"), list) or not fixed["options"]:
        letters = ("option_a", "option_b", "option_c", "option_d")
        if all(isinstance(fixed.get(key), str) for key in letters):
            fixed["options"] = [fixed[key] for key in letters]
            if fixed.get("answer_index") is None:
                letter = str(fixed.get("correct_option") or "")
                fixed["answer_index"] = "ABCD".find(letter) if letter in "ABCD" else None
            for key in letters:
                fixed.pop(key, None)
    if isinstance(fixed.get("subject"), str):
        fixed["subject"] = fixed["subject"].strip().lower()
    return fixed


def repair_row(row: dict, *, fix_distractors: bool = True) -> tuple[dict, list[str]]:
    """Return the repaired row and the list of fields that changed."""
    changes: list[str] = []
    fixed = normalize_row(row)

    for key in ("question", "text"):
        if isinstance(fixed.get(key), str):
            before = fixed[key]
            after = repair_text(before)
            if after != before:
                fixed[key] = after
                changes.append(key)

    if isinstance(fixed.get("options"), list):
        repaired = [repair_option(option) for option in fixed["options"]]
        if repaired != fixed["options"]:
            fixed["options"] = repaired
            changes.append("options")

    for key in ("option_a", "option_b", "option_c", "option_d"):
        if isinstance(fixed.get(key), str):
            before = fixed[key]
            after = repair_option(before)
            if after != before:
                fixed[key] = after
                changes.append(key)

    if isinstance(fixed.get("explanation"), str):
        before = fixed["explanation"]
        after = repair_text(before)
        if after != before:
            fixed["explanation"] = after
            changes.append("explanation")

    if fix_distractors and isinstance(fixed.get("options"), list) and len(fixed["options"]) == 4:
        options, index = options_of(fixed)
        if implausible_numeric(options, index):
            rebuilt = rebuild_distractors(options, index, str(fixed.get("question") or ""))
            if rebuilt:
                fixed["options"], fixed["answer_index"] = rebuilt
                fixed["distractor_source"] = "rebuilt_near_miss"
                _retag(fixed)
                changes.append("distractors")

    return fixed, changes


SUBTRACT_SYMBOL = re.compile(r"(?P<a>\d+)\s*[-−]\s*(?P<b>\d+)")
SUBTRACT_WORDS = re.compile(r"(?P<a>\d+)\s*(?:dan|ga)\s*(?P<b>\d+)\s*ni\s*"
                            r"(?:olib tashlang|ayirsak|ayiring|ayiramiz|ayirish)")


def impossible_subtraction(question: str) -> bool:
    """`25 - 72` or `25 dan 72 ni ayirsak` — subtracting a bigger number."""
    for pattern in (SUBTRACT_SYMBOL, SUBTRACT_WORDS):
        for match in pattern.finditer(question):
            if int(match.group("b")) > int(match.group("a")):
                return True
    return False


def gate_row(row: dict, *, allow_image_ref: bool = False,
             grades: tuple[int, ...] = IN_SCOPE_GRADES) -> list[str]:
    """Reasons this row must not be published (empty list = it may)."""
    reasons: list[str] = []
    question = str(row.get("question") or row.get("text") or "").strip()
    options, index = options_of(row)
    explanation = str(row.get("explanation") or "").strip()

    if not question:
        return ["empty_question"]
    grade = row.get("grade")
    if grades and isinstance(grade, int) and grade not in grades:
        # A grade-2 drill is not a defect — it simply belongs to another track.
        return ["grade_out_of_scope"]
    if len(question) < MIN_QUESTION:
        reasons.append("too_short")
    if LOWERCASE_DIGIT.search(question):
        reasons.append("unreadable_text")
    if any(LOWERCASE_DIGIT.search(option) for option in options):
        reasons.append("unreadable_option")
    if IMAGE_REF.search(question) and not allow_image_ref and not row.get("image_path"):
        reasons.append("needs_image")
    if len(options) != 4:
        reasons.append("option_count")
    if len({option.strip().casefold() for option in options}) < len(options):
        reasons.append("duplicate_options")
    if index is None or not 0 <= index < 4:
        reasons.append("answer_key")
    if impossible_subtraction(question):
        # "25 - 72 ni hisoblang": the subtrahend is larger, so the printed task
        # has no answer a pupil is taught to give.
        reasons.append("impossible_subtraction")
    if implausible_numeric(options, index):
        reasons.append("implausible_distractors")
    answer_value = _as_number(options[index]) if index is not None and 0 <= index < 4 else None
    if answer_value is not None and answer_value == 0:
        # "1 kg / 11300 kg/m3" rounded to an integer became 0 — the value was lost.
        reasons.append("zero_answer")
    if not explanation:
        reasons.append("no_explanation")
    elif len(explanation) < MIN_EXPLANATION:
        reasons.append("short_explanation")
    return reasons


def iter_source_files(source: str) -> list[Path]:
    files = sorted(CONTENT.glob(SOURCES[source]))
    return [path for path in files if not (set(path.parts) & SKIP_SUBJECTS)]


def iter_rows(files: Iterable[Path]) -> Iterator[dict]:
    for path in files:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    yield row


def run(source: str, *, out: Path | None, apply: bool,
        allow_image_ref: bool = False, fix_distractors: bool = True,
        grades: tuple[int, ...] = IN_SCOPE_GRADES) -> dict:
    files = iter_source_files(source)
    stats = {"source": source, "files": len(files), "rows": 0, "repaired": 0,
             "published": 0, "quarantined": 0, "reasons": {}, "repair_fields": {}}
    out_map: dict[Path, list[dict]] = {}
    quarantine: list[dict] = []

    for path in files:
        key = source
        if source == "round-01":
            bucket = out_map.setdefault(Path(path.name), [])
        elif source == "generated":
            bucket = out_map.setdefault(Path(*path.parts[-3:]), [])
        else:
            bucket = out_map.setdefault(Path(*path.parts[-4:]), [])

        for row in iter_rows([path]):
            stats["rows"] += 1
            fixed, changes = repair_row(row, fix_distractors=fix_distractors)
            if changes:
                stats["repaired"] += 1
                for field in changes:
                    stats["repair_fields"][field] = stats["repair_fields"].get(field, 0) + 1
            reasons = gate_row(fixed, allow_image_ref=allow_image_ref, grades=grades)
            if reasons:
                stats["quarantined"] += 1
                for reason in reasons:
                    stats["reasons"][reason] = stats["reasons"].get(reason, 0) + 1
                if apply:
                    quarantine.append({**fixed, "_reasons": reasons,
                                       "_source_file": str(path.relative_to(CONTENT))})
                continue
            stats["published"] += 1
            bucket.append(fixed)
        _ = key

    if apply:
        base = Path(out) if out else CONTENT / "batches" / "round-01" / f"repaired-{source}"
        base.mkdir(parents=True, exist_ok=True)
        for relative, rows in out_map.items():
            target = base / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("w", encoding="utf-8") as handle:
                for row in rows:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        with (base / "quarantine.ndjson").open("w", encoding="utf-8") as handle:
            for row in quarantine:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        stats["out_dir"] = str(base)
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bankni tozalash va sifat darvozasi")
    parser.add_argument("--source", choices=sorted(SOURCES) + ["all"], default="all")
    parser.add_argument("--out", default="", help="Chiqish papkasi (--apply bilan)")
    parser.add_argument("--apply", action="store_true", help="Fayllarni yozish (default: hisobot)")
    parser.add_argument("--allow-image-ref", action="store_true",
                        help="'rasmda' degan savollarni rad etmaslik (rasm bor deb hisoblash)")
    parser.add_argument("--no-fix-distractors", action="store_true",
                        help="Variantlarni qayta yasashni o'chirish (faqat rad etish)")
    parser.add_argument("--grades", default="5,6,7,8,9,10,11",
                        help="Qabul qilinadigan sinflar (bo'sh = filtrsiz)")
    parser.add_argument("--json", default="", help="Hisobotni JSON faylga yozish")
    args = parser.parse_args(argv)

    sources = sorted(SOURCES) if args.source == "all" else [args.source]
    grades = tuple(int(part) for part in args.grades.split(",") if part.strip())
    report = {}
    for source in sources:
        stats = run(source, out=Path(args.out) if args.out else None,
                    apply=args.apply, allow_image_ref=args.allow_image_ref,
                    fix_distractors=not args.no_fix_distractors, grades=grades)
        report[source] = stats
        total = max(1, stats["rows"])
        print(f"===== {source} =====")
        print(f"  qator: {stats['rows']}  tuzatilgan: {stats['repaired']} "
              f"({100*stats['repaired']/total:.1f}%)  qabul: {stats['published']}  "
              f"karantin: {stats['quarantined']} ({100*stats['quarantined']/total:.1f}%)")
        if stats["repair_fields"]:
            print("  tuzatilgan maydonlar:",
                  ", ".join(f"{k}={v}" for k, v in sorted(stats["repair_fields"].items())))
        for reason, count in sorted(stats["reasons"].items(), key=lambda kv: -kv[1]):
            print(f"    rad: {reason:24s} {count:7d}")
        if stats.get("out_dir"):
            print(f"  chiqish: {stats['out_dir']}")
        print()
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
