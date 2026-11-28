"""`python manage.py audit_curriculum --exclude tarix`

Read-only audit of the structured curriculum: per subject how many books are ready,
how many topics and facts exist. Feeds §20-A of the master prompt.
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

PROTECTED = {"tarix"}


def subject_audit(subject_dir: Path) -> dict:
    index = jsonio.load_json(subject_dir / "structure" / "index.json", {}) or {}
    books = index.get("books") or []
    topics = facts = 0
    for book_dir in (subject_dir / "books").glob("*"):
        payload = jsonio.load_json(book_dir / "source" / "topics.json", [])
        if isinstance(payload, list):
            topics += sum(1 for entry in payload if str(entry.get("title", "")).strip())
        fact_dir = book_dir / "facts"
        if fact_dir.exists():
            for path in fact_dir.glob("*.json"):
                data = jsonio.load_json(path, {}) or {}
                rows = data.get("items") if isinstance(data, dict) else data
                if isinstance(rows, list):
                    facts += len(rows)
    return {"books": len(books), "ready_books": sum(1 for book in books if book.get("ready")),
            "topics": topics, "facts": facts}


class Command(BaseCommand):
    help = "O'quv rejasi auditi (kitob/mavzu/fakt) — tarix chiqariladi."

    def add_arguments(self, parser):
        parser.add_argument("--exclude", action="append", default=[])
        parser.add_argument("--subject", action="append", default=[])

    def handle(self, *args, **options):
        excluded = set(options["exclude"]) | PROTECTED
        rows = {}
        for subject_dir in sorted(CONTENT.iterdir()):
            if not subject_dir.is_dir() or not (subject_dir / "books").exists():
                continue
            if subject_dir.name in excluded:
                continue
            if options["subject"] and subject_dir.name not in options["subject"]:
                continue
            rows[subject_dir.name] = subject_audit(subject_dir)
        totals = {key: sum(row[key] for row in rows.values())
                  for key in ("books", "ready_books", "topics", "facts")}
        self.stdout.write(json.dumps({"subjects": len(rows), "totals": totals, "detail": rows},
                                     ensure_ascii=False, indent=1))
