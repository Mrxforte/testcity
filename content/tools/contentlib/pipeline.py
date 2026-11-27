"""Ordered pipeline steps shared by the sync tools.

Two kinds of step, both with the same `run(subjects, options) -> (failures, seconds)`
contract, so `run_steps` does not care which it got:

    SubjectStep("graph", "bilim grafi", graph_one)     # once per subject
    BatchStep("profiles", "profillar", sync_profiles)  # once for all subjects

Adding a stage means appending an object to a list — no call site changes (OCP) —
and a stage can be replaced in a test by any object with the same `run` contract
(LSP). Steps never raise for an expected failure: they return failure labels.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

# (subject code, options) -> failure labels (empty = OK)
SubjectHandler = Callable[[str, dict], list[str]]
# (subject codes, options) -> failure labels (empty = OK)
BatchHandler = Callable[[Sequence[str], dict], list[str]]


@dataclass(frozen=True)
class SubjectStep:
    """Work that runs once per subject (facts, graphs, structures)."""

    name: str
    label: str
    handler: SubjectHandler

    def run(self, subjects: Sequence[str], options: dict) -> tuple[list[str], int]:
        started = time.time()
        failures: list[str] = []
        for subject in subjects:
            failures.extend(self.handler(subject, options) or [])
        return failures, int(time.time() - started)


@dataclass(frozen=True)
class BatchStep:
    """Work that runs once for the whole subject list (profiles, READMEs, validation)."""

    name: str
    label: str
    handler: BatchHandler

    def run(self, subjects: Sequence[str], options: dict) -> tuple[list[str], int]:
        started = time.time()
        failures = list(self.handler(subjects, options) or [])
        return failures, int(time.time() - started)


@dataclass
class Report:
    """What happened, in a shape a caller (or a test) can assert on."""

    failures: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


def run_steps(steps: Iterable, subjects: Sequence[str], options: dict | None = None,
              reporter=print) -> Report:
    """Run every step in order and collect failures; a step never aborts the run."""
    steps = list(steps)
    options = options or {}
    report = Report()
    for index, step in enumerate(steps, start=1):
        failures, elapsed = step.run(subjects, options)
        state = "OK  " if not failures else "XATO"
        line = f"{index}/{len(steps)} {step.label:26s} {state} {elapsed:3d}s"
        report.lines.append(line)
        reporter(line)
        for failure in failures:
            reporter(f"  XATO {failure}")
        report.failures.extend(failures)
    return report
