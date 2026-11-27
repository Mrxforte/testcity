"""Mathematics, primary school (grades 1-4): four arithmetic families.

Grades 1-4 carry a deliberately light workload (10 items per grade per subject —
see `itemgen/budget.py`), so this module only adds the four basic operations. Their
books are segmented into page bands, so the evidence comes from a real sentence of
the matching grade's book (`allow_fallback=True`) instead of a topic title match.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "matematika"
PRIMARY = (1, 2, 3, 4)

SMALL = (1, 2, 3, 4, 5, 6, 7, 8, 9)
TENS = (10, 12, 15, 18, 20, 24, 25, 30, 36, 40, 45, 50)

FAMILIES = (
    FormulaFamily(
        code="matematika-21", title="Qo'shish (boshlang'ich sinf)", topic="qo'shish",
        formula="a+b", answer_label="yig'indi", answer_unit="",
        question="{a} va {b} sonlarining yig'indisi qancha?",
        symbols=(SymbolSpec("a", "birinchi qo'shiluvchi", "", TENS, factors=(1, 1, 2)),
                 SymbolSpec("b", "ikkinchi qo'shiluvchi", "", SMALL)),
        grade=1, grades=(1, 2), competence="arifmetika.qoshish",
        wrong=("a-b", "a*b"),
        phrasings=("{a} ga {b} ni qo'shing.", "{a} + {b} ni hisoblang."),
        keywords=("qo'shish", "sonlar"),
    ),
    FormulaFamily(
        code="matematika-22", title="Ayirish (boshlang'ich sinf)", topic="ayirish",
        formula="a-b", answer_label="ayirma", answer_unit="",
        question="{a} dan {b} ni ayirsak qancha qoladi?",
        symbols=(SymbolSpec("a", "kamayuvchi", "", TENS, factors=(1, 1, 2)),
                 SymbolSpec("b", "ayiriluvchi", "", SMALL)),
        grade=1, grades=(1, 2), competence="arifmetika.ayirish",
        wrong=("a+b", "b-a"),
        phrasings=("{a} - {b} ni hisoblang.", "{a} sonidan {b} ni olib tashlang."),
        keywords=("ayirish", "sonlar"),
    ),
    FormulaFamily(
        code="matematika-23", title="Ko'paytirish (boshlang'ich sinf)", topic="ko'paytirish",
        formula="a*b", answer_label="ko'paytma", answer_unit="",
        question="{a} va {b} sonlarining ko'paytmasi qancha?",
        symbols=(SymbolSpec("a", "birinchi ko'paytuvchi", "", SMALL),
                 SymbolSpec("b", "ikkinchi ko'paytuvchi", "", SMALL)),
        grade=2, grades=(2, 3, 4), competence="arifmetika.kopaytirish",
        wrong=("a+b", "a*b+a"),
        phrasings=("{a} ni {b} ga ko'paytiring.", "{a} · {b} ni hisoblang."),
        keywords=("ko'paytirish",),
    ),
    FormulaFamily(
        code="matematika-24", title="Sodda matnli masala (boshlang'ich sinf)", topic="masala",
        formula="a*(b-c)", answer_label="olmalar soni", answer_unit="ta",
        question="Har bir qutida {a} ta olma bor. {b} ta qutidan {c} tasi sotildi. Qolgan qutilarda nechta olma bor?",
        symbols=(SymbolSpec("a", "bir qutidagi olma", "ta", SMALL),
                 SymbolSpec("b", "qutilar soni", "ta", (3, 4, 5, 6, 7, 8, 9)),
                 SymbolSpec("c", "sotilgan qutilar", "ta", (1, 2, 3, 4))),
        grade=3, grades=(3, 4), competence="masala.sodda",
        wrong=("a*b", "a*(b+c)", "a*b-c"),
        phrasings=("Har qutida {a} olma bor, jami {b} quti. {c} quti sotildi — qancha olma qoldi?",),
        keywords=("masala",),
    ),
)

register_families(SUBJECT, FAMILIES)
