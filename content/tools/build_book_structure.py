"""Split every book into the archetype-aware data structure used for AI training.

U10 (RULES.md) says a book is not "done" when it has facts — it is done when the
whole book is addressable as structure: every page is covered by facts, the
knowledge graph is attached, and the text is cut into citable chunks that a
retrieval/deep-research layer (and later fine-tuning) can consume.

Output (per book):
    structure/structure.json   manifest: archetype, layers, coverage, chunk stats
    structure/chunks.jsonl     one record per section/page band, `--no-text` keeps
                               char offsets only (the app slices the source)

Subject level:
    structure/index.json       every book's coverage + chunk count (discovery file)

Chunk units come from `content/schema/book_structure.json` (archetype default):
    section    — "N-§" / chapter topic headings (fact_extraction, data_interpretation)
    page_band  — fixed page windows when the book has no headings

Usage (from testcity/):
  python content/tools/build_book_structure.py --subject geografiya
  python content/tools/build_book_structure.py --subject tarix --book 10-sinf_Jahon_tarixi
  python content/tools/build_book_structure.py --subject kimyo --no-text
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schema" / "book_structure.json"
PAGE_MARK = re.compile(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$")
DEFAULT_BAND = 8
KEYWORD_FIELDS = ("term", "name", "title", "zone", "region", "subject", "row_label", "label")
# >2% control characters means the PDF font had no ToUnicode map (glyph indexes).
GLYPH_CONTROL_RATIO = 0.02
# A scanned book keeps only the watermark line: below this the text layer is useless.
MIN_CHARS_PER_PAGE = 100
# Scanned books keep only a watermark line on every page: below this share of
# readable pages the text layer cannot carry a structure at all.
MIN_TEXT_PAGE_RATIO = 0.05
# Workbook pages carry only numbers and a watermark: they cannot be a text page.
MIN_LETTERS_PER_PAGE = 40
# Every page of these library PDFs carries a pirated-site watermark line.
WATERMARK_RE = re.compile(
    r"(?i)(https?://|www\.|bepul darsliklar|testmakon|eduportal|darsliklar\.uz|telegram)")


def page_text(body: str) -> str:
    """Drop watermark/URL lines so a scanned page is not counted as text."""
    return "\n".join(line for line in body.splitlines()
                     if not WATERMARK_RE.search(line)).strip()


def readable_pages(body_by_page: dict[int, str]) -> set[int]:
    """Pages whose own text can carry facts (a watermark is not text)."""
    return {page for page, body in body_by_page.items()
            if len((text := page_text(body))) >= MIN_CHARS_PER_PAGE
            and sum(1 for char in text if char.isalpha()) >= MIN_LETTERS_PER_PAGE}


def glyph_control_ratio(text: str) -> float:
    if not text:
        return 0.0
    control = sum(1 for char in text if ord(char) < 32 and char not in "\n\r\t")
    return control / len(text)


def clean(text: object) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def load_schema() -> dict:
    return load_json(SCHEMA, {})


def archetype_spec(schema: dict, archetype: str) -> dict:
    spec = (schema.get("archetypes") or {}).get(archetype) or {}
    return {
        "chunk_unit": spec.get("chunk_unit", "section"),
        "min_page_coverage": float(spec.get("min_page_coverage", 0.5)),
        "min_fact_kinds": int(spec.get("min_fact_kinds", 3)),
        "band_pages": int(spec.get("band_pages", DEFAULT_BAND)),
    }


def page_map(source_text: str) -> list[tuple[int, int, int]]:
    """[(page, char_start_of_marker, char_start_of_body)] for slicing."""
    marks = []
    for match in PAGE_MARK.finditer(source_text):
        marks.append((int(match.group(1)), match.start(), match.end()))
    return marks


def page_bodies(source_text: str) -> dict[int, str]:
    marks = list(PAGE_MARK.finditer(source_text))
    bodies: dict[int, str] = {}
    for index, match in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(source_text)
        bodies[int(match.group(1))] = source_text[match.end():end]
    return bodies


def page_slice(pages: list[tuple[int, int, int]], source_text: str, first: int,
               last: int) -> tuple[int, int]:
    """Char range covering pages first..last (last inclusive)."""
    starts = {page: start for page, start, _body in pages}
    ordered = [page for page, _s, _b in pages]
    if not ordered:
        return 0, len(source_text)
    if first not in starts:
        first = min(ordered, key=lambda page: abs(page - first))
    if last not in starts:
        last = min(ordered, key=lambda page: abs(page - last))
    start = starts[first]
    following = [page for page in ordered if page > last]
    end = starts[following[0]] if following else len(source_text)
    return start, end


def load_facts(facts_dir: Path) -> tuple[list[dict], dict[str, int]]:
    """Every fact as {kind, page, ...} regardless of `kind_files`/`chapter_files`."""
    records: list[dict] = []
    kinds: Counter = Counter()
    if not facts_dir.is_dir():
        return records, {}
    for path in sorted(facts_dir.glob("*.json")):
        if path.name == "index.json":
            continue
        data = load_json(path, {})
        if not isinstance(data, dict):
            continue
        if isinstance(data.get("items"), list):
            for item in data["items"]:
                if not isinstance(item, dict):
                    continue
                record = dict(item)
                record.setdefault("kind", data.get("kind", path.stem))
                records.append(record)
                kinds[record["kind"]] += 1
        elif isinstance(data.get("topics"), list):
            for topic in data["topics"]:
                if not isinstance(topic, dict):
                    continue
                for item in topic.get("items") or []:
                    if not isinstance(item, dict):
                        continue
                    record = dict(item)
                    record.setdefault("kind", path.stem)
                    record.setdefault("page", topic.get("page"))
                    record.setdefault("_topic_title", topic.get("title", ""))
                    record.setdefault("_topic_number", topic.get("number"))
                    record.setdefault("_chapter", data.get("chapter", ""))
                    records.append(record)
                    kinds[record["kind"]] += 1
    return records, dict(sorted(kinds.items()))


def section_spine(book_dir: Path, records: list[dict], pages: list[tuple[int, int, int]],
                  band_pages: int) -> tuple[list[dict], str]:
    """[(title, chapter, page_start, page_end)] from facts, else page bands."""
    spine: list[dict] = []
    for item in records:
        if item.get("kind") != "section":
            continue
        page = item.get("page")
        title = clean(item.get("title", ""))
        if not isinstance(page, int) or len(title) < 3:
            continue
        spine.append({
            "title": title,
            "number": clean(item.get("number", "")),
            "chapter": clean(item.get("chapter", "") or item.get("_chapter", "")),
            "page_start": page,
        })
    if not spine:  # chapter_files: the topic list is the spine
        topics = load_json(book_dir / "source" / "topics.json", [])
        if isinstance(topics, list):
            for topic in topics:
                if not isinstance(topic, dict):
                    continue
                page = topic.get("book_page") or topic.get("page")
                title = clean(topic.get("title", ""))
                if not isinstance(page, int) or len(title) < 3:
                    continue
                spine.append({
                    "title": title,
                    "number": clean(topic.get("number", "")),
                    "chapter": clean(topic.get("chapter", "")),
                    "page_start": page,
                })
    spine.sort(key=lambda item: item["page_start"])
    deduped: list[dict] = []
    for item in spine:
        if deduped and deduped[-1]["page_start"] == item["page_start"] \
                and deduped[-1]["title"] == item["title"]:
            continue
        deduped.append(item)
    if len(deduped) >= 2:
        for index, item in enumerate(deduped):
            following = deduped[index + 1]["page_start"] if index + 1 < len(deduped) else None
            item["page_end"] = max(item["page_start"],
                                   (following - 1) if following else item["page_start"])
        if deduped:
            last_page = max((page for page, _s, _b in pages), default=deduped[-1]["page_start"])
            deduped[-1]["page_end"] = max(deduped[-1]["page_end"], last_page)
        return deduped, "section"

    band = max(1, band_pages)
    bands: list[dict] = []
    if pages:
        first_page = min(page for page, _s, _b in pages)
        last_page = max(page for page, _s, _b in pages)
        for start in range(first_page, last_page + 1, band):
            stop = min(start + band - 1, last_page)
            bands.append({
                "title": f"{start}\u2013{stop}-betlar",
                "number": "",
                "chapter": "",
                "page_start": start,
                "page_end": stop,
            })
    return bands, "page_band"


def fact_keywords(item: dict) -> list[str]:
    found = []
    for field in KEYWORD_FIELDS:
        value = clean(item.get(field, ""))
        if 3 <= len(value) <= 60 and value not in found:
            found.append(value)
    return found


def knowledge_counts(knowledge_dir: Path) -> dict:
    counts = {}
    for name in ("entities", "relations", "seeds", "quiz_items", "reference"):
        path = knowledge_dir / f"{name}.jsonl"
        if path.exists():
            with path.open(encoding="utf-8") as handle:
                counts[name] = sum(1 for line in handle if line.strip())
    return counts


def build_book(book_dir: Path, subject: str, archetype: str, schema: dict,
               with_text: bool = True) -> tuple[dict, list[dict]] | None:
    files = sorted((book_dir / "source").glob("*.txt"))
    if not files:
        return None
    # `<Nomi>.raw.txt` is the unprocessed dump: prefer the cleaned text.
    source_files = ([p for p in files if not p.name.endswith((".raw.txt", ".ocr.txt", ".clean.txt"))]
                    or [p for p in files if p.name.endswith((".clean.txt", ".ocr.txt"))]
                    or files)
    source_path = source_files[0]
    source_text = source_path.read_text(encoding="utf-8")
    pages = page_map(source_text)
    total_pages = len(pages)
    if not total_pages:
        return None

    records, kinds = load_facts(book_dir / "facts")
    # Image-heavy books (primary school, art, music) have few text pages: the
    # meaningful gate is how much of the *readable* text is covered by facts.
    body_by_page = page_bodies(source_text)
    text_pages = readable_pages(body_by_page)
    # `source/metadata.json` can decide once and for all that OCR cannot help
    # (a workbook of numbers and boxes): that verdict survives every rebuild.
    book_meta = load_json(book_dir / "source" / "metadata.json", {})
    image_only = isinstance(book_meta, dict) and book_meta.get("text_layer") == "image_only"
    blocked_reason = ""
    if image_only:
        blocked_reason = "image_only_workbook"
    elif glyph_control_ratio(source_text) > GLYPH_CONTROL_RATIO:
        blocked_reason = "glyph_cipher"
    elif total_pages >= 8 and (len(text_pages) < 3
                               or len(text_pages) / total_pages < MIN_TEXT_PAGE_RATIO):
        blocked_reason = "no_text_layer"
    blocked = bool(blocked_reason)
    facts_by_page: dict[int, Counter] = defaultdict(Counter)
    facts_by_range: dict[int, list[dict]] = defaultdict(list)
    pages_with_facts: set[int] = set()
    for item in records:
        page = item.get("page")
        if not isinstance(page, int):
            continue
        pages_with_facts.add(page)
        facts_by_page[page][item["kind"]] += 1

    spec = archetype_spec(schema, archetype)
    spine, unit = section_spine(book_dir, records, pages, spec["band_pages"])
    knowledge = knowledge_counts(book_dir / "knowledge")
    book_slug = book_dir.name
    grade_match = re.search(r"(\d{1,2})-sinf", book_slug) or re.match(r"(\d{1,2})", book_slug)
    grade = int(grade_match.group(1)) if grade_match else 0

    chunks: list[dict] = []
    for index, section in enumerate(spine, start=1):
        first = max(1, int(section["page_start"]))
        last = max(first, int(section.get("page_end", first)))
        char_start, char_end = page_slice(pages, source_text, first, last)
        text = source_text[char_start:char_end] if with_text and not blocked else ""
        chunk_kinds: Counter = Counter()
        keywords: list[str] = []
        for page in range(first, last + 1):
            chunk_kinds.update(facts_by_page.get(page, Counter()))
        for item in records:
            page = item.get("page")
            if isinstance(page, int) and first <= page <= last:
                for keyword in fact_keywords(item):
                    if keyword not in keywords:
                        keywords.append(keyword)
                    if len(keywords) >= 12:
                        break
            if len(keywords) >= 12:
                break
        chunk = {
            "id": f"{subject}:{book_slug}:chunk:{index:04d}",
            "book": book_slug,
            "subject": subject,
            "archetype": archetype,
            "grade": grade,
            "unit": unit,
            "title": section["title"],
            "number": section.get("number", ""),
            "chapter": section.get("chapter", ""),
            "page_start": first,
            "page_end": last,
            "char_start": char_start,
            "char_end": char_end,
            "chars": char_end - char_start,
            "facts": dict(sorted(chunk_kinds.items())),
            "fact_total": sum(chunk_kinds.values()),
            "keywords": keywords,
        }
        if with_text:
            chunk["text"] = text
        queries = [f"{subject} {grade}-sinf {section['title']}".strip()]
        if keywords:
            queries.append(" ".join([subject] + keywords[:3]))
        chunk["research"] = {"queries": queries, "language": "uz"}
        if blocked:
            chunk["blocked"] = "glyph_cipher"
        chunks.append(chunk)

    covered = len(pages_with_facts & {page for page, _s, _b in pages})
    coverage = covered / total_pages if total_pages else 0.0
    covered_text = len(pages_with_facts & text_pages)
    text_coverage = covered_text / len(text_pages) if text_pages else 0.0
    # Chapter-layout books (`chapter_files`) tag a fact with its topic's first
    # page, so page counts understate the structure: a section-level contract is
    # "every chunk carries facts", and those chunks span real page ranges.
    fact_chunks = [chunk for chunk in chunks if chunk.get("fact_total")]
    section_coverage = len(fact_chunks) / len(chunks) if chunks else 0.0
    chunk_pages: set[int] = set()
    for chunk in fact_chunks:
        chunk_pages.update(range(int(chunk["page_start"]), int(chunk["page_end"]) + 1))
    known_pages = {page for page, _s, _b in pages}
    chunk_page_coverage = (len(chunk_pages & known_pages) / total_pages
                           if total_pages else 0.0)
    declared_kinds = set((load_json(book_dir.parent.parent / "PROFILE.json", {})
                          .get("fact_kinds") or {}))
    kind_coverage = (len(set(kinds) & declared_kinds) / len(declared_kinds)) if declared_kinds else 1.0
    structure = {
        "book": book_slug,
        "subject": subject,
        "archetype": archetype,
        "grade": grade,
        "source": {
            "file": source_path.relative_to(book_dir).as_posix(),
            "pages": total_pages,
            "chars": len(source_text),
        },
        "layers": {
            "facts": {
                "records": len(records),
                "kinds": kinds,
                "kinds_total": len(kinds),
                "pages_with_facts": len(pages_with_facts),
            },
            "knowledge": knowledge,
        },
        "chunks": {
            "unit": unit,
            "count": len(chunks),
            "file": "structure/chunks.jsonl",
            "with_text": with_text and not blocked,
        },
        "coverage": {
            "page_coverage": round(coverage, 4),
            "text_page_coverage": round(text_coverage, 4),
            "section_coverage": round(section_coverage, 4),
            "chunk_page_coverage": round(chunk_page_coverage, 4),
            "fact_kind_coverage": round(kind_coverage, 4),
            "min_page_coverage": spec["min_page_coverage"],
            "min_fact_kinds": spec["min_fact_kinds"],
        },
        "training": {
            "schema": "content/schema/book_structure.json#chunk_record",
            "ready": max(coverage, text_coverage, section_coverage) \
                     >= spec["min_page_coverage"]
                     and len(kinds) >= spec["min_fact_kinds"]
                     and not blocked,
        },
    }
    if blocked:
        structure["quality"] = blocked_reason
        structure["training"]["blocked"] = blocked_reason
        note = book_meta.get("text_layer_note") if isinstance(book_meta, dict) else ""
        if note:
            structure["training"]["note"] = note
    if isinstance(book_meta, dict) and (book_meta.get("year") or book_meta.get("edition")):
        structure["edition"] = {key: book_meta.get(key) for key in
                                ("year", "edition", "edition_text", "file")
                                if book_meta.get(key) not in (None, "")}
        structure["edition"]["source"] = book_meta.get("source", "content/library/books.json")
    return structure, chunks


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Split a book into the AI-ready structure")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--book", default="", help="one book folder; default: every book")
    parser.add_argument("--no-text", action="store_true",
                        help="chunks keep char offsets only (source stays the single copy)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    subject_dir = ROOT / args.subject
    profile = load_json(subject_dir / "PROFILE.json", {})
    if not profile:
        print(f"ERROR: no PROFILE.json in {subject_dir}", file=sys.stderr)
        return 1
    archetype = profile.get("archetype", "")
    schema = load_schema()
    spec = archetype_spec(schema, archetype)
    books_dir = subject_dir / "books"
    book_dirs = sorted(p for p in books_dir.iterdir() if p.is_dir()) if books_dir.is_dir() else []
    if args.book:
        book_dirs = [p for p in book_dirs if p.name == args.book]
    if not book_dirs:
        print(f"ERROR: no books in {books_dir}", file=sys.stderr)
        return 1

    summaries = []
    for book_dir in book_dirs:
        result = build_book(book_dir, args.subject, archetype, schema, not args.no_text)
        if result is None:
            print(f"WARN: {book_dir.name}: source/*.txt yo'q — struktura qurilmadi",
                  file=sys.stderr)
            continue
        structure, chunks = result
        out_dir = book_dir / "structure"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "structure.json").write_text(
            json.dumps(structure, ensure_ascii=False, indent=1), encoding="utf-8")
        write_jsonl(out_dir / "chunks.jsonl", chunks)
        summaries.append({
            "book": structure["book"],
            "grade": structure["grade"],
            "year": (structure.get("edition") or {}).get("year"),
            "edition": (structure.get("edition") or {}).get("edition"),
            "pages": structure["source"]["pages"],
            "page_coverage": structure["coverage"]["page_coverage"],
            "text_page_coverage": structure["coverage"]["text_page_coverage"],
            "section_coverage": structure["coverage"]["section_coverage"],
            "fact_kinds": structure["layers"]["facts"]["kinds_total"],
            "chunks": structure["chunks"]["count"],
            "chars": structure["source"]["chars"],
            "ready": structure["training"]["ready"],
        })
        if not args.quiet:
            print(f"  {structure['book']:42s} pages={structure['source']['pages']:4d} "
                  f"coverage={structure['coverage']['page_coverage']:.2f} "
                  f"kinds={structure['layers']['facts']['kinds_total']:2d} "
                  f"chunks={structure['chunks']['count']:3d}")

    index = {
        "subject": args.subject,
        "archetype": archetype,
        "chunk_unit": spec["chunk_unit"],
        "min_page_coverage": spec["min_page_coverage"],
        "min_fact_kinds": spec["min_fact_kinds"],
        "books": summaries,
        "totals": {
            "books": len(summaries),
            "pages": sum(item["pages"] for item in summaries),
            "chunks": sum(item["chunks"] for item in summaries),
            "chars": sum(item["chars"] for item in summaries),
            "ready_books": sum(1 for item in summaries if item["ready"]),
        },
    }
    index_path = subject_dir / "structure" / "index.json"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    if not args.quiet:
        totals = index["totals"]
        print(f"{args.subject}: {totals['books']} kitob, {totals['pages']} bet, "
              f"{totals['chunks']} chunk, ready={totals['ready_books']} -> {index_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
