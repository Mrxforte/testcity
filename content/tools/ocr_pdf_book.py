"""OCR a scanned textbook PDF into the same text layout used by the pipeline.

Renders each page with PyMuPDF and recognises the text with RapidOCR
(ONNX, no external binaries). Output keeps `<<<PAGE n>>>` markers so
`extract_mavzu_book.py` / `segment_book.py` can consume it.

Usage:
  python content/tools/ocr_pdf_book.py --pdf <path> --out <txt> [--dpi 200] [--pages 1-160]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR


def render(page, dpi: int) -> np.ndarray:
    pix = page.get_pixmap(dpi=dpi)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n >= 3:
        img = img[:, :, :3][:, :, ::-1]  # RGB -> BGR
    return np.ascontiguousarray(img)


def page_text(engine: RapidOCR, image: np.ndarray) -> str:
    result, _ = engine(image)
    if not result:
        return ""
    lines = []
    for box, text, score in result:
        try:
            confidence = float(score)
        except (TypeError, ValueError):
            confidence = 1.0
        if confidence < 0.4:
            continue
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        lines.append((min(ys), min(xs), text.strip()))
    lines.sort(key=lambda item: (round(item[0] / 12), item[1]))
    return "\n".join(t for _, _, t in lines if t)


def parse_pages(spec: str, total: int) -> tuple[int, int]:
    if not spec:
        return 1, total
    if "-" in spec:
        a, b = spec.split("-", 1)
        return int(a), min(int(b), total)
    return int(spec), min(int(spec), total)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--pages", default="")
    parser.add_argument("--resume", action="store_true",
                        help="keep the pages already in --out and continue after them")
    args = parser.parse_args()

    doc = pymupdf.open(args.pdf)
    first, last = parse_pages(args.pages, len(doc))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    done: set[int] = set()
    if args.resume and out.exists():
        raw = out.read_text(encoding="utf-8")
        done = {int(m.group(1)) for m in re.finditer(r"(?m)^<<<PAGE (\d+)>>>", raw)}
        if done:
            print(f"resuming after {max(done)} (already done: {len(done)})", flush=True)

    engine = RapidOCR()
    with out.open("a" if done else "w", encoding="utf-8") as handle:
        for number in range(first, last + 1):
            if number in done:
                continue
            page = doc[number - 1]
            text = page_text(engine, render(page, args.dpi))
            handle.write(f"<<<PAGE {number}>>>\n{text}\n")
            handle.flush()
            print(f"page {number}/{last}: {len(text)} chars", flush=True)

    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
