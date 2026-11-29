"""Geometry and technical drawing model tests (no fabricated textbook quote)."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest import TestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen.contracts import Evidence, ItemError, validate_item
from itemgen.geometry_reasoning import (
    Rectangle, Prism, rectangle_item, prism_item, geometry_matching_item,
    verify_geometry_item,
)


class GeometryReasoningTests(TestCase):
    evidence = Evidence(
        book="5-sinf-matematika-1-qism", page=12,
        quote="To'g'ri to'rtburchak va geometrik shakllarning o'lchamlari.",
    )

    def test_rectangle_four_modes(self):
        for name in ("RECTANGLE_AREA", "RECTANGLE_PERIMETER",
                     "RECTANGLE_MISSING_SIDE", "RECTANGLE_COMPARISON"):
            item = rectangle_item(
                name, Rectangle(8, 6), subject="matematika",
                evidence=self.evidence, topic="To'g'ri to'rtburchak", grade=5,
            )
            validate_item(item, recompute=verify_geometry_item)
            self.assertEqual(4, len(set(item.options)))

    def test_prism_numeric_and_projection_modes(self):
        for name in (
            "PRISM_VOLUME", "PRISM_SURFACE_AREA", "PRISM_MISSING_HEIGHT",
            "ORTHOGRAPHIC_FRONT", "ORTHOGRAPHIC_TOP",
            "ORTHOGRAPHIC_SIDE", "PRISM_PROJECTION_REASONING",
        ):
            item = prism_item(
                name, Prism(4, 5, 7), subject="chizmachilik",
                evidence=self.evidence, topic="Proyeksiyalar", grade=7,
            )
            validate_item(item, recompute=verify_geometry_item)

    def test_true_four_pair_geometry_matching(self):
        item = geometry_matching_item(
            subject="chizmachilik", evidence=self.evidence,
            topic="Proyeksiyalar", grade=7, seed=9,
        )
        validate_item(item, recompute=verify_geometry_item)
        self.assertEqual(4, len(set(item.options)))
        self.assertEqual(4, len(item.options[item.answer_index].split(",")))

    def test_no_wrong_source_or_history(self):
        with self.assertRaises(ValueError):
            prism_item(
                "PRISM_VOLUME", Prism(4, 5, 7),
                subject="tarix", evidence=self.evidence,
                topic="Proyeksiyalar", grade=7,
            )

    def test_source_is_required(self):
        with self.assertRaises(ItemError):
            rectangle_item(
                "RECTANGLE_AREA", Rectangle(8, 6),
                subject="matematika",
                evidence=Evidence(book="", page=0, quote=""),
                topic="Yuzlar", grade=5,
            )

    def test_corrupted_answer_fails_independent_recompute(self):
        from dataclasses import replace
        item = rectangle_item(
            "RECTANGLE_AREA", Rectangle(8, 6), subject="matematika",
            evidence=self.evidence, topic="Yuzlar", grade=5,
        )
        wrong = next(i for i in range(4) if i != item.answer_index)
        with self.assertRaises(ItemError):
            validate_item(replace(item, answer_index=wrong),
                          recompute=verify_geometry_item)
