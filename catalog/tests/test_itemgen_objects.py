"""Structured objects inside questions: H2O, quantities with units, equations, years.

The owner's point: chemistry was only an example — every subject needs the same
machine-readable layer so a bank can be filtered by *what the question is about*.
"""
from __future__ import annotations

import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[2]
for candidate in (BASE_DIR / "content" / "tools", BASE_DIR):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from application.assessment import question_filter as qf  # noqa: E402
from itemgen import objects  # noqa: E402


class FormulaTests(SimpleTestCase):
    def test_chemical_formulas_are_kept(self):
        text = "H2O va CaCO3, shuningdek H2SO4 va CO2 aralashmasi."

        self.assertEqual(["H2O", "CaCO3", "H2SO4", "CO2"], objects.formulas(text))

    def test_words_and_invalid_symbols_are_rejected(self):
        text = "Matematika, Biologiya, Kimyo va Informatika darslari (Ma2X, Xy2Z)."

        self.assertEqual([], objects.formulas(text))

    def test_two_element_formulas_without_digits_are_kept(self):
        self.assertEqual(["KCl", "NaCl"], objects.formulas("KCl va NaCl tuzlari suvda eriydi"))

    def test_single_symbol_is_not_a_formula(self):
        self.assertEqual([], objects.formulas("K va Na metallari, Cl gaz."))


class QuantityTests(SimpleTestCase):
    def test_number_with_unit_is_a_quantity(self):
        found = objects.quantities("Tezlik 14.4 m/s, massa 500 g, harorat 20 °C.")

        self.assertEqual(["14.4|m/s", "500|g", "20|°C"],
                         [entry["normalized"] for entry in found])

    def test_comma_decimal_is_normalised(self):
        found = objects.quantities("Hajm 2,5 l bo'ldi.")

        self.assertEqual("2.5 l", found[0]["value"])

    def test_bare_numbers_are_not_quantities(self):
        self.assertEqual([], objects.quantities("Savol raqami 12, javob 5."))


class YearAndEquationTests(SimpleTestCase):
    def test_years_need_the_word_yil(self):
        self.assertEqual([1961, 1991], objects.years("1961-yil va 1991 yil solishtiriladi."))
        self.assertEqual([], objects.years("Masofa 1991 metrga teng."))

    def test_equations_come_from_tags(self):
        tags = ("eq=5*(x-1)+4=3*x", "fx=s/t", "vals=s=360,t=25",
                "legs=8,15", "mean=4,6,8")

        self.assertEqual(["5*(x-1)+4=3*x", "s/t", "s=360,t=25", "8,15", "4,6,8"],
                         objects.equations(tags))


class ExtractAndFilterTests(SimpleTestCase):
    def _item(self, question, tags=(), subject="kimyo", grade=9):
        payload = {"subject": subject, "grade": grade, "question": question,
                   "explanation": "Izoh: qoida qo'llanadi.", "tags": list(tags),
                   "options": ["1", "2", "3", "4"], "answer_index": 0,
                   "algorithm": "kimyo-01", "topic": "eritma",
                   "evidence": {"book": "7-sinf_Kimyo", "page": 71,
                                "quote": "Mol va molyar massa orasidagi bog'lanish."}}
        payload["objects"] = objects.extract(payload)
        return payload

    def test_extract_orders_objects_by_type(self):
        found = objects.extract({"question": "H2O massasi 18 g, 1961-yil ma'lumoti.",
                                 "explanation": "", "tags": ["eq=a+b=c"]})

        self.assertEqual(["formula", "quantity", "equation", "year"],
                         [entry["type"] for entry in found])

    def test_filter_selects_by_object_and_type(self):
        water = self._item("H2O massasi 18 g bo'lsa, molyar massasi qancha?")
        oxygen = self._item("O2 hajmi 5 l bo'lsa, moli qancha?")

        self.assertEqual([water], qf.QuestionFilter(objects=("h2o",)).apply([water, oxygen]))
        self.assertEqual(1, len(qf.QuestionFilter(object_types=("quantity",)).apply([water])))
        self.assertEqual([], qf.QuestionFilter(objects=("co2",)).apply([water, oxygen]))

    def test_summary_counts_types(self):
        self.assertEqual({"formula": 1, "quantity": 1},
                         objects.summary([self._item("H2O massasi 18 g bo'lsa?")]))
