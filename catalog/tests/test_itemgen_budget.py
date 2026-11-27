"""Grade workload budget: grades 1-4 stay light, grades 5-11 take the volume."""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

TOOLS = Path(__file__).resolve().parents[2] / "content" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from itemgen import contracts, registry  # noqa: E402
from itemgen.budget import DEFAULT_LOW_CAP, GradeBudget, per_grade  # noqa: E402


def item(grade: int, index: int = 0):
    return contracts.Item(
        subject="matematika", algorithm="matematika-21", grade=grade,
        question=f"{index} + {grade} ni hisoblang.", options=("1", "2", "3", "4"),
        answer_index=0, explanation="Yig'indi hisoblanadi.",
        evidence=contracts.Evidence(book="1-sinf-matematika", page=5,
                                    quote="Sonlarni qo'shishni o'rganamiz."),
    )


class GradeBudgetTests(SimpleTestCase):
    def test_low_grades_are_capped_and_upper_grades_pass_through(self):
        items = [item(1, i) for i in range(25)] + [item(5, i) for i in range(40)]
        budget = GradeBudget(low_cap=10)

        kept = budget.apply(items)

        self.assertEqual(10, sum(1 for entry in kept if entry.grade == 1))
        self.assertEqual(40, sum(1 for entry in kept if entry.grade == 5))
        self.assertEqual({1: 15}, budget.dropped)

    def test_cap_applies_per_grade_not_across_low_grades(self):
        items = [item(grade, i) for grade in (1, 2, 3, 4) for i in range(12)]

        kept = GradeBudget(low_cap=3).apply(items)

        self.assertEqual({1: 3, 2: 3, 3: 3, 4: 3}, per_grade(kept))

    def test_disabled_budget_keeps_everything(self):
        items = [item(1, i) for i in range(50)]

        kept = GradeBudget(low_cap=10, enabled=False).apply(items)

        self.assertEqual(50, len(kept))

    def test_default_cap_is_ten(self):
        self.assertEqual(10, DEFAULT_LOW_CAP)

    def test_report_payload_describes_the_policy(self):
        budget = GradeBudget(low_cap=10)
        budget.apply([item(2, i) for i in range(14)])

        payload = budget.to_dict()

        self.assertEqual([1, 2, 3, 4], payload["low_grades"])
        self.assertEqual({2: 4}, payload["dropped"])


class PrimarySchoolTests(SimpleTestCase):
    def test_primary_algorithms_emit_grades_one_to_four(self):
        registry.load_subject("matematika")
        primary = [entry for entry in registry.algorithms_for("matematika")
                   if int(entry.code.split("-")[1]) >= 21]

        self.assertEqual(4, len(primary))
        from itemgen import rng as item_rng

        grades = {entry.builder(item_rng.rng_for("p", "matematika", entry.code, "", {})).grade
                  for entry in primary}
        self.assertTrue(grades <= {1, 2, 3, 4}, grades)
        self.assertTrue(grades, "kamida bitta boshlang'ich sinf savoli kerak")
