"""`python manage.py verify_question_bank --all --exclude tarix`

Re-checks the **persisted** JSONL banks: contract, four distinct options, answer
index, evidence quote and the subject's independent validator. Reports accepted vs
rejected per subject; exits non-zero when anything fails.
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
from itemgen import contracts, registry  # noqa: E402

PROTECTED = {"tarix"}


def to_item(payload: dict) -> contracts.Item:
    evidence = payload.get("evidence") or {}
    return contracts.Item(
        subject=str(payload.get("subject", "")), algorithm=str(payload.get("algorithm", "")),
        grade=int(payload.get("grade") or 0), question=str(payload.get("question", "")),
        options=tuple(payload.get("options") or ()), answer_index=int(payload.get("answer_index", -1)),
        explanation=str(payload.get("explanation", "")),
        evidence=contracts.Evidence(book=str(evidence.get("book", "")),
                                    page=int(evidence.get("page") or 0),
                                    quote=str(evidence.get("quote", ""))),
        difficulty=str(payload.get("difficulty", "medium")),
        topic=str(payload.get("topic", "")), competency=str(payload.get("competency", "")),
        seed=str(payload.get("seed", "")), item_format=str(payload.get("item_format", "mcq4")),
        tags=tuple(payload.get("tags") or ()))


class Command(BaseCommand):
    help = "Bankdagi savollarni qayta tekshirish (kontrakt + mustaqil validator)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--exclude", action="append", default=[])
        parser.add_argument("--subject", action="append", default=[])
        parser.add_argument("--limit", type=int, default=0)

    def handle(self, *args, **options):
        excluded = set(options["exclude"]) | PROTECTED
        names = options["subject"] or sorted(
            path.name for path in CONTENT.iterdir()
            if path.is_dir() and (path / "generated" / "items.jsonl").exists())
        report = {}
        failed_total = 0
        for subject in names:
            if subject in excluded:
                continue
            try:
                registry.load_subject(subject)
            except ValueError as exc:
                report[subject] = {"error": str(exc)}
                continue
            entries = {entry.code: entry for entry in registry.algorithms_for(subject)}
            checked = failed = 0
            first_errors: list[str] = []
            for index, payload in enumerate(jsonio.read_jsonl(
                    CONTENT / subject / "generated" / "items.jsonl")):
                if options["limit"] and index >= options["limit"]:
                    break
                checked += 1
                try:
                    item = to_item(payload)
                    entry = entries.get(item.algorithm)
                    contracts.validate_item(item, recompute=entry.validator if entry else None)
                except (contracts.ItemError, ValueError) as exc:
                    failed += 1
                    if len(first_errors) < 5:
                        first_errors.append(str(exc))
            failed_total += failed
            report[subject] = {"checked": checked, "failed": failed, "errors": first_errors}
        self.stdout.write(json.dumps({"subjects": len(report), "failed_total": failed_total,
                                      "detail": report}, ensure_ascii=False, indent=1))
        if failed_total:
            raise SystemExit(1)
