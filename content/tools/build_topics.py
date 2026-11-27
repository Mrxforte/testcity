"""Build `source/topics.json` for a book: chapters and topics with page ranges.

Three detection strategies, tried in order (first that verifies wins):

1. `section_mark` — printed headings like `1-§. Tirik organizmlar` (biologiya,
   geografiya, fizika, kimyo, tarix uslubi).
2. `toc` — the MUNDARIJA list (`Title ....... 12`, optional `1-dars.` prefix),
   then the heading is located in the body by its first words.
3. `page_band` — no headings at all: fixed page bands, only with `--allow-bands`.

A book that cannot be segmented is reported (`--report` output) instead of being
given fake topics — an invented topic list would poison topic-level tests.

Usage (from testcity/):
  python content/tools/build_topics.py --subject adabiyot
  python content/tools/build_topics.py --subject biologiya --book 5-sinf-biologiya
  python content/tools/build_topics.py --all --report
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import jsonio, paths  # noqa: E402

SECTION_MARK = re.compile(r"(?m)^\s*(\d{1,3})\s*[-\u2010-\u2015]?\s*\u00a7\s*[.\u2013-]?\s*(.+)$")
TOC_ENTRY = re.compile(r"(?m)^(?P<title>.{3,140}?)\.{2,}\s*(?P<page>\d{1,3})\s*$")
PLAIN_ENTRY = re.compile(r"(?m)^(?P<title>[^0-9].{3,140}?)\s{2,}(?P<page>\d{1,3})\s*$")
NUMBERED = re.compile(r"^(\d{1,3})\s*[-\u2013.]?\s*(dars|mavzu|ma'ruza|amaliyot)\b[.:\s]*", re.I)
MIN_TOPIC_CHARS = 300
DOC_TAIL_MARKERS = ("MUNDARIJA", "FOYDALANILGAN ADABIYOTLAR", "ATAMALAR", "IZOHLI LUG")


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text)).replace("\u00ad", "")
    return re.sub(r"\s+", " ", text).strip()


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    return re.sub(r"[^a-z0-9']+", " ", text.lower()).strip()


def page_offsets(text: str) -> list[tuple[int, int]]:
    return [(m.start(), int(m.group(1))) for m in re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", text)]


def page_at(offsets: list[tuple[int, int]], position: int) -> int:
    page = offsets[0][1] if offsets else 1
    for start, number in offsets:
        if start <= position:
            page = number
        else:
            break
    return page


def strip_leading_number(title: str) -> str:
    return NUMBERED.sub("", title).strip(" .:-")


def section_mark_topics(text: str) -> list[dict]:
    marks = []
    for found in SECTION_MARK.finditer(text):
        title = clean(found.group(2))
        if len(title) < 4 or len(title) > 160:
            continue
        marks.append((int(found.group(1)), title, found.start(), found.end()))
    if len(marks) < 3:
        return []
    offsets = page_offsets(text)
    seen: dict[int, tuple[str, int, int]] = {}
    for number, title, start, end in marks:
        seen.setdefault(number, (title, start, end))
    ordered = [(number, *seen[number]) for number in sorted(seen)]
    topics = []
    for index, (number, title, start, heading_end) in enumerate(ordered):
        stop = ordered[index + 1][2] if index + 1 < len(ordered) else len(text)
        body = text[heading_end:stop].strip()
        if len(body) < MIN_TOPIC_CHARS:
            continue
        topics.append({"number": number, "title": title,
                       "book_page": page_at(offsets, start),
                       "chapter": "", "text": body, "source": "section_mark"})
    return topics


def toc_block(text: str) -> tuple[int, int]:
    """(start, end) characters of the MUNDARIJA block; (-1, -1) when absent."""
    match = re.search(r"(?im)^\s*MUNDARIJA\b", text)
    if not match:
        return -1, -1
    start = text.rfind("<<<PAGE", 0, match.start())
    start = max(0, start)
    # the list ends where the dot-leader lines stop (max 5 pages of TOC)
    window_end = min(len(text), match.start() + 20000)
    end = match.start()
    for found in TOC_ENTRY.finditer(text, match.start(), window_end):
        end = found.end()
    for found in re.finditer(r"(?m)^\s*\S.{3,140}?\s{2,}(\d{1,3})\s*$", text[match.start():window_end]):
        end = max(end, match.start() + found.end())
    return start, min(len(text), end + 1)


def toc_entries(block: str) -> list[dict]:
    entries: list[dict] = []
    chapter = ""
    for raw in block.splitlines():
        line = clean(raw)
        if len(line) < 4:
            continue
        match = TOC_ENTRY.match(line) or PLAIN_ENTRY.match(line)
        if match:
            title = strip_leading_number(match.group("title"))
            page = int(match.group("page"))
            if 3 <= page <= 999 and len(title) >= 4:
                entries.append({"title": title, "toc_page": page, "chapter": chapter})
            continue
        if len(line) <= 80 and not re.search(r"[.!?]$", line) and (
                line.isupper() or line.istitle()) and not any(ch.isdigit() for ch in line):
            chapter = line.title()
    return entries


def locate_in(entry: dict, text: str, skip: tuple[int, int]) -> int:
    """First position of the title outside the table of contents."""
    words = fold(entry["title"]).split()[:3]
    if not words:
        return -1
    pattern = r"\s+".join(re.escape(word) for word in words)
    for found in re.finditer(pattern, text, re.I):
        if skip[0] <= found.start() < skip[1]:
            continue
        if found.start() < skip[1] and skip[0] > 0 and found.start() > skip[0]:
            continue
        return found.start()
    return -1


def toc_topics(text: str) -> list[dict]:
    start, stop = toc_block(text)
    if start < 0:
        return []
    entries = toc_entries(text[start:stop])
    if len(entries) < 3:
        return []
    offsets = page_offsets(text)
    skip = (start, stop)
    located: list[tuple[int, dict]] = []
    for entry in entries:
        position = locate_in(entry, text, skip)
        if position >= 0:
            located.append((position, entry))
    if len(located) < 3:
        return []
    located.sort(key=lambda pair: pair[0])
    deduped: list[tuple[int, dict]] = []
    for position, entry in located:
        if deduped and position - deduped[-1][0] < 200:
            continue
        deduped.append((position, entry))
    topics = []
    for index, (position, entry) in enumerate(deduped):
        stop_at = deduped[index + 1][0] if index + 1 < len(deduped) else len(text)
        body = text[position:stop_at].strip()
        if len(body) < MIN_TOPIC_CHARS:
            continue
        topics.append({"number": len(topics) + 1, "title": entry["title"],
                       "book_page": page_at(offsets, position),
                       "toc_page": entry["toc_page"],
                       "chapter": entry["chapter"] or "KIRISH",
                       "text": body, "source": "toc"})
    return topics


def page_band_topics(text: str, band: int) -> list[dict]:
    pages = [(number, body) for number, body in jsonio_pages(text)]
    topics = []
    for index in range(0, len(pages), band):
        chunk = pages[index:index + band]
        if not chunk:
            continue
        first, last = chunk[0][0], chunk[-1][0]
        body = "\n".join(page_body for _number, page_body in chunk).strip()
        if len(body) < MIN_TOPIC_CHARS * 2:
            continue
        topics.append({"number": len(topics) + 1, "title": f"{first}\u2013{last}-betlar",
                       "book_page": first, "chapter": "KIRISH",
                       "text": body, "source": "page_band"})
    return topics


def jsonio_pages(text: str) -> list[tuple[int, str]]:
    from contentlib import pages as pages_lib

    return pages_lib.split_pages(text)


def coverage(topics: list[dict], text: str) -> float:
    covered = sum(len(topic["text"]) for topic in topics)
    return min(1.0, covered / max(1, len(text)))


def build_book(book_dir: Path, allow_bands: bool, band: int) -> dict:
    source = paths.preferred_source(book_dir)
    if source is None:
        return {"book": book_dir.name, "status": "manba yo'q"}
    text = source.read_text(encoding="utf-8", errors="replace")
    result = {"book": book_dir.name, "source": source.name}
    for strategy, builder in (("section_mark", section_mark_topics), ("toc", toc_topics)):
        topics = builder(text)
        if len(topics) >= 3:
            result.update(status=strategy, topics=topics, coverage=coverage(topics, text))
            break
    else:
        if not allow_bands:
            result.update(status="aniqlanmadi", topics=[], coverage=0.0)
            return result
        topics = page_band_topics(text, band)
        result.update(status="page_band", topics=topics, coverage=coverage(topics, text))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build topics.json for books")
    parser.add_argument("--subject", action="append", default=[])
    parser.add_argument("--book", default="")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--allow-bands", action="store_true",
                        help="books without headings get fixed page bands")
    parser.add_argument("--band", type=int, default=8)
    parser.add_argument("--report", action="store_true", help="only report, write nothing")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not (args.all or args.subject):
        parser.error("--all yoki --subject kerak")

    subjects = args.subject or paths.subject_codes()
    summary = []
    for subject in subjects:
        subject_dir = paths.CONTENT / subject
        for book_dir in paths.book_dirs(subject_dir):
            if args.book and book_dir.name != args.book:
                continue
            result = build_book(book_dir, args.allow_bands, args.band)
            pages_total = 0
            topics = result.get("topics") or []
            if topics:
                pages_total = topics[-1]["book_page"] - topics[0]["book_page"] + 1
            summary.append((subject, result, len(topics), pages_total))
            if result["status"] in ("section_mark", "toc", "page_band") and not args.report:
                target = book_dir / "source" / "topics.json"
                payload = [{key: topic[key] for key in ("number", "title", "book_page",
                                                        "chapter", "text")} | {"source": topic["source"]}
                           for topic in topics]
                jsonio.write_json(target, payload, indent=1)
            if not args.quiet:
                print(f"{subject:22s} {result['book']:34s} {result['status']:12s} "
                      f"topics={len(topics):3d} qamrov={result.get('coverage', 0):.2f}")

    written = sum(1 for _s, r, _n, _p in summary if r["status"] in
                  ("section_mark", "toc", "page_band"))
    failed = [f"{s}/{r['book']}" for s, r, _n, _p in summary
              if r["status"] not in ("section_mark", "toc", "page_band")]
    print(f"\nkitob={len(summary)} muvaffaqiyat={written} aniqlanmadi={len(failed)}")
    for name in failed[:20]:
        print(f"  ANIQLANMADI {name}")
    return 0 if not failed or args.report else 0


if __name__ == "__main__":
    raise SystemExit(main())
