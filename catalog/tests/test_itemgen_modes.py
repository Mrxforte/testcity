"""Content modes: 1M (minimal), 2M (medium), 3M (maximum) — same coverage, deeper."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import mode  # noqa: E402


class ModeTargetTests(SimpleTestCase):
    def test_targets_and_multipliers_are_the_owner_rule(self):
        self.assertEqual({"minimal": 1_000_000, "medium": 2_000_000, "maximum": 3_000_000},
                         mode.TARGETS)
        self.assertEqual({"minimal": 1, "medium": 2, "maximum": 3}, mode.MULTIPLIERS)

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            mode.policy("ultra")


class ModePlanTests(SimpleTestCase):
    def test_depth_is_derived_from_the_topic_universe(self):
        topics = {"matematika": 451, "fizika": 350}  # 801 topics
        minimal = mode.plan(topics, "minimal")
        maximum = mode.plan(topics, "maximum")

        self.assertGreaterEqual(minimal["planned_total"], 1_000_000)
        self.assertGreaterEqual(maximum["planned_total"], 3_000_000)
        self.assertAlmostEqual(maximum["per_topic"], minimal["per_topic"] * 3, delta=3)

    def test_every_mode_covers_every_subject(self):
        topics = {"matematika": 451, "fizika": 350, "astronomiya": 22}

        for entry in mode.compare(topics):
            self.assertEqual(3, len(entry["subjects"]))
            self.assertEqual(sum(row["needed"] for row in entry["subjects"]),
                             entry["planned_total"])

    def test_explicit_depth_overrides_the_derivation(self):
        planned = mode.plan({"matematika": 100}, "medium", base_per_topic=5)

        self.assertEqual(10, planned["per_topic"])
        self.assertEqual(1000, planned["planned_total"])
        self.assertGreater(planned["gap_to_target"], 0)

    def test_empty_topic_universe_does_not_crash(self):
        planned = mode.plan({}, "maximal" if False else "maximum")

        self.assertEqual(0, planned["planned_total"])
        self.assertGreater(planned["gap_to_target"], 0)

    def test_covered_topics_counts_real_bank_coverage(self):
        items = [{"subject": "matematika", "topic": "kasrlar"},
                 {"subject": "matematika", "topic": "kasrlar"},
                 {"subject": "matematika", "topic": "tenglama"},
                 {"subject": "fizika", "topic": ""}]

        self.assertEqual({"matematika": 2}, mode.covered_topics(items))
