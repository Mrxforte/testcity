"""Extract a textbook PDF's text layer into the content pipeline format.

Uses the shared tool `content/tools/pdf_to_text.py`, so the output carries
`<<<PAGE n>>>` markers and can be segmented right away with
`content/tools/extract_mavzu_book.py`.

Usage:
  python manage.py pdf_to_text media/books/pdfs/8-sinf_Jahon_tarixi.pdf \
      --out content/tarix/books/8-sinf_Jahon_tarixi/source/Jahon_tarixi.raw.txt
  python manage.py pdf_to_text kimyo-9.pdf --subject kimyo
  python manage.py pdf_to_text book.pdf --pages 1-40 --no-layout
  python manage.py pdf_to_text geo.pdf --subject geografiya --drop-watermark
  python manage.py pdf_to_text ona-tili.pdf --subject ona-tili --drop-watermark --repair-glyphs

Only the extracted text is stored under `content/<subject>/`; the PDF itself is
never copied into the repository.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

TOOL_PATH = Path(__file__).resolve().parents[3] / "content" / "tools" / "pdf_to_text.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("content_pdf_to_text", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise CommandError(f"cannot load {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Command(BaseCommand):
    help = "PDF kitob matnini ajratib oladi (<<<PAGE n>>> formatida)"

    def add_arguments(self, parser):
        parser.add_argument("pdf", help="PDF fayl yo'li")
        parser.add_argument("--out", default="", help="natijani faylga yozish (default: stdout)")
        parser.add_argument("--subject", default="", help="fan papkasi, masalan kimyo yoki informatika")
        parser.add_argument("--book", default="", help="fan ichidagi kitob papkasi (default: PDF nomi)")
        parser.add_argument("--name", default="", help="manba fayl nomi (default: PDF nomi)")
        parser.add_argument("--pages", default="", help="sahifa oralig'i, masalan 1-160")
        parser.add_argument("--no-layout", action="store_true", help="bo'shliqlarsiz oddiy matn")
        parser.add_argument("--drop-watermark", action="store_true",
                            help="sayt suv belgisi gliflarini va footer qatorini tashlash (R6)")
        parser.add_argument("--repair-glyphs", action="store_true",
                            help="takror chizilgan gliflar va ligatura bo'shliqlarini tuzatish (R6)")

    def handle(self, *args, **options):
        tool = load_tool()
        pdf = Path(options["pdf"])
        if not pdf.exists():
            raise CommandError(f"PDF topilmadi: {pdf}")

        blocks = tool.page_blocks(pdf, options["pages"], not options["no_layout"],
                                  drop_watermark=options["drop_watermark"],
                                  repair_glyphs=options["repair_glyphs"])
        text = tool.render_blocks(blocks)
        empty = sum(1 for _n, body in blocks if len(body.strip()) < tool.MIN_PAGE_CHARS)
        out = tool.resolve_out(pdf, options["out"], options["subject"], options["book"], options["name"])

        if out:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"{out}: {len(blocks)} sahifa, {out.stat().st_size} bayt"))
        else:
            sys.stdout.write(text)

        if empty:
            self.stdout.write(
                self.style.WARNING(
                    f"{empty}/{len(blocks)} sahifada matn qatlami yo'q — skan PDF uchun ocr_pdf_book.py ishlating"
                )
            )
