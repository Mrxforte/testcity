"""Extract the text layer of a textbook PDF for the content pipeline.

Each page is written as a `<<<PAGE n>>>` block — the exact format
`extract_mavzu_book.py` consumes — so a digital PDF goes straight into
segmentation. Scanned books have no text layer: this tool reports the empty
pages, run `ocr_pdf_book.py` for those instead.

Layout mode (default) keeps indentation and inner spacing, which preserves the
textbook's paragraph structure; `--no-layout` gives plain flowing text.

`--drop-watermark` removes the diagonal site watermark (large decorative glyphs
that land inside words, e.g. "i//qtisodiyotining") and the "testmakon.uz · bepul
darsliklar" footer line. Needed for books whose watermark is drawn as text.

`--repair-glyphs` undoes two PDF drawing tricks the "Ona tili" books use:
false-bold headings are drawn twice at the same coordinates (text reads
"2200--mmaasshhqq"), and "fi"/"fl" ligature glyphs carry a phantom space that
pdfplumber turns into "grafi ka". Duplicate glyphs and spaces that overlap the
previous glyph are dropped before the page text is read.

Usage (from testcity/):
  python content/tools/pdf_to_text.py --pdf media/books/pdfs/8-sinf_Jahon_tarixi.pdf \
      --out content/tarix/books/8-sinf_Jahon_tarixi/source/Jahon_tarixi.raw.txt
  python content/tools/pdf_to_text.py --pdf kimyo-9.pdf --subject kimyo   # -> content/kimyo/books/kimyo-9/source/kimyo-9.txt
  python content/tools/pdf_to_text.py --pdf geo.pdf --subject geografiya --drop-watermark
  python content/tools/pdf_to_text.py --pdf book.pdf --pages 1-20 --no-layout   # stdout

Only the extracted text is kept in a subject folder — the PDF itself is never
copied into `content/`.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterator

try:
    import pdfplumber
except ImportError:  # pragma: no cover - dependency is in requirements.txt
    raise SystemExit("pdfplumber is missing: pip install -r requirements.txt")

CONTENT_ROOT = Path(__file__).resolve().parents[1]
MIN_PAGE_CHARS = 20
WATERMARK_MIN_SIZE = 20  # decorative diagonal glyphs are drawn far larger than body text
FOOTER_RE = re.compile(r"^\s*testmakon\.uz\s*[·•]\s*bepul darsliklar\s*$")


def clean_page(text: str, drop_footer: bool = False) -> str:
    """Drop trailing spaces and outer blank lines; keep indentation and gaps."""
    lines = [line.rstrip() for line in text.split("\n")]
    if drop_footer:
        lines = [line for line in lines if not FOOTER_RE.match(line)]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def is_watermark_glyph(obj: dict) -> bool:
    return obj.get("object_type") == "char" and (obj.get("size") or 0) >= WATERMARK_MIN_SIZE


def repair_glyph_artifacts(page):
    """Drop the second copy of false-bold glyphs and phantom ligature spaces."""
    remove: set[int] = set()
    seen: set[tuple] = set()
    previous = None
    for char in page.chars:
        key = (char["text"], round(char["x0"], 2), round(char["top"], 2),
               round(char["size"], 2), char.get("fontname"))
        if key in seen:
            remove.add(id(char))
            continue
        seen.add(key)
        if (previous is not None and char["text"].isspace()
                and char["x0"] < previous["x1"] - 0.5):
            remove.add(id(char))  # space drawn inside the preceding ligature glyph
            continue
        if not char["text"].isspace():
            previous = char
    if not remove:
        return page
    return page.filter(lambda obj: id(obj) not in remove)


def parse_pages(spec: str, total: int) -> tuple[int, int]:
    if not spec:
        return 1, total
    if "-" in spec:
        first, last = spec.split("-", 1)
        return int(first), min(int(last), total)
    return int(spec), min(int(spec), total)


def extract_pages(
    pdf_path: str | Path, pages: str = "", layout: bool = True, engine: str = "pdfplumber",
    drop_watermark: bool = False, repair_glyphs: bool = False,
) -> Iterator[tuple[int, str]]:
    """Yield (page number, cleaned text) for every requested page."""
    if engine == "pymupdf":
        yield from _extract_pymupdf(pdf_path, pages)
        return
    with pdfplumber.open(pdf_path) as pdf:
        total = len(pdf.pages)
        first, last = parse_pages(pages, total)
        for number in range(first, last + 1):
            try:
                page = pdf.pages[number - 1]
                if drop_watermark:
                    page = page.filter(lambda obj: not is_watermark_glyph(obj))
                if repair_glyphs:
                    page = repair_glyph_artifacts(page)
                text = page.extract_text(layout=layout) or ""
            except Exception as exc:  # unreadable page must not abort the book
                print(f"page {number}: {exc}", file=sys.stderr)
                text = ""
            yield number, clean_page(text, drop_footer=drop_watermark)


def _extract_pymupdf(pdf_path: str | Path, pages: str) -> Iterator[tuple[int, str]]:
    """PyMuPDF keeps subscripts inline ("H2SO4"), which chemistry needs."""
    try:
        import pymupdf
    except ImportError:  # pragma: no cover - dependency is in requirements.txt
        raise SystemExit("PyMuPDF is missing: pip install -r requirements.txt")
    doc = pymupdf.open(str(pdf_path))
    total = len(doc)
    first, last = parse_pages(pages, total)
    for number in range(first, last + 1):
        try:
            text = doc[number - 1].get_text("text") or ""
        except Exception as exc:
            print(f"page {number}: {exc}", file=sys.stderr)
            text = ""
        yield number, clean_page(text)
    doc.close()


def page_blocks(
    pdf_path: str | Path, pages: str = "", layout: bool = True, engine: str = "pdfplumber",
    drop_watermark: bool = False, repair_glyphs: bool = False,
) -> list[tuple[int, str]]:
    return list(extract_pages(pdf_path, pages, layout, engine, drop_watermark, repair_glyphs))


def render_blocks(blocks: list[tuple[int, str]]) -> str:
    return "\n".join(f"<<<PAGE {number}>>>\n{text}" for number, text in blocks) + "\n"


def extract_text(pdf_path: str | Path, pages: str = "", layout: bool = True,
                 engine: str = "pdfplumber", drop_watermark: bool = False,
                 repair_glyphs: bool = False) -> str:
    """Whole (or partial) PDF as pipeline-ready text with page markers."""
    return render_blocks(page_blocks(pdf_path, pages, layout, engine, drop_watermark,
                                     repair_glyphs))


def resolve_out(
    pdf_path: str | Path, out: str = "", subject: str = "", book: str = "", name: str = ""
) -> Path | None:
    """Explicit `--out` wins; otherwise `content/<subject>/books/<book>/source/<name>.txt`.

    The PDF itself is never copied: a subject folder keeps only the extracted
    text, exactly like `content/tarix/`.
    """
    if out:
        return Path(out)
    if not subject:
        return None
    stem = Path(pdf_path).stem
    return CONTENT_ROOT / subject / "books" / (book or stem) / "source" / f"{name or stem}.txt"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract a textbook PDF's text layer")
    parser.add_argument("--pdf", required=True, help="path to the PDF book")
    parser.add_argument("--out", default="", help="write here instead of stdout")
    parser.add_argument("--subject", default="", help="subject folder, e.g. kimyo or informatika")
    parser.add_argument("--book", default="", help="book folder inside the subject (default: PDF name)")
    parser.add_argument("--name", default="", help="source file name (default: PDF name)")
    parser.add_argument("--pages", default="", help="page range, e.g. 1-160 or 12")
    parser.add_argument("--no-layout", action="store_true", help="plain text without indentation")
    parser.add_argument("--drop-watermark", action="store_true",
                        help="drop the diagonal site watermark glyphs and footer line")
    parser.add_argument("--repair-glyphs", action="store_true",
                        help="drop duplicated false-bold glyphs and phantom ligature spaces")
    parser.add_argument("--engine", default="pdfplumber", choices=("pdfplumber", "pymupdf"),
                        help="pymupdf keeps subscripts inline (use it for chemistry)")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        blocks = page_blocks(args.pdf, args.pages, not args.no_layout, args.engine,
                             args.drop_watermark, args.repair_glyphs)
    except FileNotFoundError:
        print(f"ERROR: PDF not found -> {args.pdf}", file=sys.stderr)
        return 1

    text = render_blocks(blocks)
    empty = sum(1 for _number, body in blocks if len(body.strip()) < MIN_PAGE_CHARS)
    out = resolve_out(args.pdf, args.out, args.subject, args.book, args.name)

    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out} ({len(blocks)} pages, {out.stat().st_size} bytes)", file=sys.stderr)
    else:
        print(text)

    if empty:
        print(
            f"WARNING: {empty}/{len(blocks)} pages have no text layer "
            "(scanned book? use ocr_pdf_book.py)",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
