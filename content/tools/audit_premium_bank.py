"""Offline premium TestCity question-bank QA and filter-coverage report.

Never promotes CANDIDATE to VERIFIED. Rechecks each item for provenance,
quiz/subject format, plausible answer options, and filter metadata.

  python content/tools/audit_premium_bank.py \
      --input content/matematika/banks/g5-object-pilot-v1.jsonl \
      --output content/matematika/banks/g5-object-pilot-v1.premium-audit.json

The exact correctness of a claim must still be independently proved; static
checks cannot substitute for a solver or qualified editorial review.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from itemgen.premium_quality import audit

CONTENT = Path(__file__).resolve().parents[1]


def inspect(path: Path, *, max_examples: int = 15) -> dict:
    if not path.is_file():
        raise FileNotFoundError(path)
    counts = collections.Counter()
    errors = collections.Counter()
    warnings = collections.Counter()
    dimensions = {x: collections.Counter() for x in
                  ("subject", "grade", "book", "chapter", "topic", "direction_code",
                   "algorithm", "item_format", "review_status")}
    examples = []
    signatures = set()
    all_rows = 0
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            all_rows += 1
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("not an object")
            except (ValueError, TypeError):
                counts["invalid_json"] += 1
                continue
            report = audit(row)
            ref = row.get("evidence") if isinstance(row.get("evidence"), dict) else {}
            values = {
                "subject": row.get("subject") or "MISSING",
                "grade": str(row.get("grade") or "MISSING"),
                "book": ref.get("book") or "MISSING",
                "chapter": row.get("chapter") or "MISSING",
                "topic": row.get("topic") or "MISSING",
                "direction_code": row.get("direction_code") or "MISSING",
                "algorithm": row.get("algorithm") or "MISSING",
                "item_format": row.get("item_format") or "MISSING",
                "review_status": row.get("review_status") or "MISSING",
            }
            for key,value in values.items():
                dimensions[key][str(value)] += 1
            signature = (str(row.get("subject") or "").casefold(),
                         str(row.get("question") or "").strip().casefold())
            if signature in signatures:
                report["errors"].append("duplicate_question_text")
            else:
                signatures.add(signature)
            counts["analyzed"] += 1
            if report["errors"]:
                counts["premium_gate_rejected"] += 1
                errors.update(report["errors"])
                if len(examples) < max_examples:
                    examples.append({"line":line_no, "question":str(row.get("question",""))[:150],
                                     "errors":report["errors"],"warnings":report["warnings"]})
            else:
                counts["mechanical_candidate_pass"] += 1
            if report["warnings"]:
                counts["warnings"] += 1
                warnings.update(report["warnings"])
    return {
        "file": str(path), "raw_rows": all_rows,
        "counts": dict(counts),
        "premium_gate_errors": dict(errors),
        "distractor_warnings": dict(warnings),
        "filter_breakdown": {k: dict(v) for k,v in dimensions.items()},
        "rejected_examples": examples,
        "production_verified": 0,
        "note": "Mechanical gate is not an editorial/factual verification; never count as VERIFIED."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = inspect(args.input)
    txt = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists():
            raise FileExistsError("Refusing to overwrite existing audit report")
        args.output.write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
