"""No-SQL audit of TestCity's extracted textbook layers.

Checks source -> facts -> knowledge -> structure consistency. This command does
NOT generate questions, access Django, or claim semantic proof from OCR text.

Usage:
  python content/tools/audit_structured_books.py --subject matematika \
      --grades 5 6 7 8 9 10 11 --output content/matematika/banks/structured-audit.json
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]
FACT_KINDS = ("definition", "figure", "formula", "problem", "rule",
              "section", "theorem", "unit")
BAD_FRAGMENTS = ("�", "___", "rasmda o nuqta", "deyiladi. 4", "bo lagi")
GRADE = re.compile(r"^(\d+)-sinf")


def load_json(path: Path, default=None):
    if not path.is_file() or not path.stat().st_size:
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return default


def jsonl_count(path: Path) -> int:
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8") as stream:
        return sum(bool(line.strip()) for line in stream)


def audit_book(book: Path, grade: int) -> dict:
    report = {"book": book.name, "grade": grade, "issues": [],
              "facts": {}, "object_examples_to_review": []}
    base = book / "facts"
    index = load_json(base / "index.json", {})
    structure = load_json(book / "structure" / "structure.json", {})
    stats = load_json(book / "knowledge" / "stats.json", {})
    topics = load_json(book / "source" / "topics.json", [])
    if not isinstance(index, dict):
        index = {}
    if not isinstance(stats, dict):
        stats = {}
    if not isinstance(structure, dict):
        structure = {}
    if not isinstance(topics, list):
        topics = []
    report["topic_count"] = len(topics)
    report["empty_topic_text"] = sum(not str(x.get("text") or "").strip()
                                    for x in topics if isinstance(x, dict))
    report["pages_covered_ratio"] = structure.get("coverage", {}).get("page_coverage")
    report["knowledge_entities"] = jsonl_count(book / "knowledge" / "entities.jsonl")
    report["knowledge_relations"] = jsonl_count(book / "knowledge" / "relations.jsonl")
    report["knowledge_seeds"] = jsonl_count(book / "knowledge" / "seeds.jsonl")
    report["knowledge_quiz_items"] = jsonl_count(book / "knowledge" / "quiz_items.jsonl")
    report["structure_chunks"] = jsonl_count(book / "structure" / "chunks.jsonl")
    for kind in FACT_KINDS:
        payload = load_json(base / f"{kind}.json", {})
        items = payload.get("items", []) if isinstance(payload, dict) else []
        report["facts"][kind] = len(items) if isinstance(items, list) else 0
        expected = index.get("kinds", {}).get(kind) if isinstance(index.get("kinds"), dict) else None
        if expected is not None and expected != report["facts"][kind]:
            report["issues"].append(f"{kind}: index count {expected} != file count {report['facts'][kind]}")
        if not isinstance(items, list):
            continue
        for ix, item in enumerate(items):
            if not isinstance(item, dict):
                report["issues"].append(f"{kind}/{ix}: invalid object")
                continue
            ref = f"{kind}/{ix}"
            quote = str(item.get("evidence") or "").strip()
            if (item.get("book") != book.name or item.get("grade") != grade
                or not isinstance(item.get("page"), int) or item.get("page", 0) < 1):
                report["issues"].append(f"{ref}: wrong book/grade/page")
            problems = []
            if len(quote) < 12:
                problems.append("short_quote")
            if any(s in quote.lower() for s in BAD_FRAGMENTS):
                problems.append("ocr_fragment")
            if kind == "theorem" and str(item.get("name", "")).lower() == "natija":
                problems.append("classification_likely_not_theorem")
            if kind == "problem" and len(str(item.get("prompt") or "").strip()) < 20:
                problems.append("truncated_problem")
            if kind == "definition":
                term = str(item.get("term") or "").strip()
                if len(term) < 4 or term[0:1].isdigit() or term.lower().startswith("deyiladi"):
                    problems.append("invalid_term")
            if problems and len(report["object_examples_to_review"]) < 30:
                report["object_examples_to_review"].append({
                    "object": ref, "page": item.get("page"), "reason": problems,
                    "snippet": quote[:140],
                })
    if report["empty_topic_text"]:
        report["issues"].append(
            f"{report['empty_topic_text']} topic(s) have no source text")
    if report["knowledge_entities"] != stats.get("entities", report["knowledge_entities"]):
        report["issues"].append("entity count differs from knowledge/stats.json")
    if report["structure_chunks"] != structure.get("chunks", {}).get("count", report["structure_chunks"]):
        report["issues"].append("chunk count differs from structure/structure.json")
    if report["knowledge_seeds"] and report["empty_topic_text"]:
        report["issues"].append("seed-to-topic assignment requires manual review: empty topics exist")
    report["raw_fact_total"] = sum(report["facts"].values())
    report["eligible_for_unreviewed_bank"] = False
    return report


def audit(subject: str, grades: set[int]) -> dict:
    root = CONTENT / subject / "books"
    if not root.is_dir():
        raise FileNotFoundError(root)
    books = []
    for book in sorted(root.iterdir()):
        match = GRADE.match(book.name)
        if book.is_dir() and match and int(match[1]) in grades:
            books.append(audit_book(book, int(match[1])))
    by_kind = Counter()
    for book in books:
        by_kind.update(book["facts"])
    return {
        "subject": subject, "grades": sorted(grades),
        "book_count": len(books), "raw_fact_counts": dict(by_kind),
        "raw_fact_total": sum(by_kind.values()),
        "books": books,
        "status": "AUDIT_ONLY_NOT_EDITORIALLY_VERIFIED",
        "guidance": [
            "Raw object extraction is not validation of mathematical or linguistic truth.",
            "Map each generated question to an exact object and page, then independently solve it.",
            "Do not blindly reuse the same class-level schema for all subjects.",
            "Review topic boundary overlaps and empty topic texts before assigning chapters.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--grades", type=int, nargs="+", default=list(range(5, 12)))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(args.subject, set(args.grades))
    data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data, encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "books"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
