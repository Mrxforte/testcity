"""Grade workload budget: primary school gets a light load, upper school takes the rest.

The owner's rule: grades 1-4 must stay very light (10 items per grade per subject),
grades 5-11 absorb the remaining volume. `GradeBudget.apply()` enforces that on an
already validated, deduplicated item list, so the generator can run wide and the
budget cuts last.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LOW_GRADES = (1, 2, 3, 4)
UPPER_GRADES = (5, 6, 7, 8, 9, 10, 11)
DEFAULT_LOW_CAP = 10


@dataclass
class GradeBudget:
    """Per-subject workload policy."""

    low_grades: tuple[int, ...] = LOW_GRADES
    low_cap: int = DEFAULT_LOW_CAP
    enabled: bool = True
    dropped: dict[int, int] = field(default_factory=dict)

    def allows(self, grade: int, kept: dict[int, int]) -> bool:
        if not self.enabled or grade not in self.low_grades:
            return True
        return kept.get(grade, 0) < self.low_cap

    def apply(self, items: list) -> list:
        """Keep at most `low_cap` items per low grade; upper grades pass through."""
        if not self.enabled:
            return list(items)
        kept: dict[int, int] = {}
        result = []
        for item in items:
            if self.allows(item.grade, kept):
                kept[item.grade] = kept.get(item.grade, 0) + 1
                result.append(item)
            else:
                self.dropped[item.grade] = self.dropped.get(item.grade, 0) + 1
        return result

    def to_dict(self) -> dict:
        return {
            "low_grades": list(self.low_grades),
            "low_cap": self.low_cap,
            "enabled": self.enabled,
            "dropped": dict(sorted(self.dropped.items())),
        }


def per_grade(items: list) -> dict[int, int]:
    counts: dict[int, int] = {}
    for item in items:
        counts[item.grade] = counts.get(item.grade, 0) + 1
    return dict(sorted(counts.items()))


__all__ = ["DEFAULT_LOW_CAP", "GradeBudget", "LOW_GRADES", "UPPER_GRADES", "per_grade"]
