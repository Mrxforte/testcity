"""`python manage.py generate_questions --mode minimal --exclude tarix --resume`

The single entry point required by the master prompt (section 19): it generates the
eligible subjects' banks at the requested mode, resumes from what exists, never
touches `tarix`, and reports **accepted** (validated, deduplicated) counts per
subject — not attempts.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

CONTENT = Path(__file__).resolve().parents[3] / "content"
TOOLS = CONTENT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import dedupe, mode as mode_policy, runner  # noqa: E402

PROTECTED = {"tarix"}


def eligible_subjects() -> list[str]:
    """Every content subject with books, except the protected history bank."""
    return sorted(path.name for path in CONTENT.iterdir()
                  if path.is_dir() and (path / "books").exists() and path.name not in PROTECTED)


def topics_for(subject: str) -> int:
    total = 0
    for book_dir in (CONTENT / subject / "books").glob("*"):
        payload = book_dir / "source" / "topics.json"
        if not payload.exists():
            continue
        try:
            data = json.loads(payload.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, list):
            total += sum(1 for entry in data if str(entry.get("title", "")).strip())
    return total


class Command(BaseCommand):
    help = "Rejim bo'yicha savollar generatsiyasi (tarixga tegmaydi)."

    def add_arguments(self, parser):
        parser.add_argument("--mode", default="minimal",
                            choices=list(mode_policy.TARGETS), help="minimal/medium/maximum")
        parser.add_argument("--exclude", action="append", default=[], help="chiqarib tashlanadigan fan")
        parser.add_argument("--subject", action="append", default=[], help="faqat shu fan(lar)")
        parser.add_argument("--max-per-algorithm", type=int, default=0,
                            help="0 = rejim hisobidan (target / mavzular)")
        parser.add_argument("--resume", action="store_true", help="mavjud bankni davom ettirish")
        parser.add_argument("--dry-run", action="store_true", help="yozmasdan hisobot")

    def handle(self, *args, **options):
        excluded = set(options["exclude"]) | PROTECTED
        subjects = [name for name in (options["subject"] or eligible_subjects())
                    if name not in excluded and name != "tarix"]
        if not subjects:
            raise CommandError("fanlar topilmadi")
        # Depth is derived from the WHOLE eligible curriculum, not from the subset,
        # otherwise a single subject would absorb the entire mode target.
        all_topics = {name: topics_for(name) for name in eligible_subjects()
                      if name not in excluded}
        planned = mode_policy.plan(all_topics, options["mode"])
        topics = {name: all_topics.get(name, 0) for name in subjects}
        per_algorithm = options["max_per_algorithm"] or max(1, planned["per_topic"])

        summary = {"mode": planned["mode"], "per_algorithm": per_algorithm,
                   "per_topic_target": planned["per_topic"], "subjects": {}}
        accepted = 0
        for subject in subjects:
            out_dir = CONTENT / subject / "generated"
            existing = dedupe.DuplicateFilter()
            if options["resume"]:
                existing.load_jsonl(out_dir / "items.jsonl")
            if options["dry_run"]:
                summary["subjects"][subject] = {"planned_per_algorithm": per_algorithm,
                                                "topics": topics[subject]}
                continue
            items, report = runner.generate_items(subject, per_algorithm, "testcity",
                                                  existing=existing)
            runner.write_items(items, report, out_dir)
            accepted += len(items)
            summary["subjects"][subject] = {"accepted": len(items),
                                            "rejected": report.rejected_contract,
                                            "duplicates": report.rejected_duplicate,
                                            "per_grade": {str(k): v for k, v in report.per_grade.items()}}
        summary["accepted_total"] = accepted
        summary["target_total"] = planned["target_total"]
        self.stdout.write(json.dumps(summary, ensure_ascii=False, indent=1))
