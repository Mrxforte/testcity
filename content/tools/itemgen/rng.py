"""Deterministic randomness: same inputs -> same items (U5)."""
from __future__ import annotations

import hashlib
import random


def rng_for(*parts: object) -> random.Random:
    """A `random.Random` seeded by the given parts (stable across processes)."""
    material = "|".join(str(part) for part in parts)
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def seed_label(*parts: object) -> str:
    material = "|".join(str(part) for part in parts)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
