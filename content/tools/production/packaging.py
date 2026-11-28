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
from pathlib import Path
from typing import Any

from .approval import load_approvals
from .engine import load_candidates
from .keys import item_key
from . import state as state_module
from .state import BATCH_TARGET, batch_dir, load_manifest, now, save_manifest
from .storage import read_xz_shard, write_xz_shard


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


__all__ = ["group_key", "package", "pending_approved", "release_payload", "shard_dir",
           "shard_summary", "shipped_keys"]
