"""Generate assessment items for a subject (JSONL + report), offline and resumable.

Usage (from testcity/):
  python content/tools/generate_items.py --subject matematika --per-algorithm 20
  python content/tools/generate_items.py --subject matematika --per-algorithm 200 \
      --out content/matematika/generated --resume
  python content/tools/generate_items.py --list

`--resume` loads already written items into the duplicate filter, so a restarted
batch continues instead of repeating itself.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import paths  # noqa: E402
from itemgen import dedupe, runner  # noqa: E402
from itemgen.budget import DEFAULT_LOW_CAP, GradeBudget  # noqa: E402
from itemgen.registry import all_algorithms, load_all, load_subject, planned_for  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate assessment items")
    parser.add_argument("--subject", default="", help="subject code, e.g. matematika")
    parser.add_argument("--per-algorithm", type=int, default=20)
    parser.add_argument("--seed", default="testcity")
    parser.add_argument("--out", default="", help="default: content/<fan>/generated")
    parser.add_argument("--resume", action="store_true",
                        help="skip items already present in out/items.jsonl")
    parser.add_argument("--list", action="store_true", help="show the algorithm catalog")
    parser.add_argument("--low-grade-cap", type=int, default=DEFAULT_LOW_CAP,
                        help="1-4 sinflar uchun bir sinfga nechta savol (default 10)")
    parser.add_argument("--no-grade-budget", action="store_true",
                        help="yuklama byudjetini o'chirish (1-4 sinf cheklovisiz)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.list:
        load_all()
        for subject, entries in all_algorithms().items():
            print(f"== {subject}: {len(entries)} algoritm")
            for entry in entries:
                print(f"   {entry.code}  {entry.name:38s} {entry.difficulty}")
            for name in planned_for(subject):
                print(f"   (reja) {name}")
        return 0
    if not args.subject:
        parser.error("--subject yoki --list kerak")

    load_subject(args.subject)
    out_dir = Path(args.out) if args.out else paths.CONTENT / args.subject / "generated"
    existing = dedupe.DuplicateFilter()
    if args.resume:
        loaded = existing.load_jsonl(out_dir / "items.jsonl")
        if not args.quiet:
            print(f"resume: {loaded} ta mavjud savol filtrga yuklandi")

    items, report = runner.generate_items(
        args.subject, args.per_algorithm, args.seed, existing=existing,
        budget=GradeBudget(low_cap=args.low_grade_cap, enabled=not args.no_grade_budget))
    paths_out = runner.write_items(items, report, out_dir, resume=args.resume)
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=1))
    if not args.quiet:
        print(f"yozildi: {paths_out['items']} ({len(items)} savol), "
              f"namuna: {paths_out['sample']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
