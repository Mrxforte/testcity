"""Build reusable tests from the generated bank (topic / book / exam shapes).

    python content/tools/build_tests.py --subject matematika --per-topic 10

Prints and records a summary (`content/<fan>/generated/tests.summary.json`); the
test sets themselves are built on demand by `application.assessment.question_filter`
so the same bank serves every screen without copies.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from contentlib import jsonio, paths  # noqa: E402
from application.assessment import question_filter as qf  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build topic/book/exam tests")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--per-topic", type=int, default=10)
    parser.add_argument("--per-book-topic", type=int, default=5)
    parser.add_argument("--limit-topics", type=int, default=0, help="0 = hammasi")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    items_path = paths.CONTENT / args.subject / "generated" / "items.jsonl"
    items = list(jsonio.read_jsonl(items_path))
    if not items:
        print(f"{items_path}: savollar yo'q")
        return 1

    topics = sorted({str(item.get("topic", "")) for item in items if item.get("topic")})
    if args.limit_topics:
        topics = topics[: args.limit_topics]
    tests = [qf.topic_test(items, topic, per_test=args.per_topic).to_dict() for topic in topics]
    books = sorted({str(item["evidence"]["book"]) for item in items if item.get("evidence")})
    book_tests = [qf.book_test(items, book, per_topic=args.per_book_topic).to_dict()
                  for book in books[: args.limit_topics or None]]
    exam = qf.exam_test(items, "DTM", main_subject=args.subject,
                        second_subject=args.subject).to_dict()

    summary = {
        "subject": args.subject,
        "items": len(items),
        "topics": len(topics),
        "topic_tests": len(tests),
        "topic_test_full": sum(1 for test in tests if test["count"] >= args.per_topic),
        "book_tests": len(book_tests),
        "exam": {"count": exam["count"], "max_score": exam["meta"]["max_score"],
                 "missing": exam["meta"]["missing"]},
        "shortages": [test["meta"] for test in tests if test["count"] < args.per_topic][:10],
    }
    out = paths.CONTENT / args.subject / "generated" / "tests.summary.json"
    jsonio.write_json(out, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
