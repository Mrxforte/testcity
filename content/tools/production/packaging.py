"""Pack approved items into immutable, compressed shards and update the manifest.

Shards are grouped by **subject + grade** (`shards/matematika-05/shard-0001.jsonl.xz`)
and rows inside a shard are ordered by book, then page, so one grade's textbook
items sit together: a curriculum reviewer opens one folder per grade instead of
scanning a mixed 100 000-row pile, and the batch manifest still carries the totals
plus a per-book count for every shard.

A shard is written once (`.jsonl.xz`, sha256 recorded). Running the packager again
only writes the *next* shard, so an approved shard can never be rewritten.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import os
import tempfile
from pathlib import Path
from typing import Any, Iterator

from .approval import load_approvals
from .engine import load_candidates
from .keys import item_key
from . import state as state_module
from .state import BATCH_TARGET, batch_dir, load_manifest, now, save_manifest
from .storage import read_xz_shard, write_json_atomic, write_jsonl_atomic, write_xz_shard


def shard_dir(batch, group: str | None = None) -> Path:
    base = batch_dir(batch) / "shards"
    return base / group if group else base


def group_key(row: dict) -> str:
    """`subject-grade` folder name; an unknown grade stays explicit, never guessed."""
    subject = str(row.get("subject") or "noma-lum")
    grade = int(row.get("grade") or 0)
    return f"{subject}-{grade:02d}" if grade else f"{subject}-sinfsiz"


def shipped_keys(batch) -> set[str]:
    """Every key already present in a shard of this batch."""
    keys: set[str] = set()
    for shard in sorted(shard_dir(batch).rglob("shard-*.jsonl.xz")):
        for row in read_xz_shard(shard):
            keys.add(item_key(row))
    return keys


def release_payload(row: dict) -> dict:
    """The released record: the item plus its release identity."""
    payload = dict(row)
    payload["item_key"] = item_key(row)
    payload["verification_status"] = "VERIFIED"
    return payload


def _next_shard_path(batch, group: str) -> Path:
    index = 1
    while True:
        path = shard_dir(batch, group) / f"shard-{index:04d}.jsonl.xz"
        if not path.exists():
            return path
        index += 1


def _sort_key(row: dict) -> tuple:
    evidence = row.get("evidence") or {}
    return (str(evidence.get("book") or ""), int(evidence.get("page") or 0),
            str(row.get("algorithm") or ""), str(row.get("question") or ""))


def _groups(rows: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(group_key(row), []).append(row)
    for group in grouped:
        grouped[group].sort(key=_sort_key)
    return grouped


def sync_round_manifest(batch, manifest: dict) -> dict:
    """Keep the pre-existing `round-NN/manifest.json` contract in step with the shards.

    `content/bank_schedule_30.json` (30 rounds x 100 000, 5 000 per shard) and the
    round manifest were written before this CLI existed; their fields stay, and the
    production counters are added next to them so both views agree.
    """
    plan = state_module.schedule()
    manifest.setdefault("schema_version", 1)
    manifest.setdefault("round", int(batch) if str(batch).isdigit() else str(batch))
    manifest.setdefault("target_verified", plan["questions_per_round"])
    manifest.setdefault("shard_target", plan["shard_size"])
    manifest.setdefault("shard_count", plan["shards_per_round"])
    shards = manifest.setdefault("shards", [])
    released = int(manifest.get("released") or 0)
    manifest["shards_created"] = len(shards)
    manifest["verified_unique_count"] = released
    from .engine import load_candidates, load_rejected
    verified = len(load_candidates(batch))
    rejected = len(load_rejected(batch))
    if shards:
        manifest["status"] = ("ROUND_RELEASED" if len(shards) >= int(manifest["shard_count"])
                              else "SHARDS_IN_PROGRESS")
    elif verified:
        manifest["status"] = "VERIFIED_CANDIDATES_PENDING_APPROVAL"
    manifest["production"] = {
        "candidate_count": verified + rejected,
        "verified_mechanical": verified,
        "rejected": rejected,
        "released": released,
        "gate": "APPROVAL_REQUIRED" if verified and not released else None,
        "shard_layout": "shards/<fan>-<sinf>/shard-NNNN.jsonl.xz",
        "updated_at": now(),
    }
    sources = manifest.setdefault("candidate_sources", [])
    marker = f"content/batches/{state_module.round_dir_name(batch)}/candidates/unit-*.jsonl"
    if marker not in sources:
        sources.append(marker)
    return manifest


def pending_approved(batch) -> list[dict]:
    """Verified candidates that are editorially approved and not yet released."""
    approved = load_approvals(batch).keys
    if not approved:
        return []
    released = shipped_keys(batch)
    pending: list[dict] = []
    for row in load_candidates(batch):
        key = item_key(row)
        if key in approved and key not in released:
            pending.append(row)
    return pending


def package(batch, *, shard_size: int | None = None, allow_partial: bool = False,
            dry_run: bool = False) -> dict:
    """Write as many complete shards as the approved pool allows."""
    manifest = load_manifest(batch)
    size = int(shard_size or manifest.get("shard_size") or 5000)
    manifest["shard_size"] = size
    pending = pending_approved(batch)
    written: list[dict] = []
    unsharded = 0
    for group, rows in sorted(_groups(pending).items()):
        remaining = list(rows)
        while len(remaining) >= size or (allow_partial and remaining):
            chunk = remaining[:size]
            remaining = remaining[size:]
            path = _next_shard_path(batch, group)
            books: dict[str, int] = {}
            for row in chunk:
                book = str((row.get("evidence") or {}).get("book") or "")
                books[book] = books.get(book, 0) + 1
            if dry_run:
                written.append({"file": str(path.relative_to(batch_dir(batch))),
                                "group": group, "items": len(chunk), "books": books,
                                "sha256": "dry-run"})
                continue
            count = write_xz_shard(path, (release_payload(row) for row in chunk))
            entry = {"file": str(path.relative_to(batch_dir(batch))), "group": group,
                     "items": count, "books": books,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "created_at": now()}
            manifest["shards"].append(entry)
            manifest["released"] = int(manifest.get("released") or 0) + count
            save_manifest(batch, manifest)
            written.append(entry)
        unsharded += len(remaining)
    if not dry_run:
        save_manifest(batch, sync_round_manifest(batch, manifest))
    return {
        "batch": batch,
        "shard_size": size,
        "pending_approved": len(pending),
        "written": written,
        "groups": sorted({entry["group"] for entry in written}),
        "released_total": int(manifest.get("released") or 0),
        "remaining_unsharded": unsharded,
        "target": BATCH_TARGET,
        "dry_run": bool(dry_run),
        "status": "OK" if written else ("PENDING" if pending else "NOTHING_APPROVED"),
    }


def _clean(rows: list[dict]) -> tuple[list[dict], list[dict], dict[str, int]]:
    """Repair what is safely repairable, quarantine the rest with its reasons."""
    from repair_bank import gate_row, repair_row

    kept: list[dict] = []
    quarantined: list[dict] = []
    reasons: dict[str, int] = {}
    for row in rows:
        fixed, _changes = repair_row(row)
        problems = gate_row(fixed)
        if problems:
            for problem in problems:
                reasons[problem] = reasons.get(problem, 0) + 1
            quarantined.append({**fixed, "_reasons": problems})
            continue
        kept.append(fixed)
    return kept, quarantined, reasons


def _write_quarantine(target: Path, rows: list[dict]) -> int:
    if not rows:
        return 0
    write_jsonl_atomic(target / "quarantine.ndjson", rows)
    return len(rows)


def _numeric_analysis(row: dict) -> dict[str, str]:
    """Items without misconception tags still get a per-option note when numeric."""
    options = [str(option) for option in row.get("options") or ()]
    index = row.get("answer_index")
    if len(options) != 4 or not isinstance(index, int) or not 0 <= index < 4:
        return {}
    try:
        for option in options:
            float(option.replace(",", "."))
    except ValueError:
        return {}
    return {option: "javobga yaqin, lekin noto'g'ri qiymat"
            for position, option in enumerate(options) if position != index}


def _with_analysis(rows: list[dict]) -> list[dict]:
    """Attach `option text -> why it is wrong` so a wrong answer can be explained."""
    from itemgen.curriculum import distractor_analysis
    from itemgen.registry import load_subject

    enriched: list[dict] = []
    loaded: set[str] = set()
    for row in rows:
        subject = str(row.get("subject") or "")
        if subject and subject not in loaded:
            load_subject(subject)
            loaded.add(subject)
        if row.get("distractor_analysis"):
            enriched.append(row)
            continue
        options = {str(option) for option in row.get("options") or ()}
        analysis = {text: reason for text, reason in distractor_analysis(row).items()
                    if text in options}
        if not analysis:
            analysis = _numeric_analysis(row)
        enriched.append({**row, "distractor_analysis": analysis} if analysis else row)
    return enriched


def _unique_rows(rows: list[dict]) -> tuple[list[dict], int]:
    """Drop repeated question texts (and keys) that earlier runs let through."""
    seen_text: set[str] = set()
    seen_key: set[str] = set()
    kept: list[dict] = []
    dropped = 0
    for row in rows:
        key = item_key(row)
        text = str(row.get("question") or "").strip()
        if not text or key in seen_key or text in seen_text:
            dropped += 1
            continue
        seen_key.add(key)
        seen_text.add(text)
        kept.append(row)
    kept.sort(key=_sort_key)
    return kept, dropped


def export_bank(batch, out_dir: Path | None = None) -> dict:
    """Reviewer-facing bank: one `<fan>.json` + `<fan>.jsonl` per subject.

    Verified candidates are grouped by subject, deduplicated and sorted by
    book/page, so an editor opens exactly one file per subject instead of
    scanning the per-unit working files.
    """
    target = Path(out_dir) if out_dir else batch_dir(batch) / "export"
    target.mkdir(parents=True, exist_ok=True)
    candidates = load_candidates(batch)
    cleaned, quarantined, reasons = _clean(candidates)
    grouped: dict[str, list[dict]] = {}
    for row in cleaned:
        grouped.setdefault(str(row.get("subject") or "noma-lum"), []).append(row)
    files: list[dict] = []
    total = 0
    dropped_total = 0
    for subject, rows in sorted(grouped.items()):
        unique, dropped = _unique_rows(rows)
        unique = _with_analysis(unique)
        json_path = target / f"{subject}.json"
        jsonl_path = target / f"{subject}.jsonl"
        write_json_atomic(json_path, unique)
        write_jsonl_atomic(jsonl_path, unique)
        total += len(unique)
        dropped_total += dropped
        files.append({"subject": subject, "items": len(unique),
                      "duplicates_dropped": dropped,
                      "json": str(json_path), "jsonl": str(jsonl_path)})
    quarantined_count = _write_quarantine(target, quarantined)
    index = {"batch": batch, "subjects": len(files), "items": total,
             "duplicates_dropped": dropped_total, "quarantined": quarantined_count,
             "quarantine_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
             "created_at": now(), "files": files}
    write_json_atomic(target / "index.json", index)
    return {**index, "out_dir": str(target)}


def export_book_banks(batch, out_dir: Path | None = None) -> dict:
    """Server-load layout: one `<book>.ndjson.xz` + `manifest.json` per batch.

    Same shape the history banks already use (`content/tarix/banks`): a book per
    archive, rows as NDJSON, compressed with xz, and a manifest that records the
    raw byte count, the raw sha256 and the archive size. The importer can stream
    one book at a time instead of loading a multi-gigabyte JSON array.
    """
    target = Path(out_dir) if out_dir else batch_dir(batch) / "export" / "banks"
    target.mkdir(parents=True, exist_ok=True)
    cleaned, quarantined, reasons = _clean(load_candidates(batch))
    grouped: dict[str, list[dict]] = {}
    for row in cleaned:
        book = str((row.get("evidence") or {}).get("book") or "noma-lum")
        grouped.setdefault(book, []).append(row)

    books: list[dict] = []
    files: list[dict] = []
    total = 0
    for book, rows in sorted(grouped.items()):
        unique, dropped = _unique_rows(rows)
        unique = _with_analysis(unique)
        path = target / f"{book}.ndjson.xz"
        raw_bytes = 0
        digest = hashlib.sha256()
        handle = tempfile.NamedTemporaryFile("wb", dir=target, prefix=path.name,
                                             suffix=".tmp", delete=False)
        try:
            with lzma.open(handle, "wt", encoding="utf-8", preset=6) as stream:
                for row in unique:
                    line = json.dumps(row, ensure_ascii=False) + "\n"
                    stream.write(line)
                    payload = line.encode("utf-8")
                    digest.update(payload)
                    raw_bytes += len(payload)
            handle.flush()
            os.fsync(handle.fileno())
        finally:
            handle.close()
        os.replace(handle.name, path)

        grades = sorted({int(row.get("grade") or 0) for row in unique} - {0})
        subjects = sorted({str(row.get("subject") or "") for row in unique} - {""})
        entry = {
            "folder": book,
            "grade": grades[0] if len(grades) == 1 else 0,
            "subject": subjects[0] if len(subjects) == 1 else ",".join(subjects),
            "prefix": book.split("-")[0],
            "count": len(unique),
            "raw_bytes": raw_bytes,
            "raw_sha256": digest.hexdigest(),
            "archive": path.name,
            "archive_bytes": path.stat().st_size,
        }
        books.append(entry)
        files.append({**entry, "path": str(path), "duplicates_dropped": dropped})
        total += len(unique)

    quarantined_count = _write_quarantine(target, quarantined)
    manifest = {"batch": batch, "books": books, "count": total,
                "quarantined": quarantined_count,
                "quarantine_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
                "created_at": now(), "layout": "books/<book>.ndjson.xz"}
    write_json_atomic(target / "manifest.json", manifest)
    return {"batch": batch, "books": len(books), "items": total,
            "quarantined": quarantined_count, "out_dir": str(target), "files": files}


PUBLISH_SOURCES = (
    "batches/*/candidates/unit-*.jsonl",
    "*/generated/items.jsonl",
    "*/books/*/knowledge/quiz_items.jsonl",
)
PUBLISH_SKIP_PARTS = {"tarix", "batches"}


def _publish_rows() -> Iterator[dict]:
    """Every *question* row on disk, whatever shape its source used.

    `books/*/knowledge/quiz_items.jsonl` also stores raw exercises (`kind:
    task|prompt|caption`) with no options and no answer key — source material for
    a generator, not something a student can be tested with. Those are skipped
    here rather than reported as defects.
    """
    content = state_module.paths.CONTENT
    for pattern in PUBLISH_SOURCES:
        for path in sorted(content.glob(pattern)):
            if not pattern.startswith("batches/"):
                if set(path.relative_to(content).parts) & PUBLISH_SKIP_PARTS:
                    continue
            with path.open(encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(row, dict):
                        continue
                    if not (row.get("question") or row.get("text")):
                        continue
                    yield row


def publish(out_dir: Path | None = None) -> dict:
    """One clean, per-subject bank for the app: repaired, gated, deduplicated.

    Reads every generated source (batch candidates, `generated/items.jsonl`,
    book quizzes), applies the text repair and the readability gate, and writes
    `<fan>.json`, `<fan>.jsonl`, `<fan>.ndjson.xz` plus `quarantine.ndjson` and
    `index.json`. The source files are never modified.
    """
    from repair_bank import gate_row, repair_row

    target = Path(out_dir) if out_dir else state_module.BATCHES / "published"
    target.mkdir(parents=True, exist_ok=True)

    kept: dict[str, list[dict]] = {}
    seen: set[tuple[str, str]] = set()
    quarantined: list[dict] = []
    reasons: dict[str, int] = {}
    read = repaired = 0

    for row in _publish_rows():
        read += 1
        fixed, changes = repair_row(row)
        if changes:
            repaired += 1
        problems = gate_row(fixed)
        if problems:
            for problem in problems:
                reasons[problem] = reasons.get(problem, 0) + 1
            quarantined.append({**fixed, "_reasons": problems})
            continue
        subject = str(fixed.get("subject") or "noma-lum")
        text = str(fixed.get("question") or "").strip().casefold()
        if (subject, text) in seen:
            problems = ["duplicate_question"]
            reasons["duplicate_question"] = reasons.get("duplicate_question", 0) + 1
            quarantined.append({**fixed, "_reasons": problems})
            continue
        seen.add((subject, text))
        kept.setdefault(subject, []).append(fixed)

    files: list[dict] = []
    total = 0
    for subject, rows in sorted(kept.items()):
        rows.sort(key=_sort_key)
        rows = _with_analysis(rows)
        write_json_atomic(target / f"{subject}.json", rows)
        write_jsonl_atomic(target / f"{subject}.jsonl", rows)
        archive = target / f"{subject}.ndjson.xz"
        write_xz_shard_for_publish(archive, rows)
        total += len(rows)
        files.append({"subject": subject, "items": len(rows),
                      "archive_bytes": archive.stat().st_size})

    if quarantined:
        write_jsonl_atomic(target / "quarantine.ndjson", quarantined)
    index = {"items": total, "subjects": len(files), "read": read,
             "repaired": repaired, "quarantined": len(quarantined),
             "quarantine_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
             "created_at": now(), "out_dir": str(target), "files": files}
    write_json_atomic(target / "index.json", index)
    return index


def write_xz_shard_for_publish(path: Path, rows: list[dict]) -> int:
    """Publish archives are rebuilt on every run, so the write is plain atomic."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile("wb", dir=path.parent, prefix=path.name,
                                         suffix=".tmp", delete=False)
    written = 0
    try:
        with lzma.open(handle, "wt", encoding="utf-8", preset=6) as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                written += 1
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        handle.close()
    os.replace(handle.name, path)
    return written


def shard_summary(batch) -> dict[str, Any]:
    manifest = load_manifest(batch)
    files = sorted(shard_dir(batch).rglob("shard-*.jsonl.xz"))
    released = 0
    for path in files:
        released += sum(1 for _row in read_xz_shard(path))
    return {"batch": batch, "shard_files": len(files), "released": released,
            "manifest_released": int(manifest.get("released") or 0),
            "groups": sorted({str(path.parent.relative_to(shard_dir(batch)))
                              for path in files}),
            "shard_size": manifest.get("shard_size"),
            "target": manifest.get("target", BATCH_TARGET)}


__all__ = ["export_bank", "export_book_banks", "group_key", "package", "pending_approved",
           "publish", "release_payload", "shard_dir", "shard_summary", "shipped_keys"]
