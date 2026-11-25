"""Compare a new textbook edition with the previous one.

The report answers "what changed in the new edition": publication year/edition,
page count, section (TOC) diff, text overlap and — when both books are already
processed — facts/knowledge counts per kind.

Usage (from testcity/):
  python content/tools/compare_book_editions.py --subject matematika --grade 5
  python content/tools/compare_book_editions.py --subject tarix --grade 8 --all-previous
  python content/tools/compare_book_editions.py --old old.pdf --new new.pdf --out report.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import book_library as lib  # noqa: E402

CONTENT = TOOLS.parent
DEFAULT_INVENTORY = CONTENT / "library" / "books.json"
TOC_RE = re.compile(r"^\s*(\d{1,2})\s*[.)]?\s+(.{3,90}?)\s*\.{3,}\s*(\d{1,3})\s*$")
DOTTED = re.compile(r"\.{4,}")
HEADING_RES = (
    (re.compile(r"^\s*(\d{1,2})\s*[-\u2013.]?\s*\u00a7\s*(.{3,70})$"), 2),
    (re.compile(r"^\s*(\d{1,2})\s*[-\u2013]\s*([A-ZO\u2018\u2019].{3,70})$"), 2),
    (re.compile(r"^\s*(?:[IVX]{1,4}|\d{1,2})\s*[-\u2013]?\s*(?:BOB|bob)\b\.?\s*(.{0,70})$"), 1),
    (re.compile(r"^\s*(?:MAVZU|Mavzu)\s*[:\-\u2013]?\s*(.{3,70})$"), 1),
)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", lib.normalize(title)).strip()


def pdf_sections(path: Path, max_pages: int = 400) -> tuple[list[str], str]:
    """Section titles from the book's own TOC, else numbered headings."""
    import pymupdf

    doc = pymupdf.open(str(path))
    try:
        toc: dict[str, int] = {}
        headings: list[str] = []
        for index in range(min(max_pages, doc.page_count)):
            body = doc[index].get_text("text")
            toc_page = len(DOTTED.findall(body)) >= 3
            for raw_line in body.splitlines():
                line = clean(raw_line)
                if not line:
                    continue
                match = TOC_RE.match(line)
                if match and toc_page:
                    title = clean(match.group(2))
                    if len(title) >= 3 and title.lower() not in toc:
                        toc[title.lower()] = len(toc)
                    continue
                if len(line) > 90 or toc_page:
                    continue
                for pattern, group_index in HEADING_RES:
                    found = pattern.match(line)
                    if not found:
                        continue
                    title = clean(found.group(group_index))
                    if (title and 3 <= len(title) <= 70 and len(title.split()) >= 2
                            and not title.endswith((".", "?", "!"))):
                        headings.append(title)
                    break
        if len(toc) >= 3:
            return sorted(toc, key=toc.get), "toc"
        seen: set[str] = set()
        unique = []
        for title in headings:
            key = title_key(title)
            if key and key not in seen:
                seen.add(key)
                unique.append(title)
        return unique, "headings"
    finally:
        doc.close()


