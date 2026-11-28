"""Offline, evidence-grounded pilot generator from structured textbook facts.

Reads content/<subject>/books/<book>/facts/{definition,formula}.json.
Never accesses SQL or Django. Generates only demonstrably solvable items;
ambiguous OCR records are rejected, not treated as VERIFIED.
Run:
 python content/tools/generate_from_objects.py --subject matematika --grade 5 --limit 100 --out /tmp/matematika-object-pilot.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRADES = range(5, 12)
# Strict deliberately: OCR noise is common in extracted schoolbooks.
EQUATION = re.compile(r"^([A-Za-z])\s*([+-])\s*(\d{1,5})\s*=\s*(\d{1,6})$")
CLEAN_TERM = re.compile(r"^[A-Za-zÀ-žʻ’' -]{4,55}$")
BLOCKED = ("rasmda", "rasmga", "deyiladi.", "misol uchun", "sahifada", "quyidagi rasm")
LETTERS = "ABCD"


def load_records(book: Path, kind: str):
    path = book / "facts" / (kind + ".json")
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("items", []) if isinstance(data, dict) else []


def evidence(fact, book: Path):
    return {"book": book.name, "page": fact["page"], "quote": fact["evidence"]}


def valid_source(fact, grade: int, book: Path) -> bool:
    return (type(fact.get("grade")) is int and fact["grade"] == grade
            and fact.get("book") == book.name and
            type(fact.get("page")) is int and fact["page"] >= 1
            and isinstance(fact.get("evidence"), str) and len(fact["evidence"].strip()) >= (12 if fact.get("kind") == "formula" else 25)
            and not any(bad in fact["evidence"].lower() for bad in ("�", "___", "  " * 3)))


def make_mcq(subject, book, fact, code, question, answer, distractors, explanation, rng,
             difficulty="medium", topic=""):
    alternatives = [str(answer)] + [str(x) for x in distractors]
    if len(alternatives) != 4 or len({x.casefold().strip() for x in alternatives}) != 4:
        return None
    rng.shuffle(alternatives)
    row = {
        "subject": subject, "algorithm": code, "grade": fact["grade"],
        "question": question, "options": alternatives,
        "answer_index": alternatives.index(str(answer)), "explanation": explanation,
        "evidence": evidence(fact, book), "difficulty": difficulty, "topic": topic,
        "competency": code, "item_format": "mcq4",
        "tags": [f"object_kind={fact['kind']}", "evidence_policy=textbook"],
    }
    return row


def formula_question(subject, book, fact, rng):
    expression = str(fact.get("expression", "")).strip()
    if expression != str(fact.get("evidence", "")).strip():
        return None  # only exact source equations; don't hallucinate provenance
    match = EQUATION.fullmatch(expression)
    if not match:
        return None
    variable, operator, offset, rhs = match.groups()
    offset, rhs = int(offset), int(rhs)
    answer = rhs - offset if operator == "+" else rhs + offset
    if answer < 0 or answer > 100000:
        return None
    wrong = [answer - 1, answer + 1, rhs + offset if operator == "+" else rhs - offset]
    wrong = [x for x in wrong if x >= 0 and x != answer]
    if len(set(wrong)) < 3:
        wrong = [answer - 2, answer + 2, answer + 3]
    wrong = [x for x in wrong if x >= 0 and x != answer]
    if len(set(wrong)) < 3:
        return None
    correct = str(answer)
    explanation = (f"{expression} tenglamada {variable} ni ajratamiz: "
                   f"{variable} = {rhs} {'-' if operator == '+' else '+'} {offset} = {answer}. "
                   "Qolgan variantlar tenglamani qanoatlantirmaydi.")
    return make_mcq(subject, book, fact, f"{subject}-object-equation",
                    f"Darslikdagi {expression} tenglamaning yechimini toping.",
                    correct, wrong[:3], explanation, rng,
                    difficulty="medium", topic="Tenglamalar")


def definition_question(subject, book, fact, pool, rng):
    term = str(fact.get("term") or "").strip()
    definition = str(fact.get("definition") or "").strip()
    if not CLEAN_TERM.fullmatch(term) or len(term.split()) > 5:
        return None
    if (len(definition) < 42 or len(definition) > 200
            or any(x in (term + " " + definition).lower() for x in BLOCKED)
            or definition != str(fact.get("evidence") or "").strip()):
        return None
    # The definition itself may mention the term. Ask for the definition
    # corresponding to the term, not for the term revealed in the quote.
    peers = [other for other in pool if other is not fact
             and valid_source(other, fact["grade"], book)
             and CLEAN_TERM.fullmatch(str(other.get("term", "")).strip())
             and str(other.get("term", "")).casefold() != term.casefold()
             and 42 <= len(str(other.get("definition", ""))) <= 200
             and not any(x in str(other.get("definition", "")).lower() for x in BLOCKED)]
    rng.shuffle(peers)
    wrong = []
    for other in peers:
        value = str(other.get("definition") or "").strip()
        if value and value.casefold() != definition.casefold() and value.casefold() not in {x.casefold() for x in wrong}:
            wrong.append(value)
        if len(wrong) == 3:
            break
    if len(wrong) < 3:
        return None
    # A secondary editor/LLM must still check the semantic relationship;
    # structural checks cannot prove that a peer definition is untrue.
    return make_mcq(subject, book, fact, f"{subject}-object-definition",
                    f"Darslikka ko‘ra «{term}» tushunchasiga qaysi ta’rif mos keladi?",
                    definition, wrong,
                    f"To‘g‘ri ta’rif: {definition} Manba: {book.name}, {fact['page']}-bet. "
                    "Boshqa ta’riflar shu kitobdagi boshqa tushunchalarga tegishli.", rng,
                    difficulty="medium", topic="Atama va ta'rif")


def generate(subject: str, grade: int, limit: int = 100, seed: str = "testcity-objects"):
    if grade not in GRADES:
        raise ValueError("Only Grades 5–11 are allowed")
    root = ROOT / subject / "books"
    if not root.is_dir():
        raise ValueError(f"No subject textbook structure: {root}")
    rng = random.Random(seed + ":" + subject + ":" + str(grade))
    rows, seen = [], set()
    stats = Counter()
    for book in sorted(root.iterdir()):
        if not book.is_dir() or not re.match(fr"^{grade}-sinf", book.name):
            continue
        for kind in ("formula", "definition"):
            facts = load_records(book, kind)
            for fact in facts:
                if len(rows) >= limit:
                    return rows, stats
                stats[f"source_{kind}"] += 1
                if not valid_source(fact, grade, book):
                    stats["rejected_source"] += 1
                    continue
                row = (formula_question(subject, book, fact, rng)
                       if kind == "formula" else
                       definition_question(subject, book, fact, facts, rng))
                if row is None:
                    stats["rejected_unsupported_or_ocr"] += 1
                    continue
                identity = hashlib.sha256(json.dumps(
                    [row["grade"], row["question"], sorted(row["options"])],
                    ensure_ascii=False).encode("utf-8")).hexdigest()
                if identity in seen:
                    stats["rejected_duplicate"] += 1
                    continue
                seen.add(identity)
                row["source_object_kind"] = kind
                row["review_status"] = "CANDIDATE"
                rows.append(row)
                stats["accepted_candidates"] += 1
    return rows, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", default="matematika")
    parser.add_argument("--grade", type=int, required=True)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--seed", default="testcity-objects")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows, stats = generate(args.subject, args.grade, args.limit, args.seed)
    if args.out.exists():
        raise FileExistsError(f"Do not overwrite an existing bank: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"subject": args.subject, "grade": args.grade,
                      "candidates": len(rows), "stats": dict(stats),
                      "path": str(args.out)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
