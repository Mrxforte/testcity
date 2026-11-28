"""Generate -> validate -> dedupe -> write.

`generate_items()` is the whole engine in one function: it walks the subject's
algorithms, sweeps their parameter grids, validates every item twice (contract +
independent recompute), drops duplicates and returns the survivors plus a report.

`write_items()` writes JSONL (one item per line) and a small sample file; the
report is what the batch job and the coverage dashboards read.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from itemgen.budget import GradeBudget, per_grade
from itemgen.contracts import Item, ItemError, validate_item
from itemgen import objects as object_index
from itemgen.dedupe import DuplicateFilter
from itemgen.registry import Algorithm, algorithms_for, load_subject, planned_for
from itemgen.rng import rng_for, seed_label


@dataclass
class GenerationReport:
    subject: str
    algorithms: int
    requested_per_algorithm: int
    produced: int = 0
    rejected_contract: int = 0
    rejected_duplicate: int = 0
    per_algorithm: dict[str, int] = field(default_factory=dict)
    per_grade: dict[int, int] = field(default_factory=dict)
    budget: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    planned: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "algorithms_implemented": self.algorithms,
            "algorithms_planned": self.planned,
            "requested_per_algorithm": self.requested_per_algorithm,
            "produced": self.produced,
            "rejected_contract": self.rejected_contract,
            "rejected_duplicate": self.rejected_duplicate,
            "per_algorithm": dict(sorted(self.per_algorithm.items())),
            "per_grade": dict(sorted(self.per_grade.items())),
            "grade_budget": dict(self.budget),
            "errors": self.errors[:50],
        }


def _sweep(algorithm: Algorithm, per_algorithm: int, seed: str):
    """Yield parameter dicts for one algorithm (grid first, then jittered repeats)."""
    grid = algorithm.params()
    produced = 0
    for params in grid:
        if produced >= per_algorithm:
            return
        yield params
        produced += 1
    attempt = 0
    while produced < per_algorithm and attempt < per_algorithm * 5:
        base = dict(grid[attempt % len(grid)]) if grid else {}
        base["_rng_salt"] = attempt
        yield base
        produced += 1
        attempt += 1


def generate_items(subject: str, per_algorithm: int = 50, seed: str = "testcity",
                   existing: DuplicateFilter | None = None,
                   budget: GradeBudget | None = None) -> tuple[list[Item], GenerationReport]:
    load_subject(subject)
    algorithms = algorithms_for(subject)
    report = GenerationReport(subject=subject, algorithms=len(algorithms),
                              requested_per_algorithm=per_algorithm,
                              planned=planned_for(subject))
    if not algorithms:
        report.errors.append(f"{subject}: algoritm ro'yxatdan o'tmagan")
        return [], report
    duplicates = existing or DuplicateFilter()
    items: list[Item] = []
    for algorithm in algorithms:
        kept = 0
        for params in _sweep(algorithm, per_algorithm, seed):
            rng = rng_for(seed, subject, algorithm.code, params.get("_rng_salt", ""), params)
            try:
                item = algorithm.builder(rng, **{k: v for k, v in params.items()
                                                 if not k.startswith("_")})
            except ItemError as exc:
                report.rejected_contract += 1
                report.errors.append(str(exc))
                continue
            prepare = getattr(item, "to_dict", None)
            if prepare is None:  # builder returned something unusable
                report.rejected_contract += 1
                report.errors.append(f"{algorithm.code}: builder Item qaytarmadi")
                continue
            try:
                validate_item(item, recompute=algorithm.validator)
            except ItemError as exc:
                report.rejected_contract += 1
                report.errors.append(str(exc))
                continue
            if not duplicates.add(item):
                report.rejected_duplicate += 1
                continue
            items.append(item)
            kept += 1
            report.produced += 1
        report.per_algorithm[algorithm.code] = kept
    if budget is not None:
        items = budget.apply(items)
        report.budget = budget.to_dict()
    report.per_grade = per_grade(items)
    return items, report


def write_items(items: list[Item], report: GenerationReport, out_dir: Path,
                sample_per_algorithm: int = 3, resume: bool = False) -> dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    items_path = out_dir / "items.jsonl"
    payloads = []
    for item in items:
        payload = item.to_dict()
        payload["objects"] = object_index.extract(payload)
        payloads.append(payload)
    with items_path.open("a" if resume else "w", encoding="utf-8") as handle:
        for payload in payloads:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
    sample: dict[str, int] = {}
    sample_path = out_dir / "items.sample.jsonl"
    with sample_path.open("a" if resume else "w", encoding="utf-8") as handle:
        for payload in payloads:
            seen = sample.get(payload["algorithm"], 0)
            if seen >= sample_per_algorithm:
                continue
            sample[payload["algorithm"]] = seen + 1
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return {"items": items_path, "report": report_path, "sample": sample_path}
