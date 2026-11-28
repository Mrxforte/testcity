"""Turn the subject-specific generators into resumable production units.

One unit = `unit_size` attempts on one algorithm. The mapping
`unit_index -> (subject, algorithm, salt round)` is stored in `plan.json`, so a
restart reproduces exactly the same draws and can skip every unit that already has
a report file — no duplicate work, no repeated questions.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Iterable

from itemgen import contracts
from itemgen.dedupe import DuplicateFilter
from itemgen.objects import extract
from itemgen.registry import algorithms_for, load_subject
from itemgen.rng import rng_for

from . import state as state_module
from .index import KeyIndex
from .keys import item_key
from .state import (batch_dir, load_coverage, load_plan, now, save_coverage, save_plan)
from .storage import read_jsonl, write_json_atomic, write_jsonl_atomic
from .verify import verify_row

GENERIC_SUFFIXES = ("-facts", "-topics", "-matching")
DEFAULT_UNIT_SIZE = 250
ATTEMPT_FACTOR = 4


def unit_dir(batch: Any, kind: str) -> Path:
    return batch_dir(batch) / kind


def unit_files(batch: Any, index: int) -> dict[str, Path]:
    stem = f"unit-{index:04d}"
    return {
        "candidates": unit_dir(batch, "candidates") / f"{stem}.jsonl",
        "rejected": unit_dir(batch, "rejected") / f"{stem}.jsonl",
        "report": unit_dir(batch, "reports") / f"{stem}.json",
    }


def algorithm_codes(subject: str, allow_generic: bool = False,
                    allow_legacy: bool = False) -> list[str]:
    """Algorithms that can be released.

    By default only *curriculum-pinned* families qualify: their items carry a real
    topic pin, a verbatim page quote and declared misconception distractors, so the
    independent verifier can prove them. Keyword/structure algorithms (`-facts`,
    `-topics`, `-matching`) and the legacy algebra builders are opt-in, because they
    currently fail the source and distractor checks — pretending otherwise would
    inflate the bank with unverifiable rows.
    """
    from itemgen.curriculum import family_for

    load_subject(subject)
    codes = []
    for entry in algorithms_for(subject):
        code = str(entry.code)
        if entry.validator is None:
            continue
        if code.endswith(GENERIC_SUFFIXES):
            if not allow_generic:
                continue
        elif family_for(code) is None and not allow_legacy:
            continue
        codes.append(code)
    return codes


def ensure_plan(batch: Any, subjects: Iterable[str], unit_size: int = DEFAULT_UNIT_SIZE,
                shard_size: int = 5000, allow_generic: bool = False,
                allow_legacy: bool = False) -> dict:
    """Freeze unit_index -> algorithm for this batch (created once, then reused)."""
    plan = load_plan(batch)
    if plan.get("codes"):
        return plan
    codes: list[dict[str, str]] = []
    for subject in subjects:
        for code in algorithm_codes(subject, allow_generic, allow_legacy):
            codes.append({"code": code, "subject": subject})
    if not codes:
        raise ValueError("rejalashtirish uchun algoritm topilmadi")
    plan = {"batch": batch, "unit_size": int(unit_size), "shard_size": int(shard_size),
            "codes": codes, "created_at": now()}
    save_plan(batch, plan)
    return plan


def next_unit_index(batch: Any, plan: dict, limit: int | None = None) -> int | None:
    """Smallest unit index without a report file and not skipped (the resume point)."""
    skipped = {int(entry) for entry in plan.get("skipped") or []}
    index = 0
    while True:
        if limit is not None and index >= limit:
            return None
        if not unit_files(batch, index)["report"].exists() and index not in skipped:
            return index
        index += 1


def next_runnable_index(batch: Any, plan: dict, max_steps: int = 10_000) -> int | None:
    """Next unit whose algorithm still has source room (`gap` codes are skipped).

    `run-all` skips exhausted algorithms while it loops; the checkpoint should
    point at the same unit, otherwise it reports a finished subject as "next".
    """
    codes = plan.get("codes") or []
    index = next_unit_index(batch, plan)
    if not codes or index is None:
        return index
    coverage = load_coverage(batch).get("algorithms") or {}
    for _ in range(max_steps):
        code = str(codes[index % len(codes)]["code"])
        if not coverage.get(code, {}).get("gap"):
            return index
        index += 1
        while unit_files(batch, index)["report"].exists():
            index += 1
    return None


def seed_existing(batch: Any) -> DuplicateFilter:
    """Textual/structural duplicate filter seeded from every batch's candidates."""
    duplicates = DuplicateFilter()
    root = state_module.BATCHES
    if root.exists():
        # Round directories are named `round-01`, `round-pilot`, ... (see state.round_dir_name).
        for candidates in sorted(root.glob("*/candidates/unit-*.jsonl")):
            duplicates.load_jsonl(candidates)
    _ = batch
    return duplicates


