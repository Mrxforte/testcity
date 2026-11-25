"""Inventory the PDF library: publication year, edition, pages, part.

The PDFs live outside the repository (for example ``Desktop/Darsliklar``) and are
never copied into ``content/`` (RULES.md U6). Only factual metadata is stored:

    content/library/books.json     subject -> grade -> every book + year

Year is read from the title page / colophon (first 4 and last 2 pages). When the
title page is a scan (no text layer) ``--ocr-missing`` renders it with RapidOCR.
The PDF creation date is used only as a clearly marked low-confidence fallback.

Usage (from testcity/):
  python content/tools/book_library.py --root "C:/Users/Azamat/Desktop/Darsliklar"
  python content/tools/book_library.py --root "C:/Users/Azamat/Desktop/Darsliklar" --ocr-missing
  python content/tools/book_library.py --write-content-meta   # write source/metadata.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

CONTENT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = CONTENT / "library" / "books.json"

# The Desktop library has duplicated folder names for the same subject; content/
# keeps one canonical folder per subject (RULES.md 2).
SUBJECT_ALIASES = {
    "chaqiruvga-qadar-tayyorgarlik": "chaqiruv-tayyorgarligi",
    "iqtisodiy-bilim-asoslari": "iqtisod",
    "tadbirkorlik": "iqtisod",
    "milliy-goya": "milliy-istiqlol-goyasi",
    "atrofimizdagi-olam": "tabiatshunoslik",
}


def canonical_subject(folder: str) -> str:
    return SUBJECT_ALIASES.get(folder, folder)

YEAR_RE = re.compile(r"(?<!\d)(19[5-9]\d|20[0-4]\d)(?!\d)")
NUMBER_EDITION_RE = re.compile(r"(?<!\d)(\d{1,2})\s*[-\u2013]?\s*nashr", re.IGNORECASE)
PART_RE = re.compile(r"(?<!\d)(\d{1,2})[-\s]?qism", re.IGNORECASE)
GRADE_RE = re.compile(r"(?<!\d)(\d{1,2})[-\s]?sinf", re.IGNORECASE)

ORDINAL_UNITS = {
    "birinchi": 1, "ikkinchi": 2, "uchinchi": 3, "tortinchi": 4, "beshinchi": 5,
    "oltinchi": 6, "yettinchi": 7, "sakkizinchi": 8, "toqqizinchi": 9, "oninchi": 10,
}
ORDINAL_TENS = {
    "on": 10, "yigirma": 20, "ottiz": 30, "qirq": 40, "ellik": 50,
    "oltmish": 60, "yetmish": 70, "sakson": 80, "toqson": 90,
}
UNIT_ALTERNATION = "|".join(sorted(ORDINAL_UNITS, key=len, reverse=True))
TENS_ALTERNATION = "|".join(sorted(ORDINAL_TENS, key=len, reverse=True))
ORDINAL_EDITION_RE = re.compile(
    rf"\b(?:(?P<tens>{TENS_ALTERNATION})\s+)?(?P<unit>{UNIT_ALTERNATION})\s+nashr",
    re.IGNORECASE,
)

BOOK_KINDS = (
    ("daftar", "daftar"),
    ("методика", "metodika"),
    ("metodika", "metodika"),
    ("alifbe", "alifbe"),
    ("oqish", "oqish"),
    ("yozuv", "daftar"),
)


def normalize(text: str) -> str:
    """Lowercase and drop the apostrophes that Uzbek ordinals use."""
    return re.sub(r"[\u2018\u2019\u02bb\u02bc'`]", "", text.lower())


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def name_tokens(name: str) -> tuple[str, ...]:
    """Stable token set for matching a PDF stem with a content book folder."""
    slug = re.sub(r"[^a-z0-9]+", "-", normalize(name))
    tokens = [token for token in slug.split("-") if token and token != "sinf"]
    return tuple(sorted(tokens))


def guess_grade(path: Path, stem: str) -> int:
    for source in (path.parent.name, stem):
        match = GRADE_RE.search(source)
        if match:
            return int(match.group(1))
    match = re.match(r"(\d{1,2})", stem)
    return int(match.group(1)) if match else 0


def guess_part(stem: str) -> int | None:
    match = PART_RE.search(stem)
    return int(match.group(1)) if match else None


def guess_kind(stem: str) -> str:
    low = normalize(stem)
    for needle, kind in BOOK_KINDS:
        if needle in low:
            return kind
    return "darslik"


def parse_year(lines: list[str], early_count: int | None = None
               ) -> tuple[int | None, str, str, list[int]]:
    """(year, source, confidence, candidates) from title-page/colophon lines.

    ``early_count`` — how many leading lines come from the title pages (first 2
    pages). A bare year is trusted there; a year deep in the colophon needs a
    publication hint, otherwise it is a citation.
    """
    if early_count is None:
        early_count = len(lines)
    scored: list[tuple[int, int, int, str]] = []  # (score, early, year, line)
    for index, line in enumerate(lines):
        for match in YEAR_RE.finditer(line):
            year = int(match.group(1))
            scored.append((_line_score(line), 1 if index < early_count else 0, year, clean(line)))
    if not scored:
        return None, "none", "none", []

    scored.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    score, early, year, _line = scored[0]
    if score == 0 and not early:
        return None, "none", "none", sorted({item[2] for item in scored})
    confidence = "high" if score >= 4 else ("medium" if score >= 1 else "low")
    candidates = sorted({item[2] for item in scored})
    return year, "title_page", confidence, candidates


def _line_score(line: str) -> int:
    low = line.lower()
    score = 0
    if "toshkent" in low:
        score += 6  # "TOSHKENT- 2020" is the imprint: the printed edition year
    if any(hint in low for hint in ("nashri", "nashriyot", "nmiu")):
        score += 4
    if any(hint in low for hint in ("bosishga ruxsat", "original-maket")):
        score += 2
    if "isbn" in low:
        score += 1
    return score


def parse_edition(lines: list[str]) -> tuple[int | None, str]:
    for line in lines:
        low = normalize(line)
        match = NUMBER_EDITION_RE.search(low)
        if match:
            return int(match.group(1)), clean(line)[:160]
        match = ORDINAL_EDITION_RE.search(low)
        if match:
            value = ORDINAL_UNITS[match.group("unit")]
            if match.group("tens"):
                value += ORDINAL_TENS[match.group("tens")]
            return value, clean(line)[:160]
    return None, ""


def pdf_creation_year(metadata: dict) -> int | None:
    raw = str(metadata.get("creationDate") or "")
    match = re.search(r"D:(\d{4})", raw)
    if not match:
        return None
    year = int(match.group(1))
    return year if 1990 <= year <= 2100 else None


_OCR_ENGINE = None


def ocr_pages(doc, indices: list[int], dpi: int = 200) -> str:
    """Title-page text when the page is a scan; empty when RapidOCR is absent."""
    global _OCR_ENGINE
    try:
        import numpy as np
        import pymupdf
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        return ""
    if _OCR_ENGINE is None:
        _OCR_ENGINE = RapidOCR()
    chunks: list[str] = []
    for index in indices:
        if not 0 <= index < doc.page_count:
            continue
        try:
            pix = doc[index].get_pixmap(dpi=dpi)
        except Exception:
            continue
        image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n >= 3:
            image = image[:, :, :3][:, :, ::-1]
        try:
            result, _ = _OCR_ENGINE(np.ascontiguousarray(image))
        except Exception:
            continue
        for _box, text, score in result or []:
            try:
                if float(score) >= 0.4:
                    chunks.append(text)
            except (TypeError, ValueError):
                continue
    return "\n".join(chunks)


def boundary_text(doc) -> tuple[str, list[str], int]:
    """Text of the title pages (first 3) and colophon (last 2).

    Page 4+ often holds annotations/bibliography; a cited "Toshkent, 1997"
    line there must not outrank the imprint year on the title page.
    Returns ``(text, lines, early_count)`` where ``early_count`` marks the
    lines that came from the first three (title/imprint) pages.
    """
    indices: list[int] = []
    for index in [0, 1, 2, doc.page_count - 2, doc.page_count - 1]:
        if 0 <= index < doc.page_count and index not in indices:
            indices.append(index)
    chunks: list[str] = []
    early_lines = 0
    for position, index in enumerate(indices):
        try:
            body = doc[index].get_text("text")
        except Exception:  # a damaged page must not lose the whole book
            continue
        chunks.append(body)
        if position < 3:  # title page + imprint/CIP
            early_lines += len([line for line in body.splitlines() if line.strip()])
    text = "\n".join(chunks)
    return text, [clean(line) for line in text.splitlines() if line.strip()], early_lines


def scan_book(path: Path, root: Path, ocr_missing: bool = False,
              hash_files: bool = False) -> dict:
    import pymupdf

    stem = path.stem
    rel = path.relative_to(root).as_posix()
    folder = path.relative_to(root).parts[0]
    record = {
        "id": rel[: -len(".pdf")],
        "subject": canonical_subject(folder),
        "subject_folder": folder,
        "grade": guess_grade(path, stem),
        "part": guess_part(stem),
        "kind": guess_kind(stem),
        "file": rel,
        "title": stem,
        "pages": 0,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "year": None,
        "year_source": "none",
        "year_confidence": "none",
        "year_candidates": [],
        "edition": None,
        "edition_text": "",
        "has_text_layer": False,
        "pdf_created": "",
        "producer": "",
        "sha256": None,
    }
    doc = pymupdf.open(str(path))
    try:
        record["pages"] = doc.page_count
        metadata = doc.metadata or {}
        record["producer"] = clean(metadata.get("producer") or "")[:80]
        created_year = pdf_creation_year(metadata)
        record["pdf_created"] = f"{created_year}-01-01" if created_year else ""

        text, lines, early_count = boundary_text(doc)
        record["has_text_layer"] = len(text.strip()) >= 200
        year, source, confidence, candidates = parse_year(lines, early_count)
        edition, edition_text = parse_edition(lines)

        used_ocr = False
        if year is None and ocr_missing:
            ocr_indices = [index for index in (0, 1, 2, doc.page_count - 1)
                           if 0 <= index < doc.page_count]
            ocr_text = ocr_pages(doc, sorted(set(ocr_indices)))
            if ocr_text:
                used_ocr = True
                ocr_lines = [clean(line) for line in ocr_text.splitlines() if line.strip()]
                year, _source, confidence, candidates = parse_year(ocr_lines)
                if edition is None:
                    edition, edition_text = parse_edition(ocr_lines)
                source = "ocr_title_page" if year is not None else "none"

        if year is None and created_year:
            year, source, confidence = created_year, "pdf_metadata", "low"

        record.update({
            "year": year,
            "year_source": source,
            "year_confidence": confidence,
            "year_candidates": candidates,
            "edition": edition,
            "edition_text": edition_text,
            "ocr_used": used_ocr,
        })
    finally:
        doc.close()

    if hash_files:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        record["sha256"] = digest.hexdigest()
    return record


def summarize(items: list[dict], root: Path) -> dict:
    items = sorted(items, key=lambda item: (item["subject"], item["grade"] or 0,
                                            item["part"] or 0, item["file"]))
    subjects: dict[str, dict] = {}
    for item in items:
        bucket = subjects.setdefault(item["subject"], {"books": 0, "with_year": 0, "years": []})
        bucket["books"] += 1
        if item["year"]:
            bucket["with_year"] += 1
            bucket["years"].append(item["year"])
    for bucket in subjects.values():
        bucket["years"] = [min(bucket["years"]), max(bucket["years"])] if bucket["years"] else []

    return {
        "schema": "content/library/books.json",
        "version": 1,
        "generated": date.today().isoformat(),
        "root": root.as_posix(),
        "counts": {
            "books": len(items),
            "with_year": sum(1 for item in items if item["year"]),
            "missing_year": sum(1 for item in items if not item["year"]),
            "ocr_used": sum(1 for item in items if item.get("ocr_used")),
        },
        "subjects": dict(sorted(subjects.items())),
        "items": items,
    }


def scan_library(root: Path, ocr_missing: bool = False, hash_files: bool = False,
                 quiet: bool = False) -> dict:
    files = sorted(root.rglob("*.pdf"))
    items: list[dict] = []
    for index, path in enumerate(files, start=1):
        try:
            items.append(scan_book(path, root, ocr_missing, hash_files))
        except Exception as exc:  # one broken PDF must not abort the library
            print(f"WARN {path}: {exc}", file=sys.stderr)
            continue
        if not quiet and index % 25 == 0:
            print(f"  scanned {index}/{len(files)}", flush=True)
    return summarize(items, root)


def content_book_dirs() -> list[Path]:
    books: list[Path] = []
    for profile in sorted(CONTENT.glob("*/PROFILE.json")):
        books_dir = profile.parent / "books"
        if books_dir.is_dir():
            books.extend(sorted(p for p in books_dir.iterdir() if p.is_dir()))
    return books


# content folder -> library PDF title when the names differ substantially
CONTENT_BOOK_ALIASES = {
    ("kimyo", "10-sinf_Kimyo"): "10-sinf-organik-kimyo",
    ("kimyo", "11-sinf_Kimyo"): "11-sinf-umumiy-kimyo",
}


def source_page_count(book_dir: Path) -> int:
    """Page count of the text the content was actually built from (not the raw dump)."""
    files = sorted((book_dir / "source").glob("*.txt"))
    ordered = ([p for p in files if not p.name.endswith((".raw.txt", ".ocr.txt", ".clean.txt"))]
               + [p for p in files if p.name.endswith((".clean.txt", ".ocr.txt"))]
               + [p for p in files if p.name.endswith(".raw.txt")])
    for path in ordered:
        text = path.read_text(encoding="utf-8", errors="replace")
        pages = text.count("<<<PAGE ")
        if pages:
            return pages
    return 0


def write_content_meta(inventory: dict) -> tuple[int, list[str]]:
    by_subject: dict[str, list[dict]] = {}
    for item in inventory["items"]:
        by_subject.setdefault(item["subject"], []).append(item)

    written = 0
    unmatched: list[str] = []
    for book_dir in content_book_dirs():
        subject = book_dir.parent.parent.name
        alias_title = CONTENT_BOOK_ALIASES.get((subject, book_dir.name))
        tokens = name_tokens(alias_title or book_dir.name)
        matches = [item for item in by_subject.get(subject, [])
                   if name_tokens(item["title"]) == tokens]
        if not matches:
            unmatched.append(f"{subject}/{book_dir.name}")
            continue
        # The content was built from one specific PDF: prefer the edition whose
        # page count matches the stored text, then the newest edition.
        pages = source_page_count(book_dir)
        same_pages = [item for item in matches if item.get("pages") == pages]
        pool = same_pages or matches
        match = sorted(pool, key=lambda item: (item["year"] or 0, item["edition"] or 0))[-1]
        payload = {
            "year": match["year"],
            "edition": match["edition"],
            "edition_text": match["edition_text"],
            "pages": match["pages"],
            "file": match["file"],
            "year_source": match["year_source"],
            "year_confidence": match["year_confidence"],
            "source": "content/library/books.json",
        }
        if pages and not same_pages:
            # The stored text came from a file the library does not have; the year
            # is the closest catalogue entry, so it must not be treated as exact.
            payload["year_confidence"] = "uncertain"
            payload["page_mismatch"] = {"library_pages": match["pages"], "content_pages": pages}
        if len(matches) > 1:
            payload["candidates"] = [
                {"file": item["file"], "year": item["year"], "edition": item["edition"]}
                for item in sorted(matches, key=lambda item: (item["year"] or 0,
                                                              item["edition"] or 0))
            ]
            payload["ambiguous"] = True
        target = book_dir / "source" / "metadata.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                          encoding="utf-8")
        written += 1
    return written, unmatched


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inventory textbook PDFs and publication years")
    parser.add_argument("--root", default="", help="PDF library root (subject/grade/file.pdf)")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--ocr-missing", action="store_true",
                        help="OCR the title page when no year is found in the text layer")
    parser.add_argument("--hash", action="store_true", help="also store sha256 (slow on 3 GB)")
    parser.add_argument("--renormalize", action="store_true",
                        help="apply SUBJECT_ALIASES to an existing --out without rescanning")
    parser.add_argument("--write-content-meta", action="store_true",
                        help="write content/<fan>/books/<kitob>/source/metadata.json")
    parser.add_argument("--only", action="append", default=[],
                        help="scan only these relative paths/globs (repeatable, merges into --out)")
    parser.add_argument("--list", dest="list_books", action="store_true",
                        help="print every book with its year and edition")
    parser.add_argument("--subject", default="", help="filter --list by subject folder")
    parser.add_argument("--missing", action="store_true",
                        help="with --list: only books without a year")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.renormalize:
        out = Path(args.out)
        if not out.exists():
            print(f"ERROR: inventar yo'q -> {out}", file=sys.stderr)
            return 1
        inventory = json.loads(out.read_text(encoding="utf-8"))
        for item in inventory["items"]:
            folder = item.get("subject_folder") or item["subject"]
            item["subject_folder"] = folder
            item["subject"] = canonical_subject(folder)
        inventory = summarize(inventory["items"], Path(inventory.get("root", "")))
        out.write_text(json.dumps(inventory, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
        counts = inventory["counts"]
        print(f"{counts['books']} kitob qayta nomlandi -> {out}")
        for subject, summary in inventory["subjects"].items():
            print(f"  {subject:28s} {summary['books']:3d} kitob")
        return 0

    if args.root:
        root = Path(args.root)
        if not root.is_dir():
            print(f"ERROR: root topilmadi -> {root}", file=sys.stderr)
            return 1
        if args.only:
            targets = []
            for pattern in args.only:
                targets.extend(sorted(root.glob(pattern)) if any(ch in pattern for ch in "*?[")
                               else [root / pattern])
            targets = sorted({path for path in targets if path.is_file()})
            if not targets:
                print(f"ERROR: --only bo'yicha PDF topilmadi -> {args.only}", file=sys.stderr)
                return 1
            out = Path(args.out)
            existing = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"items": []}
            by_file = {item["file"]: item for item in existing.get("items", [])}
            for path in targets:
                record = scan_book(path, root, args.ocr_missing, args.hash)
                by_file[record["file"]] = record
                if not args.quiet:
                    print(f"  {record['file']}: year={record['year']} "
                          f"edition={record['edition']} ({record['year_source']})")
            inventory = summarize(list(by_file.values()), root)
        else:
            inventory = scan_library(root, args.ocr_missing, args.hash, args.quiet)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(inventory, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
        if not args.quiet and not args.only:
            counts = inventory["counts"]
            print(f"{counts['books']} kitob -> {out}")
            print(f"  yil topildi: {counts['with_year']}, yo'q: {counts['missing_year']}, "
                  f"OCR: {counts['ocr_used']}")
            for subject, summary in inventory["subjects"].items():
                years = f"{summary['years'][0]}-{summary['years'][1]}" if summary["years"] else "-"
                print(f"  {subject:28s} {summary['books']:3d} kitob  {years}")
    else:
        out = Path(args.out)
        if not out.exists():
            print(f"ERROR: --root bering (inventar yo'q: {out})", file=sys.stderr)
            return 1
        inventory = json.loads(out.read_text(encoding="utf-8"))

    if args.list_books:
        rows = [item for item in inventory["items"]
                if (not args.subject or item["subject"] == args.subject)
                and (not args.missing or not item["year"])]
        for item in rows:
            year = item["year"] if item["year"] else "-"
            edition = f"{item['edition']}-nashr" if item["edition"] else "-"
            print(f"{item['file']:74} {str(year):>5}  {edition:8}  "
                  f"{item['year_source']}/{item['year_confidence']}")

    if args.write_content_meta:
        written, unmatched = write_content_meta(inventory)
        print(f"content metadata yozildi: {written} kitob")
        if unmatched:
            print(f"  mos kelmadi: {len(unmatched)}")
            for name in unmatched[:20]:
                print(f"    {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
