"""Audit 30 non-History subject specifications versus runnable algorithms.

Usage:
    python content/tools/audit_subject_algorithms.py
    python content/tools/audit_subject_algorithms.py --json

"SPEC_ONLY" is never counted as implemented, and registered builders alone
do not establish review-ready status or question bank size.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen.registry import algorithms_for, load_subject  # noqa: E402


def audit() -> dict:
    inventory = json.loads((ROOT / "non_history_subject_inventory.json").read_text(encoding="utf-8"))
    specification = json.loads((ROOT / "subject_algorithm_specs.json").read_text(encoding="utf-8"))
    specs_by_subject: dict[str, list] = {}
    for row in specification["algorithms"]:
        specs_by_subject.setdefault(row["subject"], []).append(row)
    results = []
    for subject in inventory["subjects"]:
        code = subject["code"]
        errors = []
        try:
            load_subject(code)
            algorithms = algorithms_for(code)
        except (ValueError, ImportError, OSError) as exc:
            errors.append(f"cannot_load: {exc}")
            algorithms = []
        spec_rows = specs_by_subject.get(code, [])
        implemented = [a for a in algorithms if callable(a.builder) and callable(a.validator)]
        # Generic cloze/topic/matching templates do not substitute for 20
        # independent subject-native assessment competencies.
        native = [a for a in implemented if not a.code.endswith(
            ("-facts", "-topics", "-matching"))]
        results.append({
            "subject": code,
            "content_books": subject.get("books", 0),
            "catalog": subject.get("catalog", False),
            "specification_count": len(spec_rows),
            "spec_only": sum(x.get("status") == "SPEC_ONLY" for x in spec_rows),
            "registered_implemented_with_validator": len(implemented),
            "subject_native_registered": len(native),
            "native_algorithm_codes": [a.code for a in native],
            "target": 20,
            "target_shortfall": max(0, 20 - len(native)),
            "complete": len(native) >= 20 and not errors,
            "errors": errors,
        })
    return {
        "source": "actual Python registry plus explicit specifications",
        "note": ("Builder presence is not proof of textbook fit, scientific correctness,"
                 " three demonstrated wrong choices, VERIFIED status or passing CI."),
        "subjects": len(results),
        "minimum_target": len(results) * 20,
        "specifications": sum(x["specification_count"] for x in results),
        "registered_native": sum(x["subject_native_registered"] for x in results),
        "subjects_meeting_native_count": sum(x["complete"] for x in results),
        "rows": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = audit()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Non-History: {report['subjects']} subjects | "
              f"{report['specifications']} specifications | "
              f"{report['registered_native']} registered native generators")
        for row in report["rows"]:
            print(f"{row['subject']:32} native={row['subject_native_registered']:3} "
                  f"target={row['target']:2} missing={row['target_shortfall']:2} "
                  f"spec_only={row['spec_only']:2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