def text_shingles(path: Path, size: int = 5, limit: int = 40000) -> tuple[set[str], int]:
    import pymupdf

    doc = pymupdf.open(str(path))
    try:
        text = "\n".join(doc[index].get_text("text") for index in range(doc.page_count))
    finally:
        doc.close()
    words = [word for word in re.split(r"[^a-z0-9\u0400-\u04ff]+", lib.normalize(text))
             if len(word) > 1]
    total = max(0, len(words) - size + 1)
    if not total:
        return set(), len(text)
    step = max(1, total // limit)
    shingles = {" ".join(words[index:index + size]) for index in range(0, total, step)}
    return shingles, len(text)


def pdf_info(path: Path) -> dict:
    import pymupdf

    doc = pymupdf.open(str(path))
    try:
        text, lines, early_count = lib.boundary_text(doc)
        year, source, confidence, candidates = lib.parse_year(lines, early_count)
        edition, edition_text = lib.parse_edition(lines)
        pages = doc.page_count
    finally:
        doc.close()
    return {
        "file": path.as_posix(),
        "title": path.stem,
        "pages": pages,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "year": year,
        "year_source": source,
        "year_confidence": confidence,
        "year_candidates": candidates,
        "edition": edition,
        "edition_text": edition_text,
    }


def content_snapshot(subject: str, title: str) -> dict | None:
    """Facts/knowledge counts when this book is already processed in content/."""
    tokens = lib.name_tokens(title)
    books_dir = CONTENT / subject / "books"
    if not books_dir.is_dir():
        return None
    match = next((p for p in books_dir.iterdir()
                  if p.is_dir() and lib.name_tokens(p.name) == tokens), None)
    if match is None:
        return None
    snapshot: dict = {"book": match.name, "facts": {}, "knowledge": {}}
    index = match / "facts" / "index.json"
    if index.exists():
        try:
            snapshot["facts"] = json.loads(index.read_text(encoding="utf-8")).get("kinds", {})
        except (json.JSONDecodeError, OSError):
            pass
    stats = match / "knowledge" / "stats.json"
    if stats.exists():
        try:
            data = json.loads(stats.read_text(encoding="utf-8"))
            snapshot["knowledge"] = {
                "entities": data.get("entities", 0),
                "relations": data.get("relations", 0),
                "seeds": data.get("seeds", 0),
                "quiz_items": data.get("quiz_items", 0),
            }
        except (json.JSONDecodeError, OSError):
            pass
    return snapshot


def compare_pdfs(old: dict, new: dict, subject: str = "") -> dict:
    old_path = Path(old["file"])
    new_path = Path(new["file"])
    old_sections, old_method = pdf_sections(old_path)
    new_sections, new_method = pdf_sections(new_path)
    old_keys = {title_key(title) for title in old_sections if title_key(title)}
    new_keys = {title_key(title) for title in new_sections if title_key(title)}
    old_title_by_key = {title_key(title): title for title in old_sections if title_key(title)}
    new_title_by_key = {title_key(title): title for title in new_sections if title_key(title)}
    common = old_keys & new_keys
    union = old_keys | new_keys
    section_similarity = round(len(common) / len(union), 4) if union else None

    old_shingles, old_chars = text_shingles(old_path)
    new_shingles, new_chars = text_shingles(new_path)
    text_union = old_shingles | new_shingles
    text_similarity = (round(len(old_shingles & new_shingles) / len(text_union), 4)
                       if text_union else None)

    report = {
        "old": {**old, "sections": old_sections, "section_method": old_method, "chars": old_chars},
        "new": {**new, "sections": new_sections, "section_method": new_method, "chars": new_chars},
        "metadata": {
            "year": [old.get("year"), new.get("year")],
            "edition": [old.get("edition"), new.get("edition")],
            "pages": [old.get("pages"), new.get("pages")],
            "page_delta": (new.get("pages") or 0) - (old.get("pages") or 0),
            "chars_delta": new_chars - old_chars,
        },
        "sections": {
            "old_count": len(old_keys),
            "new_count": len(new_keys),
            "added": [new_title_by_key[key] for key in sorted(new_keys - old_keys)],
            "removed": [old_title_by_key[key] for key in sorted(old_keys - new_keys)],
            "similarity": section_similarity,
        },
        "text": {
            "similarity": text_similarity,
            "change_percent": (round((1 - text_similarity) * 100, 1)
                               if text_similarity is not None else None),
        },
        "content_layers": {
            "old": content_snapshot(subject, old.get("title", "")) if subject else None,
            "new": content_snapshot(subject, new.get("title", "")) if subject else None,
        },
    }
    report["verdict"] = _verdict(report)
    return report


def _verdict(report: dict) -> str:
    similarity = report["text"]["similarity"]
    year_old, year_new = report["metadata"]["year"]
    edition_old, edition_new = report["metadata"]["edition"]
    if year_old and year_new and year_old == year_new and edition_old == edition_new:
        if similarity is not None and similarity < 0.5:
            return ("yil/nashr bir xil, lekin matn boshqa — qismlar yoki turli kitoblar "
                    "aralashgan bo'lishi mumkin")
        return "bir xil nashr (yil va nashr raqami bir xil)"
    if similarity is None:
        return "matn qatlami yo'q — faqat metadata va bo'limlar taqqoslandi (OCR kerak)"
    if similarity >= 0.95:
        return "kichik tuzatish (matn deyarli bir xil)"
    if similarity >= 0.7:
        return "qayta ishlangan nashr (matn qismi yangilangan)"
    return "sezilarli yangi nashr"


def load_inventory(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"ERROR: inventar yo'q -> {path} (book_library.py --root ...)")
    return json.loads(path.read_text(encoding="utf-8"))


def select_books(items: list[dict], subject: str, grade: int,
                 part: int | None, kind: str) -> list[dict]:
    selected = [item for item in items
                if item.get("subject") == subject and item.get("grade") == grade]
    if part is not None:
        selected = [item for item in selected if item.get("part") == part]
    if kind != "any":
        selected = [item for item in selected if item.get("kind") == kind]
    return selected


DROP_FAMILY_TOKENS = {"qism", "darslik", "kitob", "nashr", "yangi"} | {str(i) for i in range(1, 12)}


def family_tokens(name: str) -> tuple[str, ...]:
    """Title words without grade/part numbers: 7-sinf-algebra -> ('algebra',)."""
    return tuple(sorted(token for token in lib.name_tokens(name)
                        if token not in DROP_FAMILY_TOKENS))


def group_editions(items: list[dict]) -> dict[tuple, list[dict]]:
    """Editions of one book share (title family, part, kind).

    1-qism/2-qism are separate volumes, and algebra/geometriya (or jahon/
    o'zbekiston tarixi) are different books — never editions of each other.
    """
    groups: dict[tuple, list[dict]] = {}
    for item in items:
        key = (family_tokens(item.get("title", "")), item.get("part"), item.get("kind"))
        groups.setdefault(key, []).append(item)
    return {key: sorted(value, key=lambda item: (item.get("year") or 0,
                                                 item.get("edition") or 0,
                                                 item.get("file", "")))
            for key, value in groups.items()}


def _absolute(path_text: str, root: str) -> str:
    candidate = Path(path_text)
    if candidate.is_absolute():
        return candidate.as_posix()
    return (Path(root) / path_text).as_posix()


def _edition_label(value) -> str:
    return f"{value}-nashr" if value else "nashr noma'lum"


def print_report(report: dict, limit: int = 10) -> None:
    old, new = report["old"], report["new"]
    print(f"{clean(old.get('title', ''))}: {old.get('year')} -> {new.get('year')}"
          f"  ({_edition_label(old.get('edition'))} -> {_edition_label(new.get('edition'))})")
    meta = report["metadata"]
    print(f"  betlar: {meta['pages'][0]} -> {meta['pages'][1]} "
          f"({meta['page_delta']:+d}), belgilar: {meta['chars_delta']:+d}")
    sections = report["sections"]
    section_similarity = sections["similarity"]
    section_text = f"{section_similarity:.0%}" if section_similarity is not None else "aniqlanmadi"
    print(f"  bo'limlar: {sections['old_count']} -> {sections['new_count']} "
          f"(o'xshashlik {section_text})")
    similarity = report["text"]["similarity"]
    if similarity is None:
        print("  matn o'xshashligi: aniqlanmadi (matn qatlami yo'q)")
    else:
        print(f"  matn o'xshashligi: {similarity:.1%} "
              f"(o'zgarish {report['text']['change_percent']}%)")
    print(f"  xulosa: {report['verdict']}")
    if sections["added"]:
        print(f"  qo'shilgan bo'limlar ({len(sections['added'])}):")
        for title in sections["added"][:limit]:
            print(f"    + {title}")
    if sections["removed"]:
        print(f"  olib tashlangan bo'limlar ({len(sections['removed'])}):")
        for title in sections["removed"][:limit]:
            print(f"    - {title}")
    old_layer = report["content_layers"]["old"]
    new_layer = report["content_layers"]["new"]
    if old_layer and new_layer:
        print("  faktlar (eski -> yangi):")
        kinds = sorted(set(old_layer["facts"]) | set(new_layer["facts"]))
        for kind in kinds:
            print(f"    {kind:16s} {old_layer['facts'].get(kind, 0):5d} -> "
                  f"{new_layer['facts'].get(kind, 0):5d}")
        print("  knowledge (eski -> yangi):")
        for key in ("entities", "relations", "seeds", "quiz_items"):
            print(f"    {key:16s} {old_layer['knowledge'].get(key, 0):5d} -> "
                  f"{new_layer['knowledge'].get(key, 0):5d}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare two textbook editions")
    parser.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    parser.add_argument("--subject", default="")
    parser.add_argument("--grade", type=int, default=0)
    parser.add_argument("--part", type=int, default=None)
    parser.add_argument("--kind", default="darslik",
                        help="darslik / daftar / metodika / alifbe / oqish / any")
    parser.add_argument("--old", default="", help="explicit old PDF")
    parser.add_argument("--new", default="", help="explicit new PDF")
    parser.add_argument("--all-previous", action="store_true",
                        help="newest edition is compared with every older edition")
    parser.add_argument("--out", default="", help="write the JSON report here")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    reports: list[dict] = []
    if args.old and args.new:
        subject = args.subject
        reports.append(compare_pdfs(pdf_info(Path(args.old)), pdf_info(Path(args.new)), subject))
    else:
        if not args.subject or not args.grade:
            print("ERROR: --subject va --grade bering (yoki --old/--new)", file=sys.stderr)
            return 2
        inventory = load_inventory(Path(args.inventory))
        root = inventory.get("root", "")
        selected = select_books(inventory["items"], args.subject, args.grade,
                                args.part, args.kind)
        groups = {key: [{**item, "file": _absolute(item["file"], root)} for item in value]
                  for key, value in group_editions(selected).items()}
        comparable = {key: value for key, value in groups.items() if len(value) >= 2}
        if not comparable:
            detail = ", ".join(
                f"{'/'.join(key[0]) or '-'} (qism={key[1] or '-'}, {key[2] or '-'}):{len(value)}"
                for key, value in groups.items()) or "0"
            print(f"ERROR: {args.subject} {args.grade}-sinf uchun taqqoslanadigan nashr "
                  f"yo'q (guruhlar: {detail}) — kamida bitta kitobning 2 nashri kerak",
                  file=sys.stderr)
            return 1
        for group in comparable.values():
            newest = group[-1]
            older = group[:-1] if args.all_previous else group[-2:-1]
            for previous in older:
                reports.append(compare_pdfs(previous, newest, args.subject))

    if not args.quiet:
        for report in reports:
            print_report(report)
            print()
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        payload = reports[0] if len(reports) == 1 else {"reports": reports}
        Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                                  encoding="utf-8")
        if not args.quiet:
            print(f"hisobot: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
