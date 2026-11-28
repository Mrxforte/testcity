"""Automated, resumable production of the TestCity question bank.

One command surface for the whole 30 x 100 000 pipeline:

    python -m content.tools.production status
    python -m content.tools.production run --batch 1
    python -m content.tools.production resume
    python -m content.tools.production audit
    python -m content.tools.production run-all
    python -m content.tools.production approve --batch 1 --file approvals.json --approver "name"

Design rules (enforced by code, not convention):

* **Execution unit** = one `(subject, algorithm)` slice of `--unit-size` items. A unit
  is written atomically and the checkpoint is replaced atomically after it, so an
  interruption never leaves a half-unit behind.
* **Four honest counters**: `candidate` (generated), `verified` (independently
  re-solved by the verifier), `approved` (editorially approved via an explicit
  approval file), `released` (packed into an immutable `.jsonl.xz` shard).
  Only `released` counts toward the 3 000 000 goal.
* **No auto-approval.** Mechanical verification is never treated as editorial
  approval; `run-all` stops with `BLOCKED_AWAITING_APPROVAL` rather than promoting
  its own output.
* **Never overwrite a shard.** A shard is written once under a unique name and its
  sha256 goes into the batch manifest; an existing shard is an error.
* **Coverage gap = stop, don't invent.** If an algorithm cannot yield enough
  verified items from its real textbook evidence, it is marked exhausted and the
  gap is reported.

`content/batches/PRODUCTION_STATE.json` is the continuity file every new session
reads first.
"""
from __future__ import annotations

import sys
from pathlib import Path

# `content/tools` is the import root for the item-generation packages (itemgen,
# contentlib); this package itself is imported as `content.tools.production`.
_TOOLS = Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

VERSION = "1.0.0"

__all__ = ["VERSION"]
