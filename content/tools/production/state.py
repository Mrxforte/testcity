"""Where production files live, and the atomic checkpoint that survives restarts.

Layout (one batch = 20 shards x 5 000 released items):

    content/batches/
      PRODUCTION_STATE.json          continuity file (rewritten atomically per unit)
      index/keys.txt                  cross-batch duplicate index (one item_key per line)
      logs/production.log             append-only execution log
      batch-01/
        plan.json                     stable unit -> (subject, algorithm) mapping
        coverage.json                 per-algorithm attempts / gaps
        candidates/unit-0000.jsonl    independently verified candidates
        rejected/unit-0000.jsonl      rejected, with the reason
        reports/unit-0000.json        unit report
        approvals.json                editorial approval inbox (explicit, human supplied)
        shards/shard-0001.jsonl.xz    released items (immutable)
        manifest.json                 shard list + sha256 + counts
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contentlib import paths

from .storage import read_json, write_json_atomic

BATCHES = paths.CONTENT / "batches"
STATE_PATH = BATCHES / "PRODUCTION_STATE.json"
KEY_INDEX = BATCHES / "index" / "keys.txt"
LOG_PATH = BATCHES / "logs" / "production.log"
SCHEDULE_PATH = paths.CONTENT / "bank_schedule_30.json"

PROJECT = "TestCity 3M"
TARGET_TOTAL = 3_000_000
TARGET_BATCHES = 30
BATCH_TARGET = 100_000
SHARD_SIZE = 5_000
SHARDS_PER_BATCH = 20


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def round_dir_name(batch: Any) -> str:
    """`1` -> `round-01`, `pilot` -> `round-pilot` (the layout `bank_schedule_30.json` uses)."""
    text = str(batch)
    return f"round-{int(text):02d}" if text.isdigit() else f"round-{text}"


def batch_dir(batch: Any) -> Path:
    return BATCHES / round_dir_name(batch)


def schedule() -> dict:
    """The 30 x 100 000 plan from `content/bank_schedule_30.json` (falls back to defaults)."""
    payload = read_json(SCHEDULE_PATH, {})
    if not isinstance(payload, dict) or not payload:
        return {"total_target": TARGET_TOTAL, "rounds": TARGET_BATCHES,
                "questions_per_round": BATCH_TARGET, "shard_size": SHARD_SIZE,
                "shards_per_round": SHARDS_PER_BATCH}
    return {
        "total_target": int(payload.get("total_target") or TARGET_TOTAL),
        "rounds": int(payload.get("rounds") or TARGET_BATCHES),
        "questions_per_round": int(payload.get("questions_per_round") or BATCH_TARGET),
        "shard_size": int(payload.get("shard_size") or SHARD_SIZE),
        "shards_per_round": int(payload.get("shards_per_round") or SHARDS_PER_BATCH),
        "school_target": payload.get("school_target"),
        "certificate_target": payload.get("certificate_target"),
    }


def default_state(batch: Any = 1) -> dict:
    return {
        "project": PROJECT,
        "batch": batch,
        "batch_target": BATCH_TARGET,
        "batch_total": TARGET_BATCHES,
        "target_total": TARGET_TOTAL,
        "current_subject": None,
        "current_grade": None,
        "current_book": None,
        "current_topic": None,
        "last_completed_execution_unit": None,
        "next_execution_unit": None,
        "candidate_count": 0,
        "verified_count": 0,
        "approved_count": 0,
        "released_count": 0,
        "target_counted": 0,
        "last_successful_commit": None,
        "status": "IN_PROGRESS",
        "blockers": [],
        "shard": {"size": SHARD_SIZE, "per_batch": SHARDS_PER_BATCH},
        "updated_at": now(),
    }


def load_state() -> dict:
    payload = read_json(STATE_PATH, None)
    if not isinstance(payload, dict):
        return default_state()
    state = default_state(payload.get("batch", 1))
    state.update(payload)
    state["status"] = str(state.get("status") or "IN_PROGRESS")
    state["blockers"] = list(state.get("blockers") or [])
    return state


def save_state(state: dict) -> Path:
    payload = dict(state)
    payload["updated_at"] = now()
    payload["project"] = PROJECT
    return write_json_atomic(STATE_PATH, payload)


def log(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(f"{now()} {message}\n")
        handle.flush()


def plan_path(batch: Any) -> Path:
    return batch_dir(batch) / "plan.json"


def load_plan(batch: Any) -> dict:
    payload = read_json(plan_path(batch), None)
    return payload if isinstance(payload, dict) else {}


def save_plan(batch: Any, plan: dict) -> Path:
    return write_json_atomic(plan_path(batch), plan)


def coverage_path(batch: Any) -> Path:
    return batch_dir(batch) / "coverage.json"


def load_coverage(batch: Any) -> dict:
    payload = read_json(coverage_path(batch), None)
    if not isinstance(payload, dict):
        payload = {"algorithms": {}, "gaps": [], "updated_at": now()}
    payload.setdefault("algorithms", {})
    payload.setdefault("gaps", [])
    return payload


def save_coverage(batch: Any, coverage: dict) -> Path:
    coverage["updated_at"] = now()
    return write_json_atomic(coverage_path(batch), coverage)


def manifest_path(batch: Any) -> Path:
    return batch_dir(batch) / "manifest.json"


def load_manifest(batch: Any, shard_size: int = SHARD_SIZE) -> dict:
    payload = read_json(manifest_path(batch), None)
    if not isinstance(payload, dict):
        payload = {"batch": batch, "target": BATCH_TARGET, "shard_size": shard_size,
                   "shards": [], "released": 0, "created_at": now()}
    payload.setdefault("shards", [])
    payload.setdefault("released", 0)
    return payload


def save_manifest(batch: Any, manifest: dict) -> Path:
    manifest["updated_at"] = now()
    return write_json_atomic(manifest_path(batch), manifest)


__all__ = [
    "BATCHES",
    "BATCH_TARGET",
    "KEY_INDEX",
    "LOG_PATH",
    "PROJECT",
    "SCHEDULE_PATH",
    "SHARD_SIZE",
    "SHARDS_PER_BATCH",
    "STATE_PATH",
    "TARGET_BATCHES",
    "TARGET_TOTAL",
    "batch_dir",
    "default_state",
    "round_dir_name",
    "schedule",
    "load_coverage",
    "load_manifest",
    "load_plan",
    "load_state",
    "log",
    "now",
    "save_coverage",
    "save_manifest",
    "save_plan",
    "save_state",
]
