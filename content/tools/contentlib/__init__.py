"""Shared building blocks for the content pipeline tools.

The tools in `content/tools/` are small CLI adapters; everything reusable lives
here so a change has exactly one home (SRP) and a new tool does not copy-paste
path/json/page handling (DRY).

Modules
-------
paths    — where the repo is and how to walk subjects/books/sources
jsonio   — read/write JSON and JSONL deterministically
pages    — `<<<PAGE n>>>` text format: parse, count, dedupe
loader   — import a sibling tool module by name (spec-based, no package needed)
pipeline — run ordered steps over a subject list and collect failures

Rules of the house:
* functions take explicit paths (no hidden globals) so they are testable with
  a temporary directory;
* nothing here prints or exits — the CLI layer does that;
* no module imports a *tool* (only the other way round), so the dependency
  direction stays `tool -> contentlib`.
"""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(TOOLS_DIR) not in sys.path:  # let `import contentlib` work from any tool
    sys.path.insert(0, str(TOOLS_DIR))

from . import jsonio, loader, pages, paths, pipeline  # noqa: E402

__all__ = ["jsonio", "loader", "pages", "paths", "pipeline", "TOOLS_DIR"]