def run_unit(batch: Any, index: int, plan: dict, keys: KeyIndex,
             duplicates: DuplicateFilter | None = None,
             allow_generic: bool = False, max_attempts_factor: int = ATTEMPT_FACTOR) -> dict:
    """Generate, verify and persist one unit. Returns its report."""
    codes = plan.get("codes") or []
    if not codes:
        raise ValueError("plan.codes bo'sh — ensure_plan chaqirilmagan")
    entry = codes[index % len(codes)]
    code = str(entry["code"])
    subject = str(entry.get("subject") or code.split("-")[0])
    round_ = index // len(codes)
    unit_size = int(plan.get("unit_size") or DEFAULT_UNIT_SIZE)

    load_subject(subject)
    catalog = {entry.code: entry for entry in algorithms_for(subject)}
    algorithm = catalog.get(code)
    if algorithm is None:
        raise ValueError(f"{code}: algoritm topilmadi")
    validators = {name: item.validator for name, item in catalog.items() if item.validator}
    duplicates = duplicates if duplicates is not None else seed_existing(batch)

    verified: list[dict] = []
    rejected: list[dict] = []
    reasons: dict[str, int] = {}
    topics: set[str] = set()
    books: set[str] = set()
    directions: dict[str, int] = {}
    position = round_ * unit_size
    max_attempts = unit_size * max_attempts_factor
    attempts = 0
    started = time.time()

    while len(verified) < unit_size and attempts < max_attempts:
        params = {"level": "medium"}
        rng = rng_for(f"prod-{batch}", subject, code, f"r{round_}-{position}", params)
        attempts += 1
        position += 1
        try:
            item = algorithm.builder(rng, **params)
        except contracts.ItemError as exc:
            reasons["builder"] = reasons.get("builder", 0) + 1
            rejected.append({"algorithm": code, "reason": "builder", "detail": str(exc)})
            continue
        row = item.to_dict()
        row["objects"] = extract(row)
        key = item_key(row)
        if key in keys:
            reasons["duplicate-key"] = reasons.get("duplicate-key", 0) + 1
            rejected.append({"algorithm": code, "reason": "duplicate-key",
                             "detail": row.get("question", "")})
            continue
        if not duplicates.add(item):
            reasons["duplicate-text"] = reasons.get("duplicate-text", 0) + 1
            rejected.append({"algorithm": code, "reason": "duplicate-text",
                             "detail": row.get("question", "")})
            continue
        result = verify_row(row, validators=validators, subject=subject)
        if not result.ok:
            for key_name in result.checks:
                reasons[key_name] = reasons.get(key_name, 0) + 1
            rejected.append({"algorithm": code, "reason": "verification",
                             "detail": "; ".join(result.problems[:4]), "item": row,
                             "key": key})
            continue
        verified.append(row)
        topics.add(str(row.get("topic") or ""))
        books.add(str((row.get("evidence") or {}).get("book") or ""))
        tags = dict(tag.split("=", 1) for tag in row.get("tags") or () if "=" in tag)
        direction = tags.get("direction") or tags.get("dir") or "-"
        directions[direction] = directions.get(direction, 0) + 1

    files = unit_files(batch, index)
    write_jsonl_atomic(files["candidates"], verified)
    write_jsonl_atomic(files["rejected"], rejected)
    new_keys = keys.add_many(item_key(row) for row in verified)

    report = {
        "batch": batch,
        "unit": index,
        "round": round_,
        "subject": subject,
        "algorithm": code,
        "unit_size": unit_size,
        "attempts": attempts,
        "generated": len(verified) + len(rejected),
        "verified": len(verified),
        "rejected": len(rejected),
        "new_keys": new_keys,
        "reasons": dict(sorted(reasons.items())),
        "topics": sorted(topic for topic in topics if topic),
        "books": sorted(book for book in books if book),
        "directions": dict(sorted(directions.items())),
        "gap": len(verified) == 0,
        "duration_s": round(time.time() - started, 1),
        "created_at": now(),
        "files": {name: str(path.relative_to(state_module.BATCHES)) for name, path in files.items()},
    }
    write_json_atomic(files["report"], report)

    coverage = load_coverage(batch)
    slot = coverage["algorithms"].setdefault(code, {"attempts": 0, "generated": 0,
                                                    "verified": 0, "units": 0, "gap": False})
    slot["attempts"] += attempts
    slot["generated"] += report["generated"]
    slot["verified"] += report["verified"]
    slot["units"] += 1
    slot["last_unit"] = index
    if report["gap"]:
        slot["gap"] = True
        slot.setdefault("gap_units", []).append(index)
        coverage["gaps"].append({"algorithm": code, "subject": subject, "unit": index,
                                 "attempts": attempts,
                                 "reasons": report["reasons"],
                                 "detail": "unit bo'yicha tasdiqlangan savol chiqmadi"})
    save_coverage(batch, coverage)
    return report


def pending_units(batch: Any, plan: dict, limit: int | None = None) -> list[int]:
    """Unit indexes with no report yet (bounded scan)."""
    found: list[int] = []
    index = 0
    while limit is None or len(found) < limit:
        if not unit_files(batch, index)["report"].exists():
            found.append(index)
        index += 1
        if index > 100_000:
            break
    return found


def load_candidates(batch: Any) -> list[dict]:
    rows: list[dict] = []
    for path in sorted(unit_dir(batch, "candidates").glob("unit-*.jsonl")):
        rows.extend(read_jsonl(path))
    return rows


def load_rejected(batch: Any) -> list[dict]:
    rows: list[dict] = []
    for path in sorted(unit_dir(batch, "rejected").glob("unit-*.jsonl")):
        rows.extend(read_jsonl(path))
    return rows


__all__ = [
    "DEFAULT_UNIT_SIZE",
    "algorithm_codes",
    "ensure_plan",
    "load_candidates",
    "load_rejected",
    "next_runnable_index",
    "next_unit_index",
    "pending_units",
    "run_unit",
    "seed_existing",
    "unit_files",
]
