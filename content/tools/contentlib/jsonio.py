"""Deterministic JSON / JSONL helpers.

Reads never raise: a missing or broken file returns the caller's default, which is
what every pipeline stage wants (a half-written artifact must not crash a batch).
Writes are atomic-ish (`write_text` once) and always end with a newline.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Iterator


def load_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, TypeError):
        return default


def write_json(path: Path, payload, indent: int = 1) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=indent) + "\n",
                    encoding="utf-8")


def read_jsonl(path: Path) -> Iterator[dict]:
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                yield row


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            written += 1
    return written


def count_jsonl(path: Path) -> int:
    return sum(1 for _ in read_jsonl(path))
