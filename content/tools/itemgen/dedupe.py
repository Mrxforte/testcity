"""Duplicate rejection: textual and structural.

The audit found 16% duplicate seeds in the old pipeline (biologiya 64.8%), because
the same graph entity produced the same phrasing again and again. Two keys here:

* `text_key` — normalised question text (catches re-shuffled copies);
* `struct_key` — subject + algorithm + answer + first numbers (catches "same
  problem, different gap", e.g. `3x+5=11` vs `3x+7=13` is *not* a duplicate,
  but `3x+5=11` twice is).

A filter can be seeded from an existing JSONL so a resumed run does not re-emit
what was already produced.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from itemgen.contracts import Item

NUMBERS = re.compile(r"-?\d+(?:[.,]\d+)?")


def normalize(text: str) -> str:
    text = text.lower().replace("\u2018", "'").replace("\u2019", "'")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s'.,:+\-*/=<>()]", "", text)
    return text.strip(" .")


# `1) ...` / `A) ...` are layout markers, not problem data: without removing them
# every matching item shares the numbers 1..4 and collapses into one bucket.
LIST_MARKER = re.compile(r"(?m)^\s*(?:\d{1,2}|[A-D])\)\s*")


def text_key(item: Item) -> str:
    return normalize(item.question)


def struct_key(item: Item) -> str:
    textual = normalize(item.question)
    numbers = NUMBERS.findall(normalize(LIST_MARKER.sub("", item.question)))
    head = numbers[:4]
    if not head:
        # An item without numbers (matching, cloze, attribution) has no numeric
        # shape: "same answer" alone would collapse every distinct matching set
        # that happens to share a permutation into one bucket. The text is the shape.
        return f"text:{textual}"
    return f"{item.subject}|{item.algorithm}|{item.answer}|{'/'.join(head)}"


class DuplicateFilter:
    def __init__(self) -> None:
        self._text: set[str] = set()
        self._struct: set[str] = set()
        self.rejected = 0

    def __len__(self) -> int:
        return len(self._text)

    def add(self, item: Item) -> bool:
        """Return True when the item is new, False when it repeats something."""
        textual = text_key(item)
        structural = struct_key(item)
        if textual in self._text or structural in self._struct:
            self.rejected += 1
            return False
        self._text.add(textual)
        self._struct.add(structural)
        return True

    def load_jsonl(self, path: Path) -> int:
        path = Path(path)
        if not path.exists():
            return 0
        loaded = 0
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                textual = normalize(str(row.get("question", "")))
                numbers = NUMBERS.findall(
                    normalize(LIST_MARKER.sub("", str(row.get("question", "")))))
                structural = (
                    f"{row.get('subject')}|{row.get('algorithm')}|{row.get('answer')}|"
                    f"{'/'.join(numbers[:4])}" if numbers else f"text:{textual}"
                )
                if textual:
                    self._text.add(textual)
                    self._struct.add(structural)
                    loaded += 1
        return loaded
