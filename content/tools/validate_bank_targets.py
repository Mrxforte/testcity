"""Validate 3M bank targets and optional released-bank manifests (SQL-free).

python content/tools/validate_bank_targets.py
python content/tools/validate_bank_targets.py --manifest-root content/released_banks

Approved item counts are based on unique IDs in audited VERIFIED manifests,
never on claimed quotas or source objects. No server access.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]
PLAN = CONTENT / "bank_targets_3m.json"


def validate_plan(data: dict) -> dict:
    tracks = data["tracks"]
    ids = [x["code"] for x in tracks]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate track identifiers")
    if "tarix" not in data["exclude_subjects"]:
        raise ValueError("History must be excluded from this target")
    if data["allowed_school_grades"] != list(range(5, 12)):
        raise ValueError("Only Grades 5 to 11 are in scope")
    total = sum(x["target"] for x in tracks)
    if total != 3_000_000 or total != data["goal_unique_verified_items"]:
        raise ValueError(f"Track quota sum mismatch: {total}")
    size = data["default_batch_size"]
    shard = data["shard_size"]
    if size <= 0 or shard <= 0 or size % shard:
        raise ValueError("Batch must divide into equal positive shards")
    if any(t["target"] <= 0 or t["target"] % shard for t in tracks):
        raise ValueError("Every track target must be a multiple of shard_size")
    return {
        "goal": total, "tracks": len(tracks),
        "batches_at_default_size": total // size,
        "shards": total // shard,
        "track_targets": {x["code"]: x["target"] for x in tracks},
        "note": "All numbers are goals, not bank inventory."
    }


def audit_manifests(root: Path, allowed_tracks: set[str]) -> dict:
    """Only claim proven unique VERIFIED records when full ID lists exist.

    Count-only manifests are excluded. To avoid memory blowup and inventing
    certainty, a later streaming external-sort inventory must handle 3M IDs.
    """
    verified = set()
    rejected_manifest = []
    for path in sorted(root.rglob("*.manifest.json")):
        try:
            m = json.loads(path.read_text(encoding="utf-8"))
            status = m.get("status") or m.get("qa")
            ids = m.get("verified_item_ids")
            if status != "VERIFIED" or m.get("track") not in allowed_tracks:
                rejected_manifest.append({"file": str(path), "reason": "not_verified_or_unknown_track"})
                continue
            if not isinstance(ids, list) or len(ids) != int(m.get("verified_count", -1)):
                rejected_manifest.append({"file": str(path), "reason": "not_auditable_ids"})
                continue
            if not all(isinstance(i, str) and len(i) == 64 for i in ids):
                rejected_manifest.append({"file": str(path), "reason": "invalid_item_ids"})
                continue
            verified.update(ids)
        except (OSError, ValueError, TypeError) as exc:
            rejected_manifest.append({"file": str(path), "reason": "malformed_manifest"})
    return {"proven_unique_verified": len(verified),
            "excluded_manifest_count": len(rejected_manifest),
            "excluded_manifests": rejected_manifest[:20]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--manifest-root", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    result = validate_plan(plan)
    if args.manifest_root:
        result["bank_inventory"] = audit_manifests(
            args.manifest_root, {x["code"] for x in plan["tracks"]}
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
