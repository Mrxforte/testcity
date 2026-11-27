"""The `<<<PAGE n>>>` text format shared by every stage.

`source/<Nomi>.txt` is a single file with one marker per PDF page:

```
<<<PAGE 1>>>
matn...
<<<PAGE 2>>>
matn...
```

Everything that slices, counts or merges book text goes through this module, so
the marker syntax has exactly one definition.
"""
from __future__ import annotations

import re
from pathlib import Path

PAGE_MARK = re.compile(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$")
# Lines every library PDF carries: the aggregator watermark is not book text.
WATERMARK_RE = re.compile(
    r"(?i)(https?://|www\.|bepul darsliklar|testmakon|eduportal|darsliklar\.uz|telegram)")


def split_pages(text: str) -> list[tuple[int, str]]:
    """[(page_number, body)] in file order; text before the first marker is dropped."""
    marks = list(PAGE_MARK.finditer(text))
    pages: list[tuple[int, str]] = []
    for index, mark in enumerate(marks):
        stop = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        pages.append((int(mark.group(1)), text[mark.end():stop]))
    return pages


def page_bodies(text: str) -> dict[int, str]:
    """{page_number: body} — later duplicates win."""
    return {number: body for number, body in split_pages(text)}


def count_pages(path: Path) -> int:
    path = Path(path)
    if not path.exists():
        return 0
    return len(PAGE_MARK.findall(path.read_text(encoding="utf-8", errors="replace")))


def count_pages_in(text: str) -> int:
    return len(PAGE_MARK.findall(text or ""))


def page_text(body: str) -> str:
    """A page body without watermark/URL lines."""
    return "\n".join(line for line in body.splitlines()
                     if not WATERMARK_RE.search(line)).strip()


def dedupe_pages(path: Path) -> int:
    """Keep the first copy of every page; returns how many pages survived (0 = no change).

    An interrupted OCR run can append the same page twice; the pipeline must not
    count that page twice in coverage or repeat its text in a chunk.
    """
    path = Path(path)
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8", errors="replace")
    marks = list(PAGE_MARK.finditer(text))
    if not marks:
        return 0
    pages: dict[int, str] = {}
    for index, mark in enumerate(marks):
        stop = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        pages.setdefault(int(mark.group(1)), text[mark.start():stop])
    if len(pages) == len(marks):
        return 0
    head = text[: marks[0].start()]
    path.write_text(head + "".join(pages[number] for number in sorted(pages)),
                    encoding="utf-8")
    return len(pages)
