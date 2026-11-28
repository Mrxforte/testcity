"""Build versioned, compressed, SQL-free question banks for TestCity.

Input: existing content/tools/generate_items.py JSONL; output: independently
loadable book/grade partitions, XZ compressed NDJSON, and integrity manifests.
No Django, SQL, database, or server connection is used.

  python content/tools/build_question_bank.py --subject matematika \
      --input content/matematika/generated/items.jsonl \
      --output content/matematika/banks --batch-size 5000

Only grades 5..11 are accepted. This command does not generate new questions:
it safely packages already generated, sourced and validated candidates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import re
from collections import Counter
from pathlib import Path

from itemgen.bank_quality import quality_issues
from itemgen.premium_quality import audit as premium_audit
from itemgen.source_integrity import validate_school_filters

GRADES = set(range(5, 12))
MATCHING_ANSWER = re.compile(r"^1-[A-D],\s*2-[A-D],\s*3-[A-D],\s*4-[A-D]$")
ALLOWED_DIFFICULTIES = {"easy", "medium", "hard"}
ALLOWED_FORMATS = {"mcq4", "matching_mcq4"}


def slug(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip().lower())
    return cleaned.strip("-")[:110] or "unknown-book"


def item_id(record: dict) -> str:
    canonical = {key: record.get(key) for key in
                 ("subject", "grade", "algorithm", "question", "options", "answer_index")}
    raw = json.dumps(canonical, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate(record: dict, subject: str) -> str | None:
    if record.get("subject") != subject:
        return "subject_mismatch"
    grade = record.get("grade")
    if type(grade) is not int or grade not in GRADES:
        return "grade_not_5_to_11"
    if not str(record.get("question") or "").strip() or len(str(record["question"])) < 15:
        return "invalid_question"
    options = record.get("options")
    if not isinstance(options, list) or len(options) != 4:
        return "invalid_options"
    normalized = [str(o).strip().casefold() for o in options]
    if not all(normalized) or len(set(normalized)) != 4:
        return "duplicate_or_blank_options"
    answer_index = record.get("answer_index")
    if type(answer_index) is not int or not 0 <= answer_index < 4:
        return "invalid_answer_index"
    if not str(record.get("explanation") or "").strip():
        return "missing_explanation"
    if record.get("difficulty") not in ALLOWED_DIFFICULTIES:
        return "invalid_difficulty"
    evidence = record.get("evidence")
    if not isinstance(evidence, dict) or not evidence.get("book") or not evidence.get("quote"):
        return "missing_book_evidence"
    if len(str(evidence["quote"]).strip()) < 12 or type(evidence.get("page")) is not int or evidence["page"] < 1:
        return "invalid_evidence_page_or_quote"
    if not str(record.get("algorithm") or "").strip():
        return "missing_algorithm"
    fmt = record.get("item_format") or "mcq4"
    if fmt not in ALLOWED_FORMATS:
        return "unsupported_format"
    if str(record["algorithm"]).endswith("-matching"):
        # Verify matching answer syntax and bijection for all four options.
        permutations = []
        for option in options:
            if not MATCHING_ANSWER.fullmatch(str(option)):
                return "matching_syntax_invalid"
            parts = [pair.strip().split("-")[1] for pair in str(option).split(",")]
            if set(parts) != set("ABCD"):
                return "matching_non_bijective"
            permutations.append(tuple(parts))
        if len(set(permutations)) != 4:
            return "matching_duplicate_permutations"
    return None


def build(subject: str, source: Path, destination: Path, batch_size: int = 5000,
          limit: int = 0, strict_quality: bool = True,
          premium: bool = False) -> dict:
    if not source.is_file():
        raise FileNotFoundError(source)
    if batch_size < 1 or batch_size > 100000:
        raise ValueError("batch-size must be in 1..100000")
    if not re.fullmatch(r"[a-z][a-z0-9-]*", subject):
        raise ValueError("Invalid subject slug")
    # Safety: never clobber already packaged data, even on interrupted runs.
    destination.mkdir(parents=True, exist_ok=True)
    manifest_path = destination / "manifest.json"
    if manifest_path.exists() or list(destination.glob("*.ndjson.xz")):
        raise FileExistsError("Bank output already exists. Use a NEW output directory for each batch.")

    seen = set()
    rejection_counts: Counter[str] = Counter()
    counters: Counter[tuple] = Counter()
    writers = {}
    metadata = {}
    accepted = 0
    try:
        with source.open("r", encoding="utf-8") as input_stream:
            for line_number, line in enumerate(input_stream, 1):
                if limit and accepted >= limit:
                    break
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("not an object")
                except (json.JSONDecodeError, ValueError):
                    rejection_counts["invalid_json"] += 1
                    continue
                error = validate(row, subject)
                if error:
                    rejection_counts[error] += 1
                    continue
                quality = quality_issues(row, strict_numeric=strict_quality)
                if quality:
                    for issue in quality:
                        rejection_counts["quality_" + issue] += 1
                    continue
                if premium:
                    gate = premium_audit(row)
                    gate["errors"].extend(validate_school_filters(row))
                    if gate["errors"]:
                        for issue in gate["errors"]:
                            rejection_counts["premium_" + issue] += 1
                        continue
                    # The premium pack is not a VERIFIED release until an
                    # independent subject reviewer explicitly signs it.
                    if row.get("review_status") != "VERIFIED" or not row.get("independent_review"):
                        rejection_counts["premium_not_independently_verified"] += 1
                        continue
                key = item_id(row)
                if key in seen:
                    rejection_counts["duplicate"] += 1
                    continue
                seen.add(key)
                grade = row["grade"]
                book = slug(str(row["evidence"]["book"]))
                group = (grade, book)
                index = counters[group] // batch_size + 1
                name = f"g{grade}-{book}-part{index:04d}.ndjson.xz"
                if name not in writers:
                    path = destination / name
                    writers[name] = lzma.open(path, "wt", encoding="utf-8")
                    metadata[name] = {"archive": name, "grade": grade,
                                      "book": row["evidence"]["book"],
                                      "count": 0, "raw_sha256": hashlib.sha256(),
                                      "algorithms": Counter(), "formats": Counter()}
                payload = dict(row)
                payload["bank_item_id"] = key
                payload["item_format"] = ("matching_mcq4" if
                    str(row["algorithm"]).endswith("-matching") else row.get("item_format", "mcq4"))
                raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
                writers[name].write(raw)
                info = metadata[name]
                info["raw_sha256"].update(raw.encode("utf-8"))
                info["count"] += 1
                info["algorithms"][str(row["algorithm"])] += 1
                info["formats"][payload["item_format"]] += 1
                counters[group] += 1
                accepted += 1
    finally:
        for writer in writers.values():
            writer.close()
    archives = []
    for name in sorted(metadata):
        info = metadata[name]
        archives.append({
            "archive": name, "grade": info["grade"], "book": info["book"],
            "count": info["count"], "raw_sha256": info["raw_sha256"].hexdigest(),
            "archive_bytes": (destination / name).stat().st_size,
            "algorithms": dict(info["algorithms"]), "formats": dict(info["formats"]),
        })
    result = {"schema_version": 1, "subject": subject, "grades": sorted(GRADES),
              "accepted": accepted, "rejected": dict(rejection_counts),
              "archives": archives, "no_database": True,
              "premium_release": premium, "quality_status": "VERIFIED" if premium else "CANDIDATE",
              "verified_count": accepted if premium else 0,
              "counted_toward_3m": accepted if premium else 0}
    # Only finalized archives are visible to a future importer.
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--premium-release", action="store_true",
                        help="Require strict provenance, balanced choices and independently reviewed VERIFIED items")
    parser.add_argument("--no-strict-quality", action="store_true",
                        help="disable optional numeric plausibility gates")
    args = parser.parse_args()
    result = build(args.subject, args.input, args.output, args.batch_size, args.limit, strict_quality=not args.no_strict_quality,
                   premium=args.premium_release)
    print(json.dumps({"subject": result["subject"], "accepted": result["accepted"],
        "rejected": result["rejected"], "parts": len(result["archives"])},
        ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
