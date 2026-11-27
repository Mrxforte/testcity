"""Import generated items (`content/<subject>/generated/items.jsonl`) into the question bank.

Idempotent: every row carries a deterministic `item_key`, so re-running the
importer on the same file inserts nothing new. Batches are wrapped in a
transaction and the progress is written to `QuestionGenerationJob.checkpoint`,
which makes a 100k-item load resumable and safe to deploy against PostgreSQL.

    python manage.py import_generated_items --subject matematika --dry-run
    python manage.py import_generated_items --subject matematika --status VERIFIED
    python manage.py import_generated_items --path content/fizika/generated/items.jsonl --job 3f2a
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import Question, QuestionGenerationJob
from application.assessment.item_import import ItemImportError, plan_rows, read_jsonl

CONTENT = Path(__file__).resolve().parents[3] / "content"
PROTECTED_SUBJECTS = {"tarix"}


def subject_name_for(subject: str) -> str:
    """Display name from the content profile (`Matematika`), else the slug."""
    profile = CONTENT / subject / "profile.json"
    try:
        payload = json.loads(profile.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return subject
    return str(payload.get("name") or subject)


def items_path_for(subject: str) -> Path:
    generated = CONTENT / subject / "generated"
    for name in ("items.jsonl", "items.sample.jsonl"):
        candidate = generated / name
        if candidate.exists():
            return candidate
    raise CommandError(
        f"{generated} ichida items.jsonl topilmadi — avval "
        f"`python content/tools/generate_items.py --subject {subject}` ishlating"
    )


class Command(BaseCommand):
    help = "Generated item JSONL faylini savollar bazasiga idempotent yuklaydi."

    def add_arguments(self, parser):
        parser.add_argument("--subject", help="Content subject slug (matematika, fizika, ...)")
        parser.add_argument("--path", help="JSONL fayl yo'li (--subject o'rniga)")
        parser.add_argument("--status", default="CANDIDATE",
                            choices=[code for code, _ in Question.VERIFICATION_STATUS],
                            help="Yuklanadigan savollarning tekshiruv holati")
        parser.add_argument("--limit", type=int, default=None, help="Faqat shu qadar savol yuklash")
        parser.add_argument("--batch-size", type=int, default=1000, help="Bir tranzaksiyadagi qatorlar")
        parser.add_argument("--job", help="QuestionGenerationJob.job_id / idempotency_key — progress shu yerga yoziladi")
        parser.add_argument("--dry-run", action="store_true", help="Bazaga yozmasdan hisobot berish")
        parser.add_argument("--report", help="Hisobotni JSON faylga yozish")
        parser.add_argument("--allow-tarix", action="store_true",
                            help="Tarix fani himoyalangan: bu bayroqsiz import qilinmaydi")

    def handle(self, *args, **options):
        subject = options.get("subject")
        raw_path = options.get("path")
        if not subject and not raw_path:
            raise CommandError("--subject yoki --path kerak")
        path = Path(raw_path) if raw_path else items_path_for(subject)
        if not path.exists():
            raise CommandError(f"{path} topilmadi")

        items = read_jsonl(path)
        if not subject:
            try:
                first = next(items)
            except StopIteration as exc:
                raise CommandError(f"{path}: bo'sh fayl") from exc
            subject = str(first.get("subject") or "") or None
            items = itertools.chain([first], items)
        self._guard(subject, options["allow_tarix"])
        subject_name = subject_name_for(subject) if subject else path.parent.parent.name

        plan = plan_rows(items, subject_name=subject_name,
                         status=options["status"], limit=options["limit"])
        self.stdout.write(f"{path}: {len(plan.rows)} qator tayyor, "
                          f"{plan.rejected} rad etilgan, {plan.duplicates} takror")
        for message in plan.errors[:5]:
            self.stderr.write(f"  ! {message}")

        job = self._job(options.get("job"))
        created = 0
        if not options["dry_run"]:
            created = self._insert(plan.rows, options["batch_size"], job)
        summary = {
            "path": str(path),
            "subject": subject_name,
            "status": options["status"],
            "ready": len(plan.rows),
            "inserted": created,
            "rejected": plan.rejected,
            "duplicates_in_file": plan.duplicates,
            "dry_run": bool(options["dry_run"]),
            "job": str(job.job_id) if job else None,
        }
        self.stdout.write(json.dumps(summary, ensure_ascii=False, indent=1))
        if options.get("report"):
            Path(options["report"]).write_text(
                json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def _guard(self, subject: str | None, allow_tarix: bool) -> None:
        if subject in PROTECTED_SUBJECTS and not allow_tarix:
            raise CommandError(
                f"{subject}: tarix banki qo'lda yuritiladi (--allow-tarix bilan majburlash mumkin)")

    def _job(self, reference: str | None) -> QuestionGenerationJob | None:
        if not reference:
            return None
        job = (QuestionGenerationJob.objects.filter(idempotency_key=reference).first()
               or QuestionGenerationJob.objects.filter(job_id=reference).first())
        if job is None:
            raise CommandError(f"Job topilmadi: {reference}")
        return job

    def _insert(self, rows: list[dict], batch_size: int, job: QuestionGenerationJob | None) -> int:
        created = 0
        for start in range(0, len(rows), max(1, batch_size)):
            chunk = rows[start:start + max(1, batch_size)]
            keys = [row["item_key"] for row in chunk]
            known = set(Question.objects.filter(item_key__in=keys).values_list("item_key", flat=True))
            fresh = [row for row in chunk if row["item_key"] not in known]
            with transaction.atomic():
                Question.objects.bulk_create([Question(**row) for row in fresh],
                                             batch_size=max(1, batch_size), ignore_conflicts=True)
            created += len(fresh)
            if job is not None:
                job.checkpoint = {"imported_rows": start + len(chunk), "last_item_key": keys[-1]}
                job.imported_count += len(fresh)
                job.save(update_fields=["checkpoint", "imported_count", "updated_at"])
        if job is not None:
            job.status = "COMPLETED"
            job.progress_percentage = 100.0 if job.target_count else job.progress_percentage
            job.save(update_fields=["status", "progress_percentage", "updated_at"])
        return created


__all__ = ["Command", "ItemImportError", "items_path_for", "subject_name_for"]
