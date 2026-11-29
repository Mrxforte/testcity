"""Per-subject capacity plan for the 3 000 000 question target.

Capacity is computed from the real content tree, not from planned numbers:

* **mavzu** (topics)  — one item per usable *sentence* of every pinned topic of
  every textbook (`itemgen.topics`), so a book's volume drives the count;
* **fakt** (facts)   — one cloze item per usable fact (`itemgen.facts`);
* **matching**       — C(pairs, 4) statement sets, capped per subject because the
  same four facts repeat across permutations;
* **native**         — registered subject-native algorithms, each measured by
  its parameter grid (formats x difficulty levels), not guessed.

Usage:
    python content/tools/capacity_plan.py
    python content/tools/capacity_plan.py --json out.json
    python content/tools/capacity_plan.py --subjects matematika,fizika
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import paths  # noqa: E402
from itemgen import facts, matching, topics  # noqa: E402
from itemgen.registry import algorithms_for, load_subject  # noqa: E402

TARGET_TOTAL = 3_000_000
GENERIC_SUFFIXES = ("-facts", "-topics", "-matching")

# Work order from docs/NON_HISTORY_SUBJECT_ROLLOUT.md, then the remaining
# content subjects alphabetically: a subject is finished before the next starts.
WORK_ORDER = (
    "matematika", "ona-tili", "adabiyot", "ingliz-tili", "rus-tili",
    "fizika", "kimyo", "biologiya", "geografiya", "informatika",
)
PER_SUBJECT_TARGET = 100_000  # bank_schedule_30.json: 30 rounds x 100 000
# History is explicitly out of scope: its 1.1M archive must not be touched.
EXCLUDED = frozenset({"tarix"})


def _native_capacity(algorithm) -> int:
    """Items one registered algorithm can reach without duplicate collapse."""
    grid = len(algorithm.params())
    formats = max(1, len(algorithm.formats))
    return max(1, grid * formats)


def _topic_capacity(subject: str) -> tuple[int, int, int]:
    """(usable topics, verified-sentence capacity, books) for the topics layer."""
    usable = topics.topics_for(subject)
    books = {topic.book for topic in usable}
    return len(usable), len(topics.usable_pairs(subject)), len(books)


def _matching_capacity(pairs: int) -> int:
    """Distinct four-fact sets; each set is a different question, so no cap."""
    if pairs < 4:
        return 0
    return math.comb(pairs, 4)


def subject_capacity(subject: str) -> dict:
    row = {
        "subject": subject,
        "books": 0,
        "topics": 0,
        "topic_sentences": 0,
        "facts": 0,
        "matching_pairs": 0,
        "native_algorithms": [],
        "capacity": {"topics": 0, "facts": 0, "matching": 0, "native": 0},
        "book_volume": [],
        "safe_total": 0,
        "estimated_total": 0,
        "errors": [],
    }
    try:
        load_subject(subject)
        algorithms = algorithms_for(subject)
    except (ValueError, ImportError, OSError) as exc:
        row["errors"].append(f"cannot_load: {exc}")
        algorithms = []

    topic_count, sentence_count, books = _topic_capacity(subject)
    row["topics"] = topic_count
    row["topic_sentences"] = sentence_count
    row["books"] = books

    fact_rows = facts.facts_for(subject)
    row["facts"] = len(fact_rows)

    volumes: dict[str, dict] = {}
    for topic in topics.topics_for(subject):
        entry = volumes.setdefault(topic.book, {"book": topic.book, "grade": topic.grade,
                                                "topics": 0, "sentences": 0, "facts": 0})
        entry["topics"] += 1
    for topic, _sentence, _page in topics.usable_pairs(subject):
        volumes[topic.book]["sentences"] += 1
    for fact in fact_rows:
        entry = volumes.setdefault(fact.book, {"book": fact.book, "grade": fact.grade,
                                               "topics": 0, "sentences": 0, "facts": 0})
        entry["facts"] += 1
    row["book_volume"] = [volumes[book] for book in sorted(volumes)]

    # Matching samples four distinct statements out of facts + topic sentences,
    # deduplicated by statement text (exactly what matching.register_subject does).
    statements = {" ".join(fact.statement.lower().split()) for fact in fact_rows}
    statements |= {" ".join(sentence.lower().split())
                   for _term, sentence, _book, _page, _grade in topics.name_pairs(subject)}
    row["matching_pairs"] = len(statements)

    native = [a for a in algorithms if not a.code.endswith(GENERIC_SUFFIXES)]
    row["native_algorithms"] = [a.code for a in native]

    generic = {a.code.rsplit("-", 1)[-1] for a in algorithms}
    capacity = row["capacity"]
    capacity["topics"] = sentence_count if "topics" in generic else 0
    capacity["facts"] = row["facts"] if "facts" in generic else 0
    capacity["matching"] = (_matching_capacity(len(statements))
                            if "matching" in generic else 0)
    capacity["native"] = sum(_native_capacity(a) for a in native)
    row["safe_total"] = (capacity["topics"] + capacity["facts"] + capacity["native"])
    row["estimated_total"] = row["safe_total"] + capacity["matching"]
    return row


def ordered(rows: list[dict]) -> list[dict]:
    """Work-order first, the rest alphabetically (a subject finishes before the next)."""
    by_code = {row["subject"]: row for row in rows}
    head = [by_code[code] for code in WORK_ORDER if code in by_code]
    rest = sorted((row for row in rows if row["subject"] not in WORK_ORDER),
                  key=lambda row: row["subject"])
    return head + rest


def allocate(rows: list[dict], target: int = TARGET_TOTAL) -> list[dict]:
    """Each subject takes one round (100 000); capacity decides whether it can."""
    remaining = target
    for row in rows:
        want = min(PER_SUBJECT_TARGET, remaining)
        take = min(row["estimated_total"], want)
        row["allocation"] = take
        row["shortfall"] = want - take
        remaining -= take
    return rows


def plan_rows(subjects: list[str]) -> list[dict]:
    return [subject_capacity(subject) for subject in subjects]


def render(rows: list[dict]) -> str:
    lines = [
        f"{'fan':26}{'kitob':>6}{'mavzu':>7}{'gap':>7}{'fakt':>7}"
        f"{'native':>7}{'real':>10}{'kombin':>14}{'reja':>9}{'yetishmaydi':>13}",
        "-" * 105,
    ]
    for row in rows:
        lines.append(
            f"{row['subject']:26}{row['books']:6}{row['topics']:7}"
            f"{row['topic_sentences']:7}{row['facts']:7}"
            f"{len(row['native_algorithms']):7}{row['safe_total']:10}"
            f"{row['capacity']['matching']:14}{row.get('allocation', 0):9}"
            f"{row.get('shortfall', 0):13}"
        )
    total = sum(row["estimated_total"] for row in rows)
    safe = sum(row["safe_total"] for row in rows)
    alloc = sum(row.get("allocation", 0) for row in rows)
    short = sum(row.get("shortfall", 0) for row in rows)
    lines.append("-" * 105)
    lines.append(f"{'JAMI':26}{'':6}{'':7}{'':7}{'':7}{'':7}{safe:10}{total:14}"
                 f"{alloc:9}{short:13}")
    lines.append(f"target: {TARGET_TOTAL}  |  real (mavzu+fakt+native): {safe}"
                 f"  |  kombinatorik (matching): {total - safe}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subjects", default="", help="comma separated subject codes")
    parser.add_argument("--json", default="", help="write the full plan to this file")
    args = parser.parse_args(argv)

    selected = [code.strip() for code in args.subjects.split(",") if code.strip()]
    subjects = selected or [code for code in paths.subject_codes(ROOT)
                            if code not in EXCLUDED]
    rows = allocate(ordered(plan_rows(subjects)))
    print(render(rows))
    if args.json:
        Path(args.json).write_text(
            json.dumps({"target_total": TARGET_TOTAL, "subjects": rows},
                       ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
