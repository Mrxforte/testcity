"""`python manage.py audit_algorithms --all`

Which generation algorithms exist per subject, whether each has an independent
validator, and the item capacity each one actually produced. This is §20-B.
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

from itemgen import registry  # noqa: E402

PROTECTED = {"tarix"}


class Command(BaseCommand):
    help = "Algoritm katalogi auditi: fan, kod, validator, samaradorlik."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--subject", action="append", default=[])

    def handle(self, *args, **options):
        names = options["subject"] or sorted(
            path.name for path in CONTENT.iterdir()
            if path.is_dir() and (path / "books").exists() and path.name not in PROTECTED)
        report = {}
        for subject in names:
            if subject in PROTECTED:
                continue
            try:
                registry.load_subject(subject)
            except ValueError as exc:
                report[subject] = {"error": str(exc)}
                continue
            entries = [{"code": entry.code, "name": entry.name,
                        "validator": entry.validator is not None,
                        "params": len(list(entry.params()))}
                       for entry in registry.algorithms_for(subject)]
            report[subject] = {"algorithms": len(entries),
                               "with_validator": sum(1 for row in entries if row["validator"]),
                               "detail": entries}
        totals = {"subjects": len(report),
                  "algorithms": sum(row.get("algorithms", 0) for row in report.values()),
                  "with_validator": sum(row.get("with_validator", 0) for row in report.values())}
        self.stdout.write(json.dumps({"totals": totals, "detail": report},
                                     ensure_ascii=False, indent=1))
