"""Question-item generation engine (subject-specific algorithms).

Why a separate package: the pipeline in `content/tools/` turns PDFs into facts;
this package turns facts/templates into **assessment items**. It is deliberately
framework-free (no Django, no DB) so the same code can run:

* offline as a CLI (`content/tools/generate_items.py`) writing JSONL, and
* inside a Django management command / job that imports the JSONL or calls
  `runner.generate_items()` directly.

Layout
------
contracts  — `Item` and its validation (one place that defines "a question")
registry   — algorithm catalog: `@algorithm(...)` + `algorithms_for(subject)`
rng        — deterministic RNG from (subject, algorithm, params)
dedupe     — structural + textual duplicate rejection
runner     — generate -> validate -> dedupe -> write JSONL + report
subjects/  — one module per subject, each with its own algorithms

Rules (see content/RULES.md and docs of each algorithm):
* every item carries `evidence` {book, page, quote} — no evidence, no item;
* the correct answer is computed, never typed twice: the item builder returns the
  answer and the validator recomputes it independently;
* distractors are *plausible error patterns*, not random numbers;
* generation is deterministic: same seed + same parameters -> same items.
"""
from __future__ import annotations

from itemgen.contracts import Item, ItemError, validate_item
from itemgen.dedupe import DuplicateFilter
from itemgen.registry import Algorithm, algorithm, algorithms_for, all_algorithms, planned
from itemgen.rng import rng_for
from itemgen.runner import GenerationReport, generate_items, write_items

__all__ = [
    "Item", "ItemError", "validate_item", "DuplicateFilter",
    "Algorithm", "algorithm", "algorithms_for", "all_algorithms", "planned",
    "rng_for", "GenerationReport", "generate_items", "write_items",
]
