"""Independent audit: shard integrity, honest counts, curriculum coverage, gaps.

`audit` never trusts the checkpoint. It re-reads every shard, recomputes sha256,
recounts the candidate/rejected pools, and compares the real curriculum topics of
each planned subject with the topics the verified items actually cover, so a
coverage hole shows up as data instead of being papered over by volume.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

from contentlib import jsonio, paths
from itemgen.curriculum import pin_span

from .engine import load_candidates, load_rejected, unit_files
from .keys import item_key
from .packaging import shipped_keys, shard_dir
from .state import (BATCH_TARGET, TARGET_TOTAL, batch_dir, load_coverage, load_manifest,
                    load_plan)
from .storage import read_xz_shard, sha256_file

GRADE = re.compile(r"(\d{1,2})\s*-\s*sinf")


def subject_topics(subject: str) -> list[dict[str, Any]]:
    """Every real topic of a subject, with book, grade and page span."""
    found: list[dict[str, Any]] = []
    for book_dir in paths.book_dirs(paths.CONTENT / subject):
        payload = jsonio.load_json(book_dir / "source" / "topics.json", [])
        if not isinstance(payload, list):
            continue
        match = GRADE.search(book_dir.name)
        grade = int(match.group(1)) if match else 0
        for entry in payload:
            title = str(entry.get("title") or "").strip()
            page = int(entry.get("book_page") or 0)
            if not title or page < 1:
                continue
            found.append({"subject": subject, "book": book_dir.name, "grade": grade,
                          "topic": title, "page": page})
    return found


def coverage(subject: str, rows: Iterable[dict]) -> dict[str, Any]:
    """How many real topics of a subject carry at least one verified item."""
    topics = subject_topics(subject)
    seen: dict[str, int] = {}
    by_grade: dict[int, dict[str, int]] = {}
    for row in rows:
        if row.get("subject") != subject:
            continue
        title = str(row.get("topic") or "").strip()
        if not title:
            continue
        seen[title] = seen.get(title, 0) + 1
        grade = int(row.get("grade") or 0)
        slot = by_grade.setdefault(grade, {"topics": 0, "items": 0})
        slot["items"] += 1
    for topic in topics:
        slot = by_grade.setdefault(topic["grade"], {"topics": 0, "items": 0})
        slot["topics"] += 1
    gaps = [topic for topic in topics if topic["topic"] not in seen]
    return {
        "subject": subject,
        "topics_total": len(topics),
        "topics_covered": len({topic["topic"] for topic in topics} & set(seen)),
        "items": sum(seen.values()),
        "by_grade": {str(grade): slot for grade, slot in sorted(by_grade.items())},
        "gaps": gaps[:200],
        "gap_count": len(gaps),
    }


def round_manifest_check(batch, counts: dict[str, Any]) -> dict[str, Any]:
    """The pre-existing round manifest must agree with the files on disk."""
    from .state import read_json  # noqa: F401  (kept for symmetry with load_manifest)

    manifest = load_manifest(batch)
    problems: list[str] = []
    declared_shards = manifest.get("shards_created")
    if declared_shards is not None and int(declared_shards) != len(manifest.get("shards") or []):
        problems.append(f"shards_created {declared_shards} != {len(manifest.get('shards') or [])}")
    declared_verified = manifest.get("verified_unique_count")
    if declared_verified is not None and int(declared_verified) != counts["released_count"]:
        problems.append(f"verified_unique_count {declared_verified} != released "
                        f"{counts['released_count']}")
    production = manifest.get("production") or {}
    if production:
        if int(production.get("verified_mechanical") or 0) != counts["verified_count"]:
            problems.append("production.verified_mechanical != verified_count")
        if int(production.get("released") or 0) != counts["released_count"]:
            problems.append("production.released != released_count")
    return {"round": manifest.get("round"), "status": manifest.get("status"),
            "shard_target": manifest.get("shard_target"),
            "shard_count": manifest.get("shard_count"),
            "shards_created": manifest.get("shards_created"),
            "verified_unique_count": manifest.get("verified_unique_count"),
            "problems": problems, "ok": not problems}


def shard_integrity(batch) -> dict[str, Any]:
    manifest = load_manifest(batch)
    recorded = {entry["file"]: entry for entry in manifest.get("shards") or []}
    problems: list[str] = []
    keys_seen: set[str] = set()
    duplicates = 0
    counted = 0
    for path in sorted(shard_dir(batch).rglob("shard-*.jsonl.xz")):
        relative = str(path.relative_to(batch_dir(batch)))
        rows = list(read_xz_shard(path))
        counted += len(rows)
        entry = recorded.get(relative)
        if entry is None:
            problems.append(f"{relative}: manifestda yo'q")
            continue
        if entry.get("items") != len(rows):
            problems.append(f"{relative}: manifest {entry.get('items')} != fayl {len(rows)}")
        digest = sha256_file(path)
        if entry.get("sha256") != digest:
            problems.append(f"{relative}: sha256 mos emas")
        for row in rows:
            key = item_key(row)
            if key in keys_seen:
                duplicates += 1
            keys_seen.add(key)
    for relative in recorded:
        if not (batch_dir(batch) / relative).exists():
            problems.append(f"{relative}: manifestda bor, faylda yo'q")
    return {"shard_files": len(recorded), "released_rows": counted,
            "duplicates": duplicates, "problems": problems,
            "manifest_released": int(manifest.get("released") or 0),
            "ok": not problems and not duplicates}


def batch_counts(batch) -> dict[str, Any]:
    """Honest counters, recomputed from files on disk."""
    verified_rows = load_candidates(batch)
    rejected_rows = load_rejected(batch)
    units = len(list((batch_dir(batch) / "reports").glob("unit-*.json")))
    from .approval import load_approvals
    approved = load_approvals(batch).keys
    verified_keys = {item_key(row) for row in verified_rows}
    released = shipped_keys(batch)
    approvals_effective = approved & verified_keys
    return {
        "units": units,
        "candidate_count": len(verified_rows) + len(rejected_rows),
        "verified_count": len(verified_rows),
        "rejected_count": len(rejected_rows),
        "approved_count": len(approvals_effective),
        "approved_unknown": len(approved - verified_keys),
        "released_count": len(released),
        "released_verified": len(released & verified_keys),
        "batch_target": BATCH_TARGET,
        "target_total": TARGET_TOTAL,
    }


def all_batch_counts() -> dict[str, Any]:
    """Totals across every batch directory (the number that may face the 3M goal)."""
    from .state import BATCHES
    totals = {"candidate_count": 0, "verified_count": 0, "approved_count": 0,
              "released_count": 0, "units": 0, "batches": []}
    if not BATCHES.exists():
        return totals
    rounds = [path for pattern in ("round-*", "batch-*")
              for path in BATCHES.glob(pattern) if path.is_dir()]
    for directory in sorted(set(rounds)):
        suffix = directory.name.split("-", 1)[1]
        batch = int(suffix) if suffix.isdigit() else suffix
        counts = batch_counts(batch)
        for key in ("candidate_count", "verified_count", "approved_count",
                    "released_count", "units"):
            totals[key] += counts[key]
        totals["batches"].append({"batch": batch, **counts})
    return totals


def audit_batch(batch, *, subjects: Iterable[str] | None = None) -> dict[str, Any]:
    counts = batch_counts(batch)
    integrity = shard_integrity(batch)
    coverage_data = load_coverage(batch)
    plan = load_plan(batch)
    planned = sorted({entry["subject"] for entry in plan.get("codes") or []})
    wanted = list(subjects) if subjects else planned
    verified_rows = load_candidates(batch)
    report = {
        "batch": batch,
        "counts": counts,
        "round_manifest": round_manifest_check(batch, counts),
        "integrity": integrity,
        "coverage": [coverage(subject, verified_rows) for subject in wanted],
        "exhausted_algorithms": sorted(code for code, slot in
                                       (coverage_data.get("algorithms") or {}).items()
                                       if slot.get("gap")),
        "gaps": coverage_data.get("gaps") or [],
        "ok": (integrity["ok"]
               and counts["released_count"] == integrity["released_rows"]
               and round_manifest_check(batch, counts)["ok"]),
    }
    return report
