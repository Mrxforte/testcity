"""Offline whole-curriculum coverage audit for TestCity candidate/verified banks.

Uses the existing textbook source/topics.json, subject PROFILE.json and bank JSONL.
Never equates source facts/unsolved textbook problems with approved questions.

python content/tools/audit_question_coverage.py --subject matematika \
  --bank content/matematika/banks/g5-object-pilot-v1.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]


def coverage(subject: str, banks: list[Path]) -> dict:
    profile_path = CONTENT / subject / "PROFILE.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    eligible_grades = set(range(5, 12))
    books = sorted((CONTENT / subject / "books").glob("*"))
    expected = {}
    chapters = {}
    directions = set(d.get("code") for d in profile.get("directions", []))
    for book in books:
        if not book.is_dir():
            continue
        match = re.match(r"^(\d+)-sinf", book.name)
        if not match or int(match.group(1)) not in eligible_grades:
            continue
        payload = book / "source" / "topics.json"
        if not payload.exists():
            continue
        topics = json.loads(payload.read_text(encoding="utf-8"))
        for topic in topics:
            title = str(topic.get("title") or "").strip()
            if not title:
                continue
            key = (book.name, title)
            expected[key] = {"grade": int(match.group(1)),
                             "has_text": bool(str(topic.get("text") or "").strip()),
                             "page": topic.get("book_page"),
                             "chapter": str(topic.get("chapter") or "").strip() or "__NO_CHAPTER__"}
    counts = Counter()
    rejected = Counter()
    verified = Counter()
    seen = set()
    for path in banks:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("subject") != subject:
                    rejected["wrong_subject"] += 1
                    continue
                evidence = row.get("evidence") or {}
                key = (evidence.get("book"), row.get("topic"))
                if key not in expected:
                    rejected["unknown_book_or_topic"] += 1
                    continue
                code = row.get("direction_code")
                if code not in directions:
                    rejected["missing_or_unknown_direction_code"] += 1
                    continue
                if row.get("chapter") != expected[key]["chapter"]:
                    rejected["incorrect_chapter"] += 1
                    continue
                identity = (row.get("subject"), row.get("grade"),
                            str(row.get("question", "")).casefold().strip())
                if identity in seen:
                    rejected["duplicate_question"] += 1
                    continue
                seen.add(identity)
                counts[key] += 1
                if row.get("review_status") == "VERIFIED" and row.get("independent_review"):
                    verified[key] += 1
    total = len(expected)
    details = []
    for (book, title), props in sorted(expected.items()):
        n = counts[(book, title)]
        accepted = verified[(book, title)]
        details.append({"book": book, "grade": props["grade"],
                        "chapter":props["chapter"],"topic":title,
                        "page":props["page"],"source_text_available":props["has_text"],
                        "candidate_count":n,"verified_count":accepted})
    return {
        "subject":subject, "expected_topics":total,
        "candidate_topics_covered":sum(t["candidate_count"]>0 for t in details),
        "verified_topics_covered":sum(t["verified_count"]>0 for t in details),
        "uncovered_topics": [x for x in details if x["verified_count"] == 0],
        "unknown_or_bad_filters":dict(rejected),
        "status":"AUDIT_ONLY",
        "note":"Question coverage is counted only when true book, topic, chapter and direction metadata match registered curriculum."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--bank", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = coverage(args.subject, args.bank)
    output = json.dumps(result, ensure_ascii=False, indent=2)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists():
            raise FileExistsError("Existing coverage reports cannot be overwritten")
        args.output.write_text(output, encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="uncovered_topics"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
