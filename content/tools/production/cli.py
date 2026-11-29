"""Command line entry point for the resumable production pipeline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import VERSION
from .approval import load_approvals, add_keys
from .audit import all_batch_counts, audit_batch, batch_counts
from .engine import (DEFAULT_UNIT_SIZE, algorithm_codes, ensure_plan, load_candidates,
                     next_runnable_index, next_unit_index, run_unit, seed_existing)
from .index import KeyIndex
from .keys import item_key
from .packaging import export_bank, export_book_banks, package, publish, shard_summary
from . import state as state_module
from .state import (BATCHES, BATCH_TARGET, SHARD_SIZE, TARGET_TOTAL, batch_dir,
                    load_coverage, load_plan, load_state, log, now, save_plan, save_state)
from .storage import StorageError, disk_free_mb, read_json, write_json_atomic

STATUSES = ("IN_PROGRESS", "COMPLETE", "BLOCKED_SOURCE_COVERAGE",
            "BLOCKED_AWAITING_APPROVAL", "STOPPED")


def _emit(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=1))


def _subjects(args: argparse.Namespace, state: dict) -> list[str]:
    if args.subjects:
        return [part.strip() for part in args.subjects.split(",") if part.strip()]
    stored = state.get("subjects")
    if isinstance(stored, list) and stored:
        return [str(item) for item in stored]
    return ["matematika"]


def _refresh_state(batch: Any, *, status: str | None = None,
                   commit: str | None = None) -> dict:
    state = load_state()
    counts = batch_counts(batch)
    state["batch"] = batch
    state["round"] = state_module.round_dir_name(batch)
    state.update({key: counts[key] for key in
                  ("candidate_count", "verified_count", "approved_count", "released_count")})
    state["target_counted"] = counts["released_count"]
    state["current_grade"] = _current_grade(batch)
    # The release gate is reported separately from the run status: verified work can
    # still be generated while nothing may be released without an editor.
    state["gate"] = ("APPROVAL_REQUIRED" if counts["verified_count"] and
                     not counts["approved_count"] else None)
    state["blockers"] = _gate_blockers(batch, counts)
    if status:
        state["status"] = status
    if commit:
        state["last_successful_commit"] = commit
    save_state(state)
    return state


def _gate_blockers(batch: Any, counts: dict) -> list[str]:
    """A pending editorial approval is always visible in the checkpoint."""
    if counts["verified_count"] and not counts["approved_count"]:
        return [f"release gate: {counts['verified_count']} verified candidates await editorial "
                f"approval (content/batches/{state_module.round_dir_name(batch)}/approvals.json)"]
    return []


def _current_grade(batch: Any) -> int | None:
    rows = load_candidates(batch)
    grades = sorted({int(row.get("grade") or 0) for row in rows} - {0})
    return grades[0] if len(grades) == 1 else (grades[0] if grades else None)


def _cursor(batch: Any, plan: dict, index: int | None, report: dict | None) -> dict:
    state = load_state()
    if report:
        state["current_subject"] = report.get("subject")
        state["current_book"] = (report.get("books") or [None])[0]
        state["current_topic"] = (report.get("topics") or [None])[0]
        state["last_completed_execution_unit"] = {
            "unit": index, "algorithm": report.get("algorithm"),
            "subject": report.get("subject"), "verified": report.get("verified"),
            "rejected": report.get("rejected"), "finished_at": now(),
        }
    upcoming = next_runnable_index(batch, plan)
    codes = plan.get("codes") or []
    state["next_execution_unit"] = {
        "unit": upcoming,
        "algorithm": (codes[upcoming % len(codes)]["code"] if upcoming is not None and codes else None),
        "command": f"python -m content.tools.production run --batch {batch}",
    } if upcoming is not None else None
    save_state(state)
    return state


def _guard_disk(min_free_mb: float) -> None:
    free = disk_free_mb(BATCHES if BATCHES.exists() else Path("."))
    if free < min_free_mb:
        raise SystemExit(f"Bo'sh joy yetarli emas: {free} MB < {min_free_mb} MB")


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state()
    batch = args.batch if args.batch is not None else state.get("batch", 1)
    payload: dict[str, Any] = {
        "version": VERSION,
        "state": state,
        "batches": all_batch_counts(),
    }
    try:
        payload["batch"] = batch_counts(batch)
        payload["plan"] = {"units": len((load_plan(batch).get("codes") or [])),
                           "unit_size": load_plan(batch).get("unit_size")}
        payload["approvals"] = load_approvals(batch).count
    except StorageError as exc:  # a batch that was never started
        payload["batch_error"] = str(exc)
    if args.commit:
        state["last_successful_commit"] = args.commit
        save_state(state)
        payload["recorded_commit"] = args.commit
    _emit(payload)
    return 0


def _execute(batch: Any, args: argparse.Namespace, units: int) -> dict:
    _guard_disk(args.min_free_mb)
    state = load_state()
    subjects = _subjects(args, state)
    plan = ensure_plan(batch, subjects, unit_size=args.unit_size,
                       shard_size=args.shard_size, allow_generic=args.allow_generic,
                       allow_legacy=args.allow_legacy)
    state["subjects"] = subjects
    state["status"] = "IN_PROGRESS"
    save_state(state)
    keys = KeyIndex()
    duplicates = seed_existing(batch)
    executed: list[dict] = []
    for _ in range(max(0, units)):
        index = next_unit_index(batch, plan)
        if index is None:
            break
        if args.dry_run:
            codes = plan.get("codes") or []
            executed.append({"unit": index, "algorithm": codes[index % len(codes)]["code"],
                             "dry_run": True})
            break
        report = run_unit(batch, index, plan, keys, duplicates,
                          allow_generic=args.allow_generic)
        executed.append(report)
        _cursor(batch, plan, index, report)
        _refresh_state(batch)
        log(f"unit {index} {report['algorithm']}: verified={report['verified']} "
            f"rejected={report['rejected']} gap={report['gap']}")
    packaged = package(batch, shard_size=plan.get("shard_size") or args.shard_size,
                       allow_partial=args.allow_partial_shard, dry_run=args.dry_run)
    counts = batch_counts(batch)
    status = _status_for(batch, plan, counts, args)
    state = _refresh_state(batch, status=status)
    _cursor(batch, plan, next_unit_index(batch, plan), None)
    payload = {"command": "run", "batch": batch, "units": executed, "packaging": packaged,
               "counts": counts, "status": status,
               "state_file": str((BATCHES / "PRODUCTION_STATE.json"))}
    _emit(payload)
    return payload


def _status_for(batch: Any, plan: dict, counts: dict, args: argparse.Namespace) -> str:
    """Run status only ? a pending editorial approval is a gate, not a blockage."""
    if counts["released_count"] >= BATCH_TARGET:
        return "COMPLETE"
    coverage = load_coverage(batch)
    slots = coverage.get("algorithms") or {}
    codes = [entry["code"] for entry in plan.get("codes") or []]
    exhausted = [code for code in codes if slots.get(code, {}).get("gap")]
    if codes and len(exhausted) == len(codes):
        return "BLOCKED_SOURCE_COVERAGE"
    if counts["verified_count"] >= BATCH_TARGET and not counts["approved_count"]:
        return "BLOCKED_AWAITING_APPROVAL"
    return "IN_PROGRESS"


def cmd_run(args: argparse.Namespace) -> int:
    batch = args.batch if args.batch is not None else load_state().get("batch", 1)
    _execute(batch, args, args.units)
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    state = load_state()
    batch = args.batch if args.batch is not None else state.get("batch", 1)
    next_unit = state.get("next_execution_unit") or {}
    print(f"resume: batch {batch}, keyingi birlik {next_unit.get('unit')} "
          f"({next_unit.get('algorithm')})", file=sys.stderr)
    _execute(batch, args, args.units)
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    state = load_state()
    batch = args.batch if args.batch is not None else state.get("batch", 1)
    subjects = [part.strip() for part in args.subjects.split(",") if part.strip()] or None
    report = audit_batch(batch, subjects=subjects)
    if args.out:
        write_json_atomic(Path(args.out), report)
    _emit(report)
    return 0 if report["ok"] else 1


def cmd_run_all(args: argparse.Namespace) -> int:
    state = load_state()
    batch = args.batch if args.batch is not None else state.get("batch", 1)
    subjects = _subjects(args, state)
    plan = ensure_plan(batch, subjects, unit_size=args.unit_size,
                       shard_size=args.shard_size, allow_generic=args.allow_generic,
                       allow_legacy=args.allow_legacy)
    codes = plan.get("codes") or []
    keys = KeyIndex()
    duplicates = seed_existing(batch)
    executed: list[dict] = []
    empty_streak = 0
    stop_reason = "UNIT_BUDGET"
    _guard_disk(args.min_free_mb)
    for _ in range(max(1, args.max_units)):
        coverage = load_coverage(batch)
        slots = coverage.get("algorithms") or {}
        index = next_unit_index(batch, plan)
        if index is None:
            stop_reason = "NO_UNITS_LEFT"
            break
        code = codes[index % len(codes)]["code"]
        if slots.get(code, {}).get("gap"):
            plan.setdefault("skipped", []).append(index)
            save_plan(batch, plan)
            continue
        report = run_unit(batch, index, plan, keys, duplicates,
                          allow_generic=args.allow_generic)
        executed.append(report)
        _cursor(batch, plan, index, report)
        _refresh_state(batch)
        log(f"run-all unit {index} {code}: verified={report['verified']} "
            f"rejected={report['rejected']}")
        empty_streak = 0 if report["verified"] else empty_streak + 1
        if empty_streak >= max(3, len(codes)):
            stop_reason = "SOURCE_COVERAGE"
            break
        package(batch, shard_size=plan.get("shard_size") or args.shard_size,
                allow_partial=args.allow_partial_shard)
        counts = batch_counts(batch)
        if counts["verified_count"] >= BATCH_TARGET:
            stop_reason = "BATCH_TARGET"
            break
    packaged = package(batch, shard_size=plan.get("shard_size") or args.shard_size,
                       allow_partial=args.allow_partial_shard, dry_run=args.dry_run)
    counts = batch_counts(batch)
    if stop_reason in ("SOURCE_COVERAGE", "NO_UNITS_LEFT"):
        status = "BLOCKED_SOURCE_COVERAGE"
    elif counts["released_count"] >= BATCH_TARGET:
        status = "COMPLETE"
    elif counts["verified_count"] >= BATCH_TARGET and not counts["approved_count"]:
        status = "BLOCKED_AWAITING_APPROVAL"
    else:
        status = "IN_PROGRESS"
    if status == "BLOCKED_AWAITING_APPROVAL":
        blockers = ["editorial approval required: "
                    f"content/batches/{state_module.round_dir_name(batch)}/approvals.json"]
    elif status == "BLOCKED_SOURCE_COVERAGE":
        blockers = ["source coverage exhausted for the planned algorithms"]
    elif counts["verified_count"] and not counts["approved_count"]:
        blockers = [f"release gate: {counts['verified_count']} verified candidates await "
                    f"editorial approval (content/batches/"
                    f"{state_module.round_dir_name(batch)}/approvals.json)"]
    else:
        blockers = []
    state = _refresh_state(batch, status=status)
    state["blockers"] = blockers or state["blockers"]
    save_state(state)
    _emit({"command": "run-all", "batch": batch, "stop_reason": stop_reason,
           "units": len(executed), "packaging": packaged, "counts": counts,
           "status": status, "blockers": blockers})
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    state = load_state()
    batch = args.batch if args.batch is not None else state.get("batch", 1)
    out = Path(args.out) if args.out else None
    payload: dict[str, Any] = {"command": "export", "batch": batch}
    if args.layout in ("subject", "both"):
        payload["subject_layout"] = export_bank(batch, out)
    if args.layout in ("book", "both"):
        banks_out = Path(args.banks_out) if args.banks_out else None
        payload["book_layout"] = export_book_banks(batch, banks_out)
    _emit(payload)
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    out = Path(args.out) if args.out else None
    _emit({"command": "publish", **publish(out)})
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    batch = args.batch if args.batch is not None else load_state().get("batch", 1)
    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"{path}: approval fayli topilmadi")
    keys: list[str] = []
    if path.suffix == ".jsonl":
        from .storage import read_jsonl
        for row in read_jsonl(path):
            keys.append(str(row.get("item_key") or item_key(row)))
    else:
        payload = read_json(path, [])
        if isinstance(payload, dict):
            keys = [str(key) for key in payload.get("approved") or []]
        elif isinstance(payload, list):
            keys = [str(entry.get("item_key") if isinstance(entry, dict) else entry)
                    for entry in payload]
    verified = {item_key(row) for row in load_candidates(batch)}
    accepted = [key for key in keys if key in verified]
    rejected = [key for key in keys if key not in verified]
    approval = add_keys(batch, accepted, approver=args.approver, notes=args.notes or "")
    packaged = package(batch, shard_size=args.shard_size,
                       allow_partial=args.allow_partial_shard) if args.package else None
    counts = batch_counts(batch)
    _refresh_state(batch)
    _emit({"command": "approve", "batch": batch, "approver": args.approver,
           "submitted": len(keys), "accepted": len(accepted),
           "unknown_or_unverified": rejected[:20], "approvals_total": approval.count,
           "packaging": packaged, "counts": counts})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m content.tools.production",
                                     description="TestCity 3M production pipeline")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--batch", default=None, help="batch id (default: state batch)")
    common.add_argument("--subjects", default="", help="comma separated subject codes")
    common.add_argument("--unit-size", type=int, default=DEFAULT_UNIT_SIZE)
    common.add_argument("--shard-size", type=int, default=SHARD_SIZE)
    common.add_argument("--allow-generic", action="store_true",
                        help="also use keyword/structure algorithms (-facts/-topics)")
    common.add_argument("--allow-legacy", action="store_true",
                        help="also use builders that fail the source/distractor checks")
    common.add_argument("--allow-partial-shard", action="store_true",
                        help="pilot: write a shard smaller than --shard-size")
    common.add_argument("--min-free-mb", type=float, default=200.0)
    common.add_argument("--dry-run", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", parents=[common], help="real counts + checkpoint")
    status.add_argument("--commit", default="", help="record this commit in the state file")
    status.set_defaults(func=cmd_status)

    run = sub.add_parser("run", parents=[common], help="execute N units of a batch")
    run.add_argument("--units", type=int, default=1)
    run.set_defaults(func=cmd_run)

    resume = sub.add_parser("resume", parents=[common], help="continue from the checkpoint")
    resume.add_argument("--units", type=int, default=1)
    resume.set_defaults(func=cmd_resume)

    audit = sub.add_parser("audit", parents=[common], help="verify shards and coverage")
    audit.add_argument("--out", default="")
    audit.set_defaults(func=cmd_audit)

    run_all = sub.add_parser("run-all", parents=[common], help="loop units until blocked")
    run_all.add_argument("--max-units", type=int, default=50)
    run_all.set_defaults(func=cmd_run_all)

    export = sub.add_parser("export", parents=[common],
                            help="bank fayllari: fan bo'yicha JSON + kitob bo'yicha ndjson.xz")
    export.add_argument("--layout", default="both", choices=["subject", "book", "both"],
                        help="subject: <fan>.json; book: <kitob>.ndjson.xz + manifest; both (default)")
    export.add_argument("--out", default="", help="subject eksporti papkasi (default: <round>/export)")
    export.add_argument("--banks-out", default="", help="kitob arxivlari papkasi (default: <round>/export/banks)")
    export.set_defaults(func=cmd_export)

    publish_cmd = sub.add_parser("publish", parents=[common],
                                 help="tozalangan fan bankini yozish (published/<fan>.json)")
    publish_cmd.add_argument("--out", default="", help="boshqa papka (default: batches/published)")
    publish_cmd.set_defaults(func=cmd_publish)

    approve = sub.add_parser("approve", parents=[common], help="editorial approval inbox")
    approve.add_argument("--file", required=True, help="JSON/JSONL of approved item keys")
    approve.add_argument("--approver", required=True)
    approve.add_argument("--notes", default="")
    approve.add_argument("--package", action="store_true", help="pack shards right after")
    approve.set_defaults(func=cmd_approve)
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    BATCHES.mkdir(parents=True, exist_ok=True)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
