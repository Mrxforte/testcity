"""OCR the scanned files an extraction run could not read.

`exam_extract.py` reports `text_layer: false` when a PDF is a pure scan: there is
no text to parse, so the item count is silently zero. This tool reads that
summary, renders each scanned page and recognises the text with RapidOCR, writing
`<<<PAGE n>>>` text files that `exam_extract.py` can consume like any other .txt.

Resumable: an existing non-empty output file is skipped, so an interrupted run
continues where it stopped.

    python content/tools/ocr_inbox.py --summary <dir>/_summary.json \
        --source "C:\\Users\\...\\Telegram Desktop" --out <dir>/ocr
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pymupdf  # noqa: E402
from rapidocr_onnxruntime import RapidOCR  # noqa: E402

from ocr_pdf_book import page_text, render  # noqa: E402


def scanned_files(summary_path: Path) -> list[str]:
    payload = json.loads(summary_path.read_text(encoding="utf-8"))
    return [row["file"] for row in payload.get("files_detail") or []
            if row.get("text_layer") is False]


def ocr_file(engine: RapidOCR, pdf: Path, target: Path, dpi: int) -> tuple[int, int]:
    """OCR one PDF; returns (pages, characters)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    pages = 0
    chars = 0
    tmp = target.with_suffix(".part")
    with tmp.open("w", encoding="utf-8") as handle, pymupdf.open(pdf) as doc:
        for number, page in enumerate(doc, 1):
            try:
                text = page_text(engine, render(page, dpi))
            except Exception:  # one broken page must not lose the whole file
                text = ""
            handle.write(f"<<<PAGE {number}>>>\n{text}\n")
            pages += 1
            chars += len(text)
            handle.flush()
    tmp.replace(target)
    return pages, chars


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Skanerlangan PDF'larni OCR qilish")
    parser.add_argument("--summary", required=True, help="exam_extract --summary hisoboti")
    parser.add_argument("--source", required=True, help="PDF'lar turgan papka")
    parser.add_argument("--out", required=True, help="OCR matnlari yoziladigan papka")
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--limit", type=int, default=0, help="faqat birinchi N fayl (sinov)")
    args = parser.parse_args(argv)

    source = Path(args.source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    names = scanned_files(Path(args.summary))
    if args.limit:
        names = names[:args.limit]
    engine = RapidOCR()
    done = skipped = failed = 0
    total_pages = total_chars = 0

    for position, name in enumerate(names, 1):
        pdf = source / name
        target = out / f"{Path(name).stem}.txt"
        if target.exists() and target.stat().st_size > 0:
            skipped += 1
            continue
        if not pdf.exists():
            print(f"  YO'Q  {name}")
            failed += 1
            continue
        started = time.time()
        try:
            pages, chars = ocr_file(engine, pdf, target, args.dpi)
        except Exception as exc:
            print(f"  XATO  {name}: {type(exc).__name__}: {exc}")
            failed += 1
            continue
        done += 1
        total_pages += pages
        total_chars += chars
        print(f"  [{position}/{len(names)}] {name[:55]:55s} {pages:4d} bet, "
              f"{chars:6d} belgi, {time.time() - started:.0f}s")

    print(f"\nOCR: {done} fayl | o'tkazildi: {skipped} | xato: {failed} | "
          f"betlar: {total_pages} | belgilar: {total_chars}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
