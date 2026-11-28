"""Editorial approval — a separate, explicit act from mechanical verification.

`verify.py` only proves that an item is internally correct. Whether an item belongs
in the bank is an editorial decision, so it is recorded in its own file with an
approver name and a timestamp. Nothing in this package writes that file on its own:
`approve` is a deliberate command, and `run-all` stops rather than approving.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .state import batch_dir, now
from .storage import read_json, write_json_atomic


def approvals_path(batch) -> Path:
    return batch_dir(batch) / "approvals.json"


@dataclass
class Approval:
    approver: str = ""
    approved_at: str = ""
    notes: str = ""
    keys: set[str] = field(default_factory=set)

    @property
    def count(self) -> int:
        return len(self.keys)

    def to_dict(self) -> dict:
        return {"approver": self.approver, "approved_at": self.approved_at,
                "notes": self.notes, "approved": sorted(self.keys)}


def load_approvals(batch) -> Approval:
    payload = read_json(approvals_path(batch), {}) or {}
    keys = payload.get("approved") or []
    return Approval(approver=str(payload.get("approver") or ""),
                    approved_at=str(payload.get("approved_at") or ""),
                    notes=str(payload.get("notes") or ""),
                    keys={str(key) for key in keys if str(key).strip()})


def save_approvals(batch, approval: Approval, *, approver: str, notes: str = "") -> Path:
    merged = load_approvals(batch)
    merged.keys |= approval.keys
    merged.approver = approver or merged.approver
    merged.notes = notes or merged.notes
    merged.approved_at = now()
    return write_json_atomic(approvals_path(batch), merged.to_dict())


def add_keys(batch, keys: Iterable[str], approver: str, notes: str = "") -> Approval:
    """Record an editorial approval and return the merged approval."""
    incoming = Approval(keys={str(key) for key in keys if str(key).strip()})
    save_approvals(batch, incoming, approver=approver, notes=notes)
    return load_approvals(batch)


__all__ = ["Approval", "add_keys", "approvals_path", "load_approvals", "save_approvals"]
