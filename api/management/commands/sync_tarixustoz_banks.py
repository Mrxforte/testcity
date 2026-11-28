"""Safely sync the bundled TarixUstoz banks into TestCity's Question table.

The 11 compressed archives already live in content/tarix/banks and contain the
same archive blobs as the source Mrxforte/TarixUstoz repository. This command
NEVER deletes questions. Existing records are detected by legacy content_hash,
and an incomplete book resumes by importing only missing rows.

Run in the TestCity backend environment, against the intended database:

    python manage.py sync_tarixustoz_banks --dry-run
    python manage.py sync_tarixustoz_banks --book 7-sinf_Jahon_tarixi
    python manage.py sync_tarixustoz_banks

The dry run validates all archive hashes/counts and reads NO database writes.
If a source archive is damaged or its count is wrong, import is blocked.
"""
from __future__ import annotations

import hashlib
import json
import lzma
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import Question


CONTENT = Path(__file__).resolve().parents[3] / "content" / "tarix"
MANIFEST = CONTENT / "banks" / "manifest.json"


def verify_archive(path: Path, entry: dict) -> int:
    """Stream the uncompressed NDJSON to verify manifest SHA256 and row count."""
    if not path.is_file():
        raise CommandError(f"Archive missing: {path}")
    expected_bytes = entry.get("archive_bytes")
    if expected_bytes is not None and path.stat().st_size != int(expected_bytes):
        raise CommandError(f"Archive byte size mismatch: {path.name}")
    digest = hashlib.sha256()
    lines = 0
    try:
        with lzma.open(path, "rb") as stream:
            for raw in stream:
                digest.update(raw)
                if raw.strip():
                    lines += 1
    except (lzma.LZMAError, EOFError, OSError) as exc:
        raise CommandError(f"Cannot decompress {path.name}: {exc}") from exc
    if digest.hexdigest() != entry["raw_sha256"]:
        raise CommandError(f"SHA256 mismatch: {path.name}")
    if lines != int(entry["count"]):
        raise CommandError(
            f"Question count mismatch in {path.name}: expected {entry['count']}, found {lines}"
        )
    return lines


class Command(BaseCommand):
    help = "Validate and non-destructively sync the 11 TarixUstoz textbook banks."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Verify archives without database writes")
        parser.add_argument("--book", default="", help="Exact book folder name from the manifest")
        parser.add_argument("--skip-archive-check", action="store_true",
                            help="Avoid full SHA256 scan; not advised in production")

    def handle(self, *args, **options):
        if not MANIFEST.is_file():
            raise CommandError(f"Missing manifest: {MANIFEST}")
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = manifest.get("books") or []
        if len(entries) != 11:
            raise CommandError(f"Expected 11 TarixUstoz banks; manifest has {len(entries)}")
        selected = [e for e in entries if not options["book"] or e["folder"] == options["book"]]
        if not selected:
            raise CommandError(f"Book not in manifest: {options['book']}")

        # Verify every selected archive before writing anything.
        total_expected = 0
        for entry in selected:
            path = CONTENT / "banks" / entry["archive"]
            topics = CONTENT / "books" / entry["folder"] / "source" / "topics.json"
            if not topics.is_file():
                raise CommandError(f"Missing textbook topic hierarchy: {topics}")
            try:
                topic_data = json.loads(topics.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                raise CommandError(f"Unreadable topics: {topics}") from exc
            if not isinstance(topic_data, list) or not topic_data:
                raise CommandError(f"Empty/invalid textbook topics: {topics}")
            if not options["skip_archive_check"]:
                verify_archive(path, entry)
            elif not path.is_file():
                raise CommandError(f"Missing archive: {path}")
            total_expected += int(entry["count"])
            self.stdout.write(
                f"VALIDATED {entry['folder']}: {entry['count']} rows; {len(topic_data)} topics"
            )

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(
                f"DRY RUN: {len(selected)} books; {total_expected} archive rows validated; no database writes"
            ))
            return

        imported_total = 0
        for entry in selected:
            grade, subject = int(entry["grade"]), entry["subject"]
            expected = int(entry["count"])
            queryset = Question.objects.filter(grade=grade, subject=subject)
            before = queryset.count()
            if before > expected:
                raise CommandError(
                    f"{entry['folder']}: existing {before} > manifest {expected}; "
                    "refusing to overwrite or delete existing questions"
                )
            if before == expected:
                # A matching count alone does not prove that these are the
                # imported bank rows: protect unrelated existing questions.
                imported = queryset.filter(
                    generation_model="TarixUstoz-FactBank"
                ).exclude(content_hash="").count()
                if imported != expected:
                    raise CommandError(
                        f"{entry['folder']}: database has {before} rows but only "
                        f"{imported} have TarixUstoz archive provenance. "
                        "Refusing to silently treat them as imported."
                    )
                self.stdout.write(f"SKIP {entry['folder']}: archive rows already present ({imported})")
                continue
            # Existing importer is idempotent by content_hash when replace=False.
            # Each book's changes are rolled back on a count mismatch.
            with transaction.atomic():
                call_command(
                    "import_jahon7_bank",
                    ndjson=str(CONTENT / "banks" / entry["archive"]),
                    topics=str(CONTENT / "books" / entry["folder"] / "source" / "topics.json"),
                    grade=grade, subject=subject, prefix=entry["prefix"], replace=False,
                    stdout=self.stdout, stderr=self.stderr,
                )
                after = queryset.count()
                if after != expected:
                    raise CommandError(
                        f"{entry['folder']}: expected {expected}, got {after}; rolled back this book"
                    )
            imported_total += after - before
            self.stdout.write(self.style.SUCCESS(
                f"SYNCED {entry['folder']}: inserted {after - before}, total {after}"
            ))

        self.stdout.write(self.style.SUCCESS(
            f"DONE: {len(selected)} books; {imported_total} newly imported; "
            f"archive target {total_expected}. Source history records were never deleted."
        ))
