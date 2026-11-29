"""Registry of every textbook: what was processed, what is still waiting.

The book folders are the source of truth — `source/`, `structure/`, `facts/`,
`knowledge/` — but nothing records *which* books have been through the pipeline.
This tool scans them once and writes `content/books_manifest.json`, a stable file
that grows as new books arrive:

* a book with every stage present is **PROCESSED**;
* a book missing later stages is **PARTIAL** (and says which stage is missing);
* a PDF with no book folder is **PDF_ONLY** — queued for the next run;
* an entry that disappeared from disk is kept and marked **MISSING** instead of
  being silently dropped, so a rename is visible in the diff.

`first_seen` and `processed_at` survive re-runs: they only move when the source
text actually changes (`source_sha256`), so the manifest doubles as an audit log.

    python content/tools/book_registry.py --update       # yangilash
    python content/tools/book_registry.py --report       # jadval
    python content/tools/book_registry.py --pending      # navbatdagilar
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"
MANIFEST = CONTENT / "books_manifest.json"
PUBLISHED = CONTENT / "batches" / "published"

STAGES = ("source", "topics", "structure", "facts", "knowledge")
STAGE_ORDER = {name: position for position, name in enumerate(STAGES)}
GRADE_IN_NAME = re.compile(r"(\d{1,2})\s*-?\s*sinf", re.IGNORECASE)
SKIP_SUBJECTS = {"tools", "schema", "batches", "library", "exams", "certificates"}


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def relative(path: Path) -> str:
    """Repo-relative when possible; absolute when the tree lives outside it (tests)."""
    for base in (ROOT, CONTENT.parent):
        try:
            return str(path.relative_to(base)).replace("\\", "/")
        except ValueError:
            continue
    return str(path).replace("\\", "/")


def grade_from_name(name: str) -> int:
    match = GRADE_IN_NAME.search(name)
    return int(match.group(1)) if match else 0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def count_jsonl(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8", errors="replace") as handle:
        return sum(1 for line in handle if line.strip())


def count_json_records(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        for key in ("records", "items", "facts", "data"):
            if isinstance(payload.get(key), list):
                return len(payload[key])
    return 0


def detect_stages(book_dir: Path) -> list[str]:
    found: list[str] = []
    source = book_dir / "source"
    if any(source.glob("*.txt")):
        found.append("source")
    if (source / "topics.json").exists():
        found.append("topics")
    if (book_dir / "structure" / "chunks.jsonl").exists():
        found.append("structure")
    if any((book_dir / "facts").glob("*.json")):
        found.append("facts")
    if any((book_dir / "knowledge").glob("*.jsonl")):
        found.append("knowledge")
    return found


def book_counts(book_dir: Path) -> dict[str, int]:
    source = book_dir / "source"
    facts_dir = book_dir / "facts"
    knowledge = book_dir / "knowledge"
    return {
        "topics": count_json_records(source / "topics.json"),
        "chunks": count_jsonl(book_dir / "structure" / "chunks.jsonl"),
        "facts": sum(count_json_records(path) for path in sorted(facts_dir.glob("*.json"))
                     if path.name != "index.json") if facts_dir.exists() else 0,
        "quiz_items": count_jsonl(knowledge / "quiz_items.jsonl"),
        "entities": count_jsonl(knowledge / "entities.jsonl"),
    }


def published_items_per_book() -> Counter:
    """How many published questions cite each book (`evidence.book`)."""
    counts: Counter = Counter()
    for archive in sorted(PUBLISHED.glob("*.ndjson.xz")):
        try:
            import lzma

            with lzma.open(archive, "rt", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    book = str((row.get("evidence") or {}).get("book") or "")
                    if book:
                        counts[book] += 1
        except (OSError, EOFError):
            continue
    return counts


def scan_books() -> list[dict]:
    entries: list[dict] = []
    for subject_dir in sorted(CONTENT.iterdir()):
        if not subject_dir.is_dir() or subject_dir.name in SKIP_SUBJECTS:
            continue
        books_dir = subject_dir / "books"
        if not books_dir.is_dir():
            continue
        for book_dir in sorted(path for path in books_dir.iterdir() if path.is_dir()):
            stages = detect_stages(book_dir)
            source_files = sorted((book_dir / "source").glob("*.txt"))
            fingerprint = sha256(source_files[0]) if source_files else ""
            entries.append({
                "id": f"{subject_dir.name}/{book_dir.name}",
                "subject": subject_dir.name,
                "book": book_dir.name,
                "grade": grade_from_name(book_dir.name),
                "path": relative(book_dir),
                "stages": stages,
                "status": "PROCESSED" if len(stages) == len(STAGES) else "PARTIAL",
                "missing_stage": next((stage for stage in STAGES if stage not in stages), ""),
                "counts": book_counts(book_dir),
                "source_sha256": fingerprint,
            })
    return entries


def scan_pdfs(known: set[str]) -> list[dict]:
    """PDFs whose book folder does not exist yet — the work queue."""
    pending: list[dict] = []
    for pdf in sorted(CONTENT.glob("*/pdfs/*.pdf")):
        subject = pdf.parent.parent.name
        if f"{subject}/{pdf.stem}" in known:
            continue
        pending.append({
            "pdf": relative(pdf),
            "subject": subject,
            "grade": grade_from_name(pdf.stem),
            "status": "PDF_ONLY",
            "reason": "source/topics yo'q — kitob papkasi hali qurilmagan",
        })
    return pending


def load_previous() -> dict:
    try:
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def build(previous: dict) -> dict:
    known_books: dict[str, dict] = dict(previous.get("books") or {})
    entries = scan_books()
    seen: set[str] = set()
    stamp = now()
    published = published_items_per_book()

    for entry in entries:
        key = entry["id"]
        seen.add(key)
        old = known_books.get(key, {})
        stage_rank = max((STAGE_ORDER[stage] for stage in entry["stages"]), default=-1)
        old_rank = max((STAGE_ORDER[stage] for stage in old.get("stages") or []), default=-1)
        entry["first_seen"] = old.get("first_seen") or stamp
        entry["processed_at"] = old.get("processed_at") or ""
        if stage_rank >= STAGE_ORDER["facts"] and (not entry["processed_at"] or stage_rank > old_rank):
            entry["processed_at"] = stamp
        if old.get("source_sha256") and entry["source_sha256"] and \
                old["source_sha256"] != entry["source_sha256"]:
            entry["processed_at"] = stamp
        entry["counts"]["published_items"] = published.get(entry["book"], 0)

        # A re-run that finds nothing new must not touch the file: keep the old
        # timestamps so the manifest stays diff-clean in git.
        same = bool(old) and all(old.get(field) == entry.get(field)
                                 for field in ("status", "stages", "counts", "source_sha256",
                                               "missing_stage", "grade"))
        entry["updated_at"] = old.get("updated_at", stamp) if same else stamp
        entry["processed_at"] = old.get("processed_at", entry["processed_at"]) if same else entry["processed_at"]
        known_books[key] = entry

    for key, old in known_books.items():
        if key in seen:
            continue
        old["status"] = "MISSING"
        old["missing_stage"] = "book"
        old["updated_at"] = stamp

    pending = scan_pdfs(set(known_books))
    statuses = Counter(entry["status"] for entry in known_books.values())
    totals = {
        "books": len(known_books),
        "processed": statuses.get("PROCESSED", 0),
        "partial": statuses.get("PARTIAL", 0),
        "missing": statuses.get("MISSING", 0),
        "pdf_only": len(pending),
        "published_items": sum(entry.get("counts", {}).get("published_items", 0)
                               for entry in known_books.values()),
    }
    books = dict(sorted(known_books.items()))
    pending = sorted(pending, key=lambda entry: (entry["subject"], entry["pdf"]))
    digest = hashlib.sha256(json.dumps({"books": books, "pending": pending, "totals": totals},
                                       ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    unchanged = previous.get("content_digest") == digest
    return {
        "schema_version": 1,
        "description": "Qaysi kitob ishlangan: bosqichlar, sonlar, fingerprint. "
                       "Yangi kitob qo'shilsa, --update bilan shu faylga qo'shiladi.",
        "stages": list(STAGES),
        "updated_at": previous.get("updated_at", stamp) if unchanged else stamp,
        "totals": totals,
        "content_digest": digest,
        "books": books,
        "pending": pending,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kitoblar reyestri (qaysi biri ishlangan)")
    parser.add_argument("--update", action="store_true", help="books_manifest.json ni yangilash")
    parser.add_argument("--report", action="store_true", help="Jadval ko'rinishida chiqarish")
    parser.add_argument("--pending", action="store_true", help="Faqat navbatdagilarni chiqarish")
    parser.add_argument("--subject", default="", help="Bitta fan bilan cheklash")
    args = parser.parse_args(argv)

    manifest = build(load_previous())
    if args.update:
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")
        print(f"yozildi: {MANIFEST.relative_to(ROOT)}")

    books = manifest["books"].values()
    if args.subject:
        books = [entry for entry in books if entry["subject"] == args.subject]
    books = list(books)

    if args.pending:
        for entry in manifest["pending"]:
            print(f"  PDF_ONLY  {entry['subject']:22s} {entry['pdf']}")
        partial = [entry for entry in books if entry["status"] != "PROCESSED"]
        for entry in partial:
            print(f"  {entry['status']:9s} {entry['id']:50s} yetishmaydi: {entry['missing_stage']}")
    elif args.report or not args.update:
        print(f"{'fan':22s} {'kitob':40s} {'holat':10s} {'mavzu':>6s} {'chunk':>7s} "
              f"{'fakt':>7s} {'savol':>7s}")
        print("-" * 106)
        for entry in sorted(books, key=lambda item: (item["subject"], item["book"])):
            counts = entry.get("counts", {})
            print(f"{entry['subject']:22s} {entry['book'][:40]:40s} {entry['status']:10s} "
                  f"{counts.get('topics', 0):6d} {counts.get('chunks', 0):7d} "
                  f"{counts.get('facts', 0):7d} {counts.get('published_items', 0):7d}")
        print("-" * 106)
        totals = manifest["totals"]
        print(f"kitoblar: {totals['books']} | ishlangan: {totals['processed']} | "
              f"qismiy: {totals['partial']} | yo'qolgan: {totals['missing']} | "
              f"PDF navbatda: {totals['pdf_only']} | nashr savollari: {totals['published_items']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
