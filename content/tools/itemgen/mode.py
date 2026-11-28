"""Three content modes: minimal / medium / maximum.

The owner's rule: the same subject coverage is served at three depths, and the
total bank size differs by mode — 1 million (minimal), 2 million (medium),
3 million (maximum). Depth is expressed as **questions per topic** (and how many
variants of a topic test exist), so every mode keeps full curriculum coverage
instead of trading breadth for volume.

    minimal  1 000 000  -> base depth per topic
    medium   2 000 000  -> double depth
    maximum  3 000 000  -> triple depth
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

TARGETS = {"minimal": 1_000_000, "medium": 2_000_000, "maximum": 3_000_000}
MULTIPLIERS = {"minimal": 1, "medium": 2, "maximum": 3}
BASE_PER_TOPIC = 10
MIN_MODES = tuple(TARGETS)


@dataclass(frozen=True)
class ModePolicy:
    """Per-topic depth for one mode."""

    mode: str
    per_topic: int
    target_total: int

    @property
    def multiplier(self) -> int:
        return MULTIPLIERS[self.mode]

    def to_dict(self) -> dict:
        return {"mode": self.mode, "per_topic": self.per_topic,
                "multiplier": self.multiplier, "target_total": self.target_total}


def policy(mode: str, base_per_topic: int = BASE_PER_TOPIC) -> ModePolicy:
    if mode not in TARGETS:
        raise ValueError(f"{mode}: noma'lum rejim (minimal/medium/maximum)")
    return ModePolicy(mode=mode, per_topic=base_per_topic * MULTIPLIERS[mode],
                      target_total=TARGETS[mode])


def required_per_topic(topics_total: int, mode: str) -> int:
    """Depth needed so the whole topic universe reaches the mode's target."""
    if topics_total <= 0:
        return BASE_PER_TOPIC * MULTIPLIERS[mode]
    target = TARGETS[mode]
    return max(1, -(-target // topics_total))


def plan(topics_by_subject: dict[str, int], mode: str,
         base_per_topic: int | None = None) -> dict:
    """Quota table: how many items each subject needs at this mode.

    With `base_per_topic=None` the depth is derived from the target total
    (target / all topics), which is what the 1M/2M/3M ask actually means.
    """
    if base_per_topic is None:
        needed = required_per_topic(sum(topics_by_subject.values()), mode)
        base_per_topic = max(1, -(-needed // MULTIPLIERS[mode]))
    chosen = policy(mode, base_per_topic)
    subjects = {name: count for name, count in sorted(topics_by_subject.items()) if count > 0}
    topics = sum(subjects.values())
    rows = []
    produced = 0
    for name, count in subjects.items():
        need = count * chosen.per_topic
        produced += need
        rows.append({"subject": name, "topics": count, "per_topic": chosen.per_topic,
                     "needed": need})
    return {
        "mode": chosen.mode,
        "per_topic": chosen.per_topic,
        "multiplier": chosen.multiplier,
        "target_total": chosen.target_total,
        "topics": topics,
        "planned_total": produced,
        "gap_to_target": max(0, chosen.target_total - produced),
        "subjects": rows,
    }


def compare(topics_by_subject: dict[str, int], base_per_topic: int = BASE_PER_TOPIC) -> list[dict]:
    """The same coverage at all three modes (what differs, and only in depth)."""
    return [plan(topics_by_subject, mode, base_per_topic) for mode in MIN_MODES]


def covered_topics(items: Iterable[dict]) -> dict[str, int]:
    """Actual topic coverage of an item bank: subject -> distinct topics."""
    seen: dict[str, set[str]] = {}
    for item in items:
        topic = str(item.get("topic", "")).strip()
        if not topic:
            continue
        seen.setdefault(str(item.get("subject", "")), set()).add(topic)
    return {subject: len(topics) for subject, topics in sorted(seen.items())}


__all__ = ["BASE_PER_TOPIC", "MIN_MODES", "MULTIPLIERS", "ModePolicy", "TARGETS",
           "compare", "covered_topics", "plan", "policy"]
