"""Post-import read-only audit for the 11 TarixUstoz textbook banks.

python manage.py audit_tarixustoz_import
python manage.py audit_tarixustoz_import --sample 200
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q

from api.models import Question

MANIFEST = Path(__file__).resolve().parents[3] / "content" / "tarix" / "banks" / "manifest.json"


class Command(BaseCommand):
    help = "Read-only counts and sample integrity checks for imported History questions."

    def add_arguments(self, parser):
        parser.add_argument("--sample", type=int, default=100,
                            help="Number of first questions per book to check structurally")
        parser.add_argument("--strict", action="store_true",
                            help="Fail if any per-book total or sample checks do not match")

    def handle(self, *args, **options):
        entries = json.loads(MANIFEST.read_text(encoding="utf-8")).get("books", [])
        if not entries:
            raise CommandError("History bank manifest is empty")
        results = []
        issues = False
        for entry in entries:
            qs = Question.objects.filter(
                grade=int(entry["grade"]), subject=entry["subject"]
            )
            total = qs.count()
            expected = int(entry["count"])
            missing_topics = qs.filter(topic__isnull=True).count()
            verified = qs.filter(verification_status="VERIFIED").count()
            invalid = 0
            for q in qs.order_by("id")[:max(0, options["sample"])]:
                options_list = [q.option_a, q.option_b, q.option_c, q.option_d]
                normalized = [str(option or "").strip().casefold() for option in options_list]
                if (not (q.text or "").strip()
                    or any(not item for item in normalized)
                    or len(set(normalized)) != 4
                    or q.correct_option not in ("A", "B", "C", "D")
                    or q.topic_id is None):
                    invalid += 1
            ok = total == expected and invalid == 0 and missing_topics == 0
            issues |= not ok
            results.append({
                "book": entry["folder"], "expected": expected, "in_database": total,
                "verified_status": verified, "missing_topics": missing_topics,
                "invalid_in_sample": invalid, "matches_manifest": ok,
            })
        report = {"books": len(results), "expected_total": sum(x["expected"] for x in results),
                  "database_total": sum(x["in_database"] for x in results),
                  "details": results}
        self.stdout.write(json.dumps(report, ensure_ascii=False, indent=2))
        if issues:
            self.stderr.write("WARNING: archive totals or structural checks failed")
            if options["strict"]:
                raise CommandError("History bank audit did not pass")
        else:
            self.stdout.write(self.style.SUCCESS("History bank import count/structure audit passed"))
