"""`python manage.py report_question_coverage --all --exclude tarix`

Curriculum coverage of the persisted bank: items per subject and grade, topics
covered, and the gap against the active mode target. §20-D of the master prompt.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from django.core.management.base import BaseCommand

CONTENT = Path(__file__).resolve().parents[3] / "content"
TOOLS = CONTENT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio  # noqa: E402
from itemgen import mode as mode_policy  # noqa: E402

PROTECTED = {"tarix"}


class Command(BaseCommand):
    help = "Bank qamrovi: fan/sinf bo'yicha savollar va rejimga nisbatan yetishmovchilik."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--exclude", action="append", default=[])
        parser.add_argument("--mode", default="minimal", choices=list(mode_policy.TARGETS))

    def handle(self, *args, **options):
        excluded = set(options["exclude"]) | PROTECTED
        detail = {}
        accepted = 0
        for subject_dir in sorted(CONTENT.iterdir()):
            path = subject_dir / "generated" / "items.jsonl"
            if not path.exists() or subject_dir.name in excluded:
                continue
            grades: dict[str, int] = {}
            topics: set[str] = set()
            count = 0
            for payload in jsonio.read_jsonl(path):
                count += 1
                grades[str(payload.get("grade", 0))] = grades.get(str(payload.get("grade", 0)), 0) + 1
                if payload.get("topic"):
                    topics.add(str(payload["topic"]))
            accepted += count
            detail[subject_dir.name] = {"items": count, "topics": len(topics),
                                        "per_grade": dict(sorted(grades.items()))}
        target = mode_policy.TARGETS[options["mode"]]
        self.stdout.write(json.dumps({"mode": options["mode"], "target": target,
                                      "accepted": accepted, "gap": max(0, target - accepted),
                                      "subjects": len(detail), "detail": detail},
                                     ensure_ascii=False, indent=1))
