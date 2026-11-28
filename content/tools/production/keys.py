"""Stable identity for one item — byte-identical to the app-side importer key.

`application/assessment/item_import.py` computes `Question.item_key` the same way;
`catalog/tests/test_production.py` asserts both functions agree, so a question that
is released here is deduplicated by the database import as well.
"""
from __future__ import annotations

import hashlib
import unicodedata
from typing import Any


def normalize_text(text: str) -> str:
    folded = unicodedata.normalize("NFKC", str(text)).casefold()
    return " ".join(folded.split())


def item_key(item: dict[str, Any]) -> str:
    options = "|".join(normalize_text(option) for option in item.get("options") or [])
    payload = "|".join((
        normalize_text(item.get("subject", "")),
        str(item.get("algorithm", "")),
        normalize_text(item.get("question", "")),
        options,
        str(item.get("answer_index", "")),
    ))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


__all__ = ["item_key", "normalize_text"]
