"""Content-mode planner: how many items each subject needs at 1M / 2M / 3M.

    python content/tools/plan_modes.py                 # topic counts from the bank
    python content/tools/plan_modes.py --per-topic 10  # base depth per topic
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import jsonio, paths  # noqa: E402
from itemgen import mode as mode_policy  # noqa: E402


PROTECTED_SUBJECTS = {"tarix"}
args_include_tarix = False


def bank_topics(subjects: list[str] | None = None) -> dict[str, int]:
    """Curriculum topics per subject: one (book, topic) pair from source/topics.json."""
    counts: dict[str, int] = {}
    for subject_dir in sorted(path for path in paths.CONTENT.iterdir() if path.is_dir()):
        if subjects and subject_dir.name not in subjects:
            continue
        if subject_dir.name in PROTECTED_SUBJECTS and not args_include_tarix:
            continue
        total = 0
        for book_dir in (subject_dir / "books").glob("*") if (subject_dir / "books").exists() else []:
            payload = jsonio.load_json(book_dir / "source" / "topics.json", [])
            if isinstance(payload, list):
                total += sum(1 for entry in payload if str(entry.get("title", "")).strip())
        if total:
            counts[subject_dir.name] = total
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan 1M/2M/3M content modes")
    parser.add_argument("--subject", action="append", default=[], help="faqat shu fan(lar)")
    parser.add_argument("--per-topic", type=int, default=None,
                        help="majburiy chuqurlik (default: target / topics)")
    parser.add_argument("--out", default="")
    parser.add_argument("--include-tarix", action="store_true",
                        help="tarix o'z 1 mln banki bilan yuradi ? default'da hisobga olinmaydi")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    global args_include_tarix
    args_include_tarix = args.include_tarix
    topics = bank_topics(args.subject or None)
    payload = {"topics_by_subject": topics,
               "modes": mode_policy.compare(topics, args.per_topic)}
    if args.out:
        jsonio.write_json(Path(args.out), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
