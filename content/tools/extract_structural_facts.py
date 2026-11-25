"""Structure-aware fact extraction for subjects that have no dedicated extractor yet.

Subject-specific by design (RULES.md 3.5/3.6): every subject declares its own fact
kinds in ``SUBJECT_RULES`` and only those kinds are produced. The output matches the
``kind_files`` layout used by ``extract_*_facts.py``:

    facts/<kind>.json   {"book", "kind", "count", "items": [{kind, page, evidence, ...}]}
    facts/index.json    {"book", "source", "pages", "kinds": {kind: count}}

Sections come from the textbook's own table of contents (dotted leader lines), which
keeps chunk boundaries aligned with the book; ``topics.json`` is used as a fallback.

Usage:
    python content/tools/extract_structural_facts.py --subject matematika --book 5-sinf-matematika-1-qism
    python content/tools/extract_structural_facts.py --subject ingliz-tili --book 5-sinf-ingliz-tili --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

CONTENT = Path(__file__).resolve().parent.parent
PAGE_RE = re.compile(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$")
TOC_RE = re.compile(r"^\s*(\d{1,2})\s*[.)]?\s+(.{3,90}?)\s*\.{3,}\s*(\d{1,3})\s*$")
CHAPTER_RE = re.compile(r"^\s*([IVX]{1,4}|\d{1,2})\s*[-–]?\s*(?:BOB|bob)\b\.?\s*(.{0,80})$")
DOTTED = re.compile(r"\.{4,}")

MOJIBAKE = {
    "â€˜": "'", "â€™": "'", "â€œ": '"', "â€\u009d": '"', "â€“": "-", "â€”": "-",
    "Â«": '"', "Â»": '"', "Â·": ".", "Â": "",
}

# --------------------------------------------------------------------------- #
# Subject contracts: archetype + fact kinds + line patterns
# --------------------------------------------------------------------------- #
PROBLEM_KINDS = {
    "section":      {"questionable": False, "required": ["title"]},
    "definition":   {"questionable": True,  "required": ["term", "definition"]},
    "rule":         {"questionable": True,  "required": ["rule", "statement"]},
    "formula":      {"questionable": True,  "required": ["expression"]},
    "problem":      {"questionable": True,  "required": ["prompt"]},
    "unit":         {"questionable": True,  "required": ["value", "unit"]},
    "theorem":      {"questionable": True,  "required": ["name", "statement"]},
    "algorithm":    {"questionable": True,  "required": ["name", "statement"]},
    "command":      {"questionable": True,  "required": ["name", "statement"]},
    "figure":       {"questionable": True,  "required": ["caption"]},
}

LANGUAGE_KINDS = {
    "section":      {"questionable": False, "required": ["title"]},
    "vocabulary":   {"questionable": True,  "required": ["word", "translation"]},
    "grammar_rule": {"questionable": True,  "required": ["rule", "statement"]},
    "exercise":     {"questionable": True,  "required": ["task"]},
    "passage":      {"questionable": True,  "required": ["prompt"]},
    "phrase":       {"questionable": True,  "required": ["phrase"]},
    "dialogue":     {"questionable": True,  "required": ["line"]},
    "figure":       {"questionable": True,  "required": ["caption"]},
    "caption":      {"questionable": True,  "required": ["text"]},
}

SUBJECT_RULES = {
    "matematika": {
        "archetype": "problem_solving", "family": "problem",
        "kinds": {k: v for k, v in PROBLEM_KINDS.items() if k not in {"command", "algorithm"}},
    },
    "informatika": {
        "archetype": "problem_solving", "family": "problem",
        "kinds": {k: v for k, v in PROBLEM_KINDS.items() if k != "theorem"},
    },
    "ingliz-tili": {"archetype": "skill_language", "kinds": LANGUAGE_KINDS, "family": "language"},
    "rus-tili": {"archetype": "skill_language", "kinds": LANGUAGE_KINDS, "family": "language"},
}

DEFINITION_RE = re.compile(
    r"(?i)\b(deb ataladi|deb yuritiladi|deyiladi|tushuniladi|ta'rifi|ta’rifi|izohlanadi)\b"
)
PROSE_HINT = re.compile(
    r"(?i)\b(bo'lib|bo‘lib|bo‘lgan|unda|shu|ya'ni|ya’ni|demak|misol|masala|toping|hisobl.*|javob|rasmda|jadvalda|"
    r"teng|tenglik|olingan|deb|so'zlar|so‘zlar|masalan|noma'lum|noma’lum|ko'ra|ko‘ra)\b"
)

# A PDF whose font has no ToUnicode map yields glyph indexes instead of letters
# (5-sinf ingliz tili). Such text must go through OCR first (RULES.md G1).
GLYPH_CONTROL_RATIO = 0.02


def is_formula(line: str) -> bool:
    if "=" not in line or len(line) > 70 or len(line.split()) > 8:
        return False
    if PROSE_HINT.search(line):
        return False
    if not any(ch.isalpha() for ch in line):
        return False
    allowed = sum(1 for ch in line if ch.isalnum() or ch in "=+-*/^().,:%<>≤≥√²³· \u00b7")
    return allowed / len(line) >= 0.9


def is_definition(line: str) -> bool:
    return len(line) >= 25 and len(line.split()) >= 4
RULE_RE = re.compile(
    r"(?i)\b(qoida|qoidasi|xossa|xossasi|teorema|aksioma|algoritm|qonuniyat|nisbat)\b"
)
FORMULA_RE = re.compile(r"^[^<>]{1,90}?=\s*[^=]{1,60}$")
PROBLEM_RE = re.compile(r"^\s*(\d{1,3})\s*[.)]\s+(\S.{10,300})$")
PROBLEM_ANY_RE = re.compile(r"(?<![\d.,])(\d{1,3})\s*[.)]\s+(\S.{10,300})")
TASK_HINT_RE = re.compile(
    r"(?i)\b(toping|hisoblang|hisobla|aniqlang|yeching|isbotlang|tuzing|yozing|hisoblab)\b"
)
THEOREM_RE = re.compile(r"(?i)\b(teorema|aksioma|natija|natija)\b")
ALGORITHM_RE = re.compile(r"(?i)\b(algoritm|blok-sxema|qadamlar|ketma-ketlik)\b")
COMMAND_RE = re.compile(
    r"(?i)\b(buyruq|operator|funksiya|dastur|print|input|for|while|if|else|sikl|massiv|fayl)\b"
)
FIGURE_RE = re.compile(
    r"(?i)\b(rasm|chizma|jadval|diagramma|sxema|picture|photo|look at|listen|imagine|read the)\b"
)
DIALOGUE_RE = re.compile(r"^[—–-]\s*\S.{10,200}[?:]$")
CAPTION_RE = re.compile(r"^[A-ZÀ-Ý0-9„\"'][^.!?]{5,70}$")
UNIT_RE = re.compile(
    r"(?i)(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+(?:[.,]\d+)?)\s*"
    r"(mm|sm|dm|km|kg|gramm|tonna|soat|minut|sekund|bayt|bit|kb|mb|gb|%|gradus|litr|m²|m³)\b"
)
VOCAB_RE = re.compile(r"^([A-Za-zÀ-ÿ‘'ʻ\u0400-\u04FF][\w‘'ʻ\u0400-\u04FF -]{1,28}?)\s*[—–:-]\s*(.{2,60})$")
EXERCISE_RE = re.compile(
    r"(?i)^\s*(\d{1,3}\s*[.)]|exercise\s*\d*|mashq\s*\d*|topshiriq\s*\d*|задание\s*\d*|упражнение\s*\d*)"
)
PASSAGE_RE = re.compile(
    r"(?i)\b(read the (text|dialogue)|o'qing|o’qing|oqing|прочитайте|dialogue|dialog|matn|text:)\b"
)
PHRASE_RE = re.compile(r"(?i)\b(say it|repeat|takrorlang|повторите|remember|esda saqlang)\b")
TASK_VERB_RE = re.compile(
    r"(?i)\b(complete|write|read|listen|choose|match|fill in|answer|work in pairs|"
    r"discuss|describe|look and say|say|point to|circle|underline|translate|act out|"
    r"put the words|make sentences|look at|find|count|draw|colour|color|tick)\b"
)
GRAMMAR_RE = re.compile(
    r"(?i)\b(present simple|past simple|present continuous|past continuous|future simple|"
    r"present perfect|zamon|fe'l|feʼl|артикль|глагол|существительн|прилагательн|"
    r"plural|ko'plik|grammatika|grammar|remember|rule|verb|noun|adjective|pronoun|"
    r"preposition|предлог|местоимени|olmosh|article|sentence)\b"
)

MIN_EVIDENCE = 12
MAX_ITEMS_PER_KIND = 4000


def norm(text: str) -> str:
    for bad, good in MOJIBAKE.items():
        text = text.replace(bad, good)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u02bb", "'").replace("\u02bc", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip()


def split_pages(raw: str) -> list[tuple[int, str]]:
    marks = list(PAGE_RE.finditer(raw))
    pages = []
    for index, match in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
        pages.append((int(match.group(1)), raw[match.end():end]))
    return pages


def control_ratio(text: str) -> float:
    """Share of glyph-index characters: a PDF without a ToUnicode map has no letters."""
    if not text:
        return 0.0
    control = sum(1 for char in text if ord(char) < 32 and char not in "\n\r\t")
    return control / len(text)


def book_grade(book: str) -> int:
    match = re.search(r"(\d{1,2})-sinf", book) or re.match(r"(\d{1,2})", book)
    return int(match.group(1)) if match else 0


def toc_entries(pages: list[tuple[int, str]]) -> list[tuple[int, str, int]]:
    """[(number, title, book_page)] from dotted leader lines, ascending."""
    entries: dict[int, tuple[str, int]] = {}
    for _page, body in pages:
        for line in body.splitlines():
            match = TOC_RE.match(norm(line))
            if not match:
                continue
            number, title, book_page = int(match.group(1)), match.group(2).strip(), int(match.group(3))
            if not (1 <= number <= 60) or number in entries:
                continue
            if len(title) < 3 or len(title) > 90:
                continue
            entries[number] = (title, book_page)
    ordered = sorted(entries.items())
    # keep a page-ascending prefix: dotted leaders also appear in exercise lists
    kept: list[tuple[int, str, int]] = []
    for number, (title, book_page) in ordered:
        if kept and book_page < kept[-1][2]:
            continue
        kept.append((number, title, book_page))
    return kept


def locate_page(pages: list[tuple[int, str]], title: str, hint: int) -> int:
    """Find the page where ``title`` appears as a heading line (not inside the TOC)."""
    key = norm(title).lower()
    if not key:
        return hint
    fallback = None
    for page, body in pages:
        if len(DOTTED.findall(body)) >= 3:  # table-of-contents page itself
            continue
        if fallback is None and key in norm(body).lower():
            fallback = page
        for line in body.splitlines():
            head = norm(line).lower()
            if not head or len(head) > len(key) + 18:
                continue
            if head == key or head.startswith(key):
                return page
    return fallback if fallback is not None else hint


def chapters_by_page(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for page, body in pages:
        if len(DOTTED.findall(body)) >= 3:
            continue
        for line in body.splitlines():
            match = CHAPTER_RE.match(norm(line))
            if match and len(norm(line)) > 4:
                label = f"{match.group(1)} BOB"
                if not found or found[-1][1] != label:
                    found.append((page, label))
    return found


def chapter_for(page: int, chapters: list[tuple[int, str]]) -> str:
    label = ""
    for start, name in chapters:
        if page >= start:
            label = name
    return label


def sentence_of(text: str) -> str:
    text = norm(text)
    return text if len(text) <= 220 else text[:220].rsplit(" ", 1)[0]


def build_sections(pages, book: str, subject: str) -> list[dict]:
    entries = toc_entries(pages)
    chapters = chapters_by_page(pages)
    grade = book_grade(book)
    items: list[dict] = []
    if entries:
        prev_page = 0
        for number, title, book_page in entries:
            page = locate_page(pages, title, book_page)
            page = max(page, prev_page)  # keep TOC order even if a title is repeated earlier
            prev_page = page
            items.append({
                "kind": "section",
                "page": page,
                "title": title,
                "number": number,
                "chapter": chapter_for(page, chapters),
                "evidence": f"{number}. {title}",
                "book": book,
                "grade": grade,
            })
        return items
    topics_path = CONTENT / subject / "books" / book / "source" / "topics.json"
    if topics_path.exists():
        for topic in json.loads(topics_path.read_text(encoding="utf-8")):
            page = topic.get("book_page") or topic.get("page")
            title = norm(topic.get("title", ""))
            if not isinstance(page, int) or len(title) < 3:
                continue
            items.append({
                "kind": "section",
                "page": page,
                "title": title,
                "number": topic.get("number", ""),
                "chapter": norm(topic.get("chapter", "")),
                "evidence": f"{topic.get('number', '')}. {title}".strip(),
                "book": book,
                "grade": grade,
            })
    return items


def term_definition(line: str) -> tuple[str, str] | None:
    match = re.match(r"^(.{3,60}?)\s*(?:—|–|-|:)\s*(.{12,300})$", norm(line))
    if match:
        term = match.group(1).strip()
        if len(term.split()) <= 6 and not term.endswith("?"):
            return term, match.group(2).strip()
        return None
    match = re.search(r"(?i)(.{10,240}?)\s+(?:deb ataladi|deyiladi|deb yuritiladi|tushuniladi)\b", norm(line))
    if not match:
        return None
    body = match.group(1).strip()
    if not body or line.rstrip().endswith("?"):
        return None
    # The term is the head of the clause right before the marker ("... natural
    # sonlar deb ataladi"), not the whole sentence the old rule captured.
    words = [w for w in re.split(r"[\s,;:]+", body) if w]
    term = " ".join(words[-2:])
    if len(term) < 4 or len(term.split()) > 4 or re.search(r"[.!?]", term):
        return None
    if term.split()[0].lower() in ("deyiladi", "deb", "ya'ni", "masalan"):
        return None
    return term, norm(line)


def extract_problem_facts(pages, book: str, subject: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {
        "definition": [], "rule": [], "formula": [], "problem": [], "unit": [],
        "theorem": [], "algorithm": [], "command": [], "figure": [],
    }
    seen: set[tuple[str, int, str]] = set()
    grade = book_grade(book)

    def add(kind: str, page: int, evidence: str, **extra):
        key = (kind, page, evidence[:80])
        if key in seen or len(evidence) < MIN_EVIDENCE or control_ratio(evidence) > GLYPH_CONTROL_RATIO:
            return
        if len(out[kind]) >= MAX_ITEMS_PER_KIND:
            return
        seen.add(key)
        out[kind].append({"kind": kind, "page": page, "evidence": evidence, "book": book,
                          "grade": grade, **extra})

    for page, body in pages:
        if len(DOTTED.findall(body)) >= 3:
            continue
        for raw_line in body.splitlines():
            line = norm(raw_line)
            if len(line) < MIN_EVIDENCE:
                continue
            if DEFINITION_RE.search(line) and is_definition(line):
                pair = term_definition(line)
                if pair:
                    add("definition", page, sentence_of(line), term=pair[0], definition=pair[1])
                continue
            if RULE_RE.search(line):
                add("rule", page, sentence_of(line), rule=RULE_RE.search(line).group(1), statement=sentence_of(line))
            if is_formula(line):
                left, right = line.split("=", 1)
                if left.strip() and right.strip():
                    add("formula", page, line, expression=line, lhs=left.strip(), rhs=right.strip())
            theorem = THEOREM_RE.search(line)
            if theorem:
                add("theorem", page, sentence_of(line), name=theorem.group(1), statement=sentence_of(line))
            algo = ALGORITHM_RE.search(line)
            if algo:
                add("algorithm", page, sentence_of(line), name=algo.group(1), statement=sentence_of(line))
            command = COMMAND_RE.search(line)
            if command:
                add("command", page, sentence_of(line), name=command.group(1), statement=sentence_of(line))
            figure = FIGURE_RE.search(line)
            if figure:
                add("figure", page, sentence_of(line), caption=sentence_of(line))
            problem = PROBLEM_RE.match(line) or PROBLEM_ANY_RE.search(line)
            if problem or TASK_HINT_RE.search(line):
                prompt = problem.group(2).strip() if problem else sentence_of(line)
                number = int(problem.group(1)) if problem else 0
                add("problem", page, sentence_of(line), prompt=prompt, number=number)
            unit = UNIT_RE.search(line)
            if unit:
                value = re.sub(r"[\s\u00a0\u202f]", "", unit.group(1))
                add("unit", page, sentence_of(line), value=value, unit=unit.group(2).lower())
    return out


def extract_language_facts(pages, book: str, subject: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {
        "vocabulary": [], "grammar_rule": [], "exercise": [], "passage": [], "phrase": [],
        "dialogue": [], "figure": [], "caption": [],
    }
    seen: set[tuple[str, int, str]] = set()
    grade = book_grade(book)

    def add(kind: str, page: int, evidence: str, **extra):
        key = (kind, page, evidence[:80])
        if key in seen or len(evidence) < MIN_EVIDENCE or control_ratio(evidence) > GLYPH_CONTROL_RATIO:
            return
        if len(out[kind]) >= MAX_ITEMS_PER_KIND:
            return
        seen.add(key)
        out[kind].append({"kind": kind, "page": page, "evidence": evidence, "book": book,
                          "grade": grade, **extra})

    for page, body in pages:
        if len(DOTTED.findall(body)) >= 3:
            continue
        for raw_line in body.splitlines():
            line = norm(raw_line)
            if len(line) < MIN_EVIDENCE:
                continue
            vocab = VOCAB_RE.match(line)
            if vocab and re.search(r"[A-Za-z\u0400-\u04FF]{3}", vocab.group(1)):
                add("vocabulary", page, sentence_of(line), word=vocab.group(1).strip(),
                    translation=vocab.group(2).strip())
            if GRAMMAR_RE.search(line):
                hit = GRAMMAR_RE.search(line).group(1)
                add("grammar_rule", page, sentence_of(line), rule=hit, statement=sentence_of(line))
            exercise = EXERCISE_RE.match(line)
            if exercise:
                add("exercise", page, sentence_of(line), task=sentence_of(line), number=exercise.group(1))
            elif TASK_VERB_RE.search(line):
                hit = TASK_VERB_RE.search(line)
                add("exercise", page, sentence_of(line), task=sentence_of(line), number=0)
            if PASSAGE_RE.search(line):
                add("passage", page, sentence_of(line), prompt=sentence_of(line))
            if PHRASE_RE.search(line):
                add("phrase", page, sentence_of(line), phrase=sentence_of(line))
            if DIALOGUE_RE.match(line):
                add("dialogue", page, sentence_of(line), line=sentence_of(line))
            if FIGURE_RE.search(line):
                add("figure", page, sentence_of(line), caption=sentence_of(line))
            if CAPTION_RE.match(line) and len(line.split()) >= 2:
                add("caption", page, sentence_of(line), text=sentence_of(line))
    return out


def write_topics(pages, sections: list[dict], subject: str, book: str) -> int:
    """Rewrite source/topics.json from the detected spine (page bands when no TOC)."""
    topics_path = CONTENT / subject / "books" / book / "source" / "topics.json"
    if not topics_path.parent.exists():
        return 0
    body_by_page = {page: body for page, body in pages}
    if len(sections) < 3:
        # no reliable table of contents: keep the book addressable with page bands
        pages_sorted = sorted(body_by_page)
        if not pages_sorted:
            return 0
        band = 8
        sections = [
            {"title": f"{start}\u2013{min(start + band - 1, pages_sorted[-1])}-betlar",
             "number": index + 1, "page": start, "chapter": ""}
            for index, start in enumerate(range(pages_sorted[0], pages_sorted[-1] + 1, band))
        ]
    ordered = sorted(sections, key=lambda item: item["page"])
    last_page = max(body_by_page) if body_by_page else ordered[-1]["page"]
    topics = []
    for index, section in enumerate(ordered):
        start = int(section["page"])
        end = ordered[index + 1]["page"] - 1 if index + 1 < len(ordered) else last_page
        text = "\n".join(body_by_page[page] for page in range(start, end + 1) if page in body_by_page)
        topics.append({
            "number": section.get("number", index + 1),
            "title": section["title"],
            "book_page": start,
            "chapter": section.get("chapter", ""),
            "text": text.strip(),
        })
    topics_path.write_text(json.dumps(topics, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(topics)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", required=True)
    parser.add_argument("--book", required=True, help="book folder, e.g. 5-sinf-matematika-1-qism")
    parser.add_argument("--in", dest="src", default="", help="source text (default: <book>/source/*.txt)")
    parser.add_argument("--out-dir", default="", help="facts directory (default: <book>/facts)")
    parser.add_argument("--keep-topics", action="store_true",
                        help="existing source/topics.json ni qayta yozmaslik")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    rules = SUBJECT_RULES.get(args.subject)
    if not rules:
        print(f"no rules for subject '{args.subject}' (known: {', '.join(SUBJECT_RULES)})")
        return 2

    book_dir = CONTENT / args.subject / "books" / args.book
    if args.src:
        src_path = Path(args.src)
    else:
        candidates = sorted((book_dir / "source").glob("*.txt"))
        if not candidates:
            print(f"no source text in {book_dir / 'source'}")
            return 1
        src_path = candidates[0]
    out_dir = Path(args.out_dir) if args.out_dir else book_dir / "facts"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_text = src_path.read_text(encoding="utf-8")
    ratio = control_ratio(raw_text)
    if ratio > GLYPH_CONTROL_RATIO:
        print(
            f"ERROR: {args.subject}/{args.book}: matnning {ratio:.0%} qismi boshqaruv belgilari — "
            "PDF shriftida ToUnicode xaritasi yo'q (glif kodlari). "
            "Avval OCR qiling: content/tools/ocr_pdf_book.py (RULES.md G1).",
            file=sys.stderr,
        )
        return 1
    pages = split_pages(raw_text)
    if not pages:
        print("no <<<PAGE n>>> markers found")
        return 1

    sections = build_sections(pages, args.book, args.subject)
    topics_written = 0
    if not args.keep_topics:
        topics_written = write_topics(pages, sections, args.subject, args.book)
    if rules["family"] == "problem":
        facts = extract_problem_facts(pages, args.book, args.subject)
    else:
        facts = extract_language_facts(pages, args.book, args.subject)

    declared = rules["kinds"]
    facts = {kind: items for kind, items in facts.items() if kind in declared}
    for stale in out_dir.glob("*.json"):
        if stale.name == "index.json":
            continue
        if stale.stem not in declared:
            stale.unlink()
    counts = {}
    for kind, items in sorted(facts.items()):
        payload = {"book": args.book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        counts[kind] = len(items)
    if sections:
        payload = {"book": args.book, "kind": "section", "count": len(sections), "items": sections}
        (out_dir / "section.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        counts["section"] = len(sections)

    index = {
        "book": args.book,
        "source": str(src_path),
        "pages": len(pages),
        "kinds": dict(sorted(counts.items())),
        "extractor": "content/tools/extract_structural_facts.py",
        "subject": args.subject,
        "archetype": rules["archetype"],
    }
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")

    if not args.quiet:
        print(f"{args.subject}/{args.book}: pages={len(pages)} topics={topics_written}")
        for kind, count in sorted(counts.items()):
            print(f"  {kind:<14} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
