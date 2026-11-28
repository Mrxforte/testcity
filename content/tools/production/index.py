"""Cross-batch duplicate prevention: one append-only index of released item keys."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from . import state as state_module


class KeyIndex:
    """Set of every `item_key` already produced by any batch."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else state_module.KEY_INDEX
        self._keys: set[str] = set()
        if self.path.exists():
            with self.path.open(encoding="utf-8") as handle:
                self._keys = {line.strip() for line in handle if line.strip()}

    def __len__(self) -> int:
        return len(self._keys)

    def __contains__(self, key: str) -> bool:
        return key in self._keys

    def add_many(self, keys: Iterable[str]) -> int:
        """Append new keys durably; returns how many were actually new."""
        fresh = [key for key in keys if key and key not in self._keys]
        if not fresh:
            return 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            for key in fresh:
                handle.write(key + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        self._keys.update(fresh)
        return len(fresh)


__all__ = ["KeyIndex"]
