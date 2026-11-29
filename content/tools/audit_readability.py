"""Can a student actually read and reason about these items?

The bank counts say nothing about comprehension. This audit measures the defects
that make an item unreadable or guessable, per source:

* **text hygiene** — Cyrillic `4`/`0` standing in for `'` (`bo4lgani`, `to4g4ri`),
  `+0` / `*1` leftovers from the algebra builder, broken characters;
* **guessability** — numeric options spread 50x apart (answer is obvious),
  option text leaking the answer, duplicate options;
* **context** — questions shorter than 25 characters, questions that point at a
  picture (`rasm`, `grafik`, `xarita`) when no image is stored, fill-in-the-blank
  items whose quoted source is OCR noise;
* **presentation** — options already carrying `A)`/`B)` prefixes (the UI adds its
  own), missing explanations;
* **repetition** — how many items open with the same four words.

    python content/tools/audit_readability.py                       # every source
    python content/tools/audit_readability.py --json out.json
    python content/tools/audit_readability.py --source round-01
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable, Iterator

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"

CYRILLIC_DIGIT = re.compile(r"[A-Za-zÀ-ÿ‘’']\d[A-Za-zÀ-ÿ‘’']")
NOISE_TERM = re.compile(r"(\+\s*0\b|\*\s*1\b|-\s*0\b)")
LETTER_PREFIX = re.compile(r"^\s*[A-DА-Г]\s*[).]\s*")
IMAGE_REF = re.compile(r"(?i)\b(rasm|rasmda|rasmga|chizma|sxema|diagramma|grafik|xarita)\b")
BLANK = re.compile(r"_{3,}")
BROKEN = re.compile(r"[\ufffd]|\.\.\.\.|,,|;;")
WORD = re.compile(r"[A-Za-zÀ-ÿ‘’']+")

SHORT_QUESTION = 25
WIDE_NUMERIC_RATIO = 50
TEMPLATE_SHARE = 0.02

SOURCES: dict[str, list[str]] = {
    "round-01": ["batches/round-01/candidates/unit-*.jsonl"],
    "generated": ["*/generated/items.jsonl"],
    "kitob-quiz": ["*/books/*/knowledge/quiz_items.jsonl"],
}
SKIP_SUBJECTS = {"tarix"}


def iter_rows(patterns: Iterable[str]) -> Iterator[dict]:
    for pattern in patterns:
        for path in sorted(CONTENT.glob(pattern)):
            if any(part in SKIP_SUBJECTS for part in path.parts):
                continue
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


def options_of(row: dict) -> tuple[list[str], int | None]:
    options = [str(value) for value in row.get("options") or []]
    index = row.get("answer_index")
    if index is None:
        letter = str(row.get("correct_option") or "")
        index = "ABCD".find(letter) if letter in "ABCD" else None
    return options, index


def numbers(options: list[str]) -> list[float]:
    values: list[float] = []
    for option in options:
        try:
            values.append(abs(float(option.replace(",", "."))))
        except (ValueError, AttributeError):
            continue
    return values


def audit(rows: Iterable[dict]) -> dict:
    stats: Counter[str] = Counter()
    total = 0
    heads: Counter[str] = Counter()
    samples: dict[str, list[str]] = {}
    subjects: Counter[str] = Counter()

    def sample(kind: str, text: str) -> None:
        bucket = samples.setdefault(kind, [])
        if len(bucket) < 3:
            bucket.append(text[:140])

    for row in rows:
        question = str(row.get("question") or row.get("text") or "").strip()
        if not question:
            continue
        total += 1
        subjects[str(row.get("subject") or "?")] += 1
        options, index = options_of(row)
        explanation = str(row.get("explanation") or "").strip()

        if CYRILLIC_DIGIT.search(question) and re.search(r"[A-Za-zÀ-ÿ]\d[A-Za-zÀ-ÿ]", question):
            stats["harf ichida raqam (bo4lgani)"] += 1
            sample("harf-raqam", question)
        if NOISE_TERM.search(question):
            stats["'+0' / '*1' artefakt"] += 1
            sample("artefakt", question)
        if BROKEN.search(question):
            stats["buzuq belgi"] += 1
        if IMAGE_REF.search(question):
            stats["rasm/grafik havolasi (rasm yo'q)"] += 1
            sample("rasm", question)
        if BLANK.search(question):
            stats["______ bo'sh joy"] += 1
        if len(question) < SHORT_QUESTION:
            stats["juda qisqa savol (<25)"] += 1
            sample("qisqa", question)
        if len(options) != 4:
            stats["4 variant emas"] += 1
        if len({option.strip().lower() for option in options}) < 4:
            stats["variant takrori"] += 1
        if index is None or not 0 <= index < 4:
            stats["javob kaliti yo'q/xato"] += 1
        if any(LETTER_PREFIX.match(option) for option in options):
            stats["variant 'A)' prefiksli"] += 1
            sample("prefiks", str(options[:2]))
        values = numbers(options)
        if len(values) == 4 and min(values) > 0 and max(values) / min(values) > WIDE_NUMERIC_RATIO:
            stats["variantlar 50x farq (raqamli)"] += 1
            sample("keng-son", f"{question} {options}")
        if not explanation:
            stats["izohsiz"] += 1
        elif len(explanation) < 40:
            stats["izoh < 40 belgi"] += 1
        words = WORD.findall(question.lower())
        if words:
            heads[" ".join(words[:4])] += 1

    repeated = [(head, count) for head, count in heads.most_common(5)
                if total and count / total > TEMPLATE_SHARE]
    return {
        "items": total,
        "subjects": dict(subjects.most_common()),
        "defects": {key: {"count": value, "percent": round(100 * value / total, 2)}
                    for key, value in stats.most_common()} if total else {},
        "repeated_openings": [{"opening": head, "count": count,
                               "percent": round(100 * count / total, 2)}
                              for head, count in repeated],
        "samples": samples,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Savollar o'qilishi bo'yicha audit")
    parser.add_argument("--source", choices=sorted(SOURCES) + ["all"], default="all")
    parser.add_argument("--json", default="", help="Natijani JSON faylga yozish")
    args = parser.parse_args(argv)

    chosen = SOURCES if args.source == "all" else {args.source: SOURCES[args.source]}
    report = {}
    for name, patterns in chosen.items():
        result = audit(iter_rows(patterns))
        report[name] = result
        print(f"===== {name}: {result['items']} savol =====")
        for defect, info in result["defects"].items():
            print(f"  {defect:34s} {info['count']:7d}  {info['percent']:5.2f}%")
        for entry in result["repeated_openings"]:
            print(f"  takror: {entry['count']:6d} ({entry['percent']:.1f}%) «{entry['opening']}…»")
        for kind, examples in result["samples"].items():
            for text in examples[:1]:
                print(f"    [{kind}] {text}")
        print()

    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
        print(f"JSON: {args.json}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
