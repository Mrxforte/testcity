"""Grade 5 mathematics: curriculum-pinned families for the topics the bank missed.

The 24 existing `matematika-*` algorithms are algebra and geometry for grades 7-11;
the 5th-grade books were only used as *evidence* for those problems. These six
families are the other way round: each one is welded to one real topic of a
5th-grade textbook (`TopicPin`), and asks that topic in 2-3 directions.

Covered topics (both parts of the 2024 5th-grade book):

    25  Harakatga doir masalalar                    s = v*t   (forward, v, t)
    26  To'g'ri to'rtburchakning yuzi                S = a*b   (forward, side)
    27  Yuz o'lchov birliklari                        m2 -> dm2, ga, ar
    28  To'g'ri burchakli parallelepiped va kub hajmi V = a*b*c (forward, edge, cube)
    29  O'nli kasrlarni qo'shish va ayirish           tenths, add/subtract
    30  Ko'pburchak perimetri                        P = 2(a+b) (forward, side)

Direction codes (`NUMBER`, `GEOMETRY`, `PRACTICE`) are the ones the matematika
profile already declares, so every item lands on an existing curriculum direction.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.curriculum import (  # noqa: E402
    Case, CurriculumFamily, Symbol, TopicPin, register_families,
)

SUBJECT = "matematika"

BOOK_1 = "5-sinf-matematika-1-qism"
BOOK_2 = "5-sinf-matematika-2-qism"

FAMILIES = (
    CurriculumFamily(
        code="matematika-25",
        title="Harakatga doir masala",
        pin=TopicPin(book=BOOK_1, title_re=r"^Harakatga doir masalalar$", grade=5,
                     directions=("PRACTICE",),
                     keywords=("tezlik", "masofa", "vaqt")),
        symbols=(
            Symbol("v", "tezlik", "km/soat", (30, 40, 45, 50, 60, 70, 75, 80, 90, 100, 110),
                   factors=(1, 1)),
            Symbol("t", "vaqt", "soat", (2, 3, 4, 5, 6, 8, 9, 10, 12), factors=(1, 1)),
            Symbol("s", "masofa", "km", ()),
            Symbol("d", "masofa", "km", ()),
        ),
        cases=(
            Case(code="masofa",
                 marker="bosib o'tadi",
                 target="s", formula="v*t", inputs=("v", "t"),
                 question="{v} tezlik bilan {t} yurgan avtomobil qancha masofa bosib o'tadi?",
                 label="masofa", unit="km",
                 # (1) answered with the time, (2) with the speed, (3) added instead of multiplied
                 wrong=("t", "v", "v+t")),
            Case(code="tezlik",
                 marker="tezligini toping",
                 target="v", formula="d/t", inputs=("d", "t"),
                 question="{d} masofani {t} ichida bosib o'tgan avtomobilning tezligini toping.",
                 label="tezlik", unit="km/soat",
                 # (1) answered with the distance, (2) with the time, (3) subtracted, (4) multiplied
                 wrong=("d", "t", "d-t", "d*t"),
                 derived=(("d", "v*t"),)),
            Case(code="vaqt",
                 marker="qancha vaqt kerak",
                 target="t", formula="s/v", inputs=("s", "v"),
                 question="{s} masofani {v} tezlik bilan bosib o'tish uchun qancha vaqt kerak?",
                 label="vaqt", unit="soat",
                 # (1) answered with the distance, (2) with the speed, (3) multiplied
                 wrong=("s", "v", "s*v"),
                 derived=(("s", "v*t"),)),
        ),
        difficulty="medium",
        competence="matematika.harakat",
    ),
    CurriculumFamily(
        code="matematika-26",
        title="To'g'ri to'rtburchakning yuzi",
        pin=TopicPin(book=BOOK_1, title_re=r"^To'g'ri to'rtburchakning yuzi$", grade=5,
                     directions=("GEOMETRY",),
                     keywords=("to\u2018g\u2018ri to\u2018rtburchak yuzini", "yuzi", "tomoni")),
        symbols=(
            Symbol("a", "bo'yi", "sm", (6, 7, 8, 9, 10, 11, 12, 15, 18, 20, 24), factors=(1, 1, 2)),
            Symbol("b", "eni", "sm", (3, 4, 5, 6, 7, 8, 9, 12, 15, 18), factors=(1, 1, 2)),
            Symbol("S", "yuza", "sm\u00b2", ()),
        ),
        cases=(
            Case(code="yuza",
                 marker="yuzini toping",
                 target="S", formula="a*b", inputs=("a", "b"),
                 question="Bo'yi {a} va eni {b} bo'lgan to'g'ri to'rtburchakning yuzini toping.",
                 label="yuza", unit="sm\u00b2",
                 # (1) perimeter formula, (2) added the sides, (3) answered with a side
                 wrong=("2*(a+b)", "a+b", "a")),
            Case(code="tomon",
                 marker="enini toping",
                 target="b", formula="S/a", inputs=("S", "a"),
                 question="Yuzi {S} va bo'yi {a} bo'lgan to'g'ri to'rtburchakning enini toping.",
                 label="eni", unit="sm",
                 # (1) multiplied instead of divided, (2) answered with the given side,
                 # (3) subtracted instead of divided
                 wrong=("S*a", "a", "S-a"),
                 derived=(("S", "a*b"),), distinct=(("a", "b"),)),
        ),
        competence="matematika.geometriya",
    ),
    CurriculumFamily(
        code="matematika-27",
        title="Yuz o'lchov birliklari",
        pin=TopicPin(book=BOOK_2, title_re=r"^Yuz o'lchov birliklari$", grade=5,
                     directions=("GEOMETRY",),
                     keywords=("yuz o\u2018lchov birliklari", "gektar", "kvadrat metr")),
        symbols=(
            Symbol("a", "yuza", "m\u00b2", (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25), factors=(1, 10, 100)),            Symbol("g", "yer maydoni", "m\u00b2", (10000, 20000, 30000, 50000, 80000, 100000, 250000),
                   factors=(1, 2, 4)),
            Symbol("r", "tomorqa", "m\u00b2", (100, 200, 300, 500, 800, 1200, 1500), factors=(1, 2, 3)),
            Symbol("d", "yuza", "dm\u00b2", ()),
            Symbol("ga", "yer maydoni", "ga", ()),
            Symbol("ar", "tomorqa", "ar", ()),
        ),
        cases=(
            Case(code="m2-dm2",
                 marker="kvadrat detsimetrda",
                 target="d", formula="a*100", inputs=("a",),
                 question="{a} ni kvadrat detsimetrda ifodalang.",
                 label="yuza", unit="dm\u00b2",
                 # (1) kept the number, (2) multiplied by 10, (3) multiplied by 1000
                 wrong=("a", "a*10", "a*1000")),
            Case(code="m2-ga",
                 marker="gektarda ifodalang",
                 target="ga", formula="g/10000", inputs=("g",),
                 question="Maydoni {g} bo'lgan yer maydonini gektarda ifodalang.",
                 label="yer maydoni", unit="ga",
                 # (1) kept the number, (2) divided by 100 (ar, not gektar),
                 # (3) multiplied instead of divided
                 wrong=("g", "g/100", "g*10000")),
            Case(code="m2-ar",
                 marker="tomorqani arda",
                 target="ar", formula="r/100", inputs=("r",),
                 question="Maydoni {r} bo'lgan tomorqani arda ifodalang.",
                 label="tomorqa", unit="ar",
                 # (1) kept the number, (2) divided by 10, (3) multiplied by 10
                 wrong=("r", "r/10", "r*10")),
        ),
        competence="matematika.geometriya",
    ),
    CurriculumFamily(
        code="matematika-28",
        title="To'g'ri burchakli parallelepiped va kub hajmi",
        pin=TopicPin(book=BOOK_2,
                     title_re=r"^To'g'ri burchakli parallelepiped va kub hajmi$", grade=5,
                     directions=("GEOMETRY",),
                     keywords=("hajm", "qirra", "kub")),
        symbols=(
            Symbol("a", "qirra", "sm", (4, 5, 6, 8, 9, 10, 11, 12), factors=(1, 1, 2)),
            Symbol("b", "eni", "sm", (2, 3, 4, 5, 6, 7, 8, 9), factors=(1, 1, 2)),
            Symbol("c", "balandligi", "sm", (2, 3, 4, 5, 6, 7, 8), factors=(1, 1, 2)),
            Symbol("V", "hajm", "sm\u00b3", ()),
        ),
        cases=(
            Case(code="parallelepiped",
                 marker="parallelepipedning hajmini toping",
                 target="V", formula="a*b*c", inputs=("a", "b", "c"),
                 question="Qirralari {a}, {b} va {c} bo'lgan to'g'ri burchakli parallelepipedning hajmini toping.",
                 label="hajm", unit="sm\u00b3",
                 # (1) surface-area formula, (2) added the edges, (3) forgot one edge,
                 # (4) added only two edges
                 wrong=("2*(a*b+a*c+b*c)", "a+b+c", "a*b", "a+b")),
            Case(code="qirra",
                 marker="balandligini toping",
                 target="c", formula="V/(a*b)", inputs=("V", "a", "b"),
                 question="Hajmi {V}, asos qirralari {a} va {b} bo'lgan to'g'ri burchakli "
                          "parallelepipedning balandligini toping.",
                 label="balandlik", unit="sm",
                 # (1) divided by one base edge only (twice, for the other edge),
                 # (2) answered with a base edge, (3) multiplied the base edges only
                 wrong=("V/a", "V/b", "a", "b", "a*b"),
                 derived=(("V", "a*b*c"),), distinct=(("a", "b"),)),
            Case(code="kub",
                 marker="kubning hajmini toping",
                 target="V", formula="a*a*a", inputs=("a",),
                 question="Qirrasi {a} bo'lgan kubning hajmini toping.",
                 label="hajm", unit="sm\u00b3",
                 # (1) a + a + a, (2) forgot one factor, (3) surface-area formula
                 wrong=("3*a", "a*a", "6*a*a")),
        ),
        competence="matematika.geometriya",
    ),
    CurriculumFamily(
        code="matematika-29",
        title="O'nli kasrlarni qo'shish va ayirish",
        pin=TopicPin(book=BOOK_2,
                     title_re=r"^O'nli kasrlarni qo'shish va ayirish$", grade=5,
                     directions=("NUMBER",),
                     keywords=("o\u2018nli kasr", "o'nli kasr", "vergul")),
        symbols=(
            Symbol("a", "birinchi son", "", (15, 25, 35, 45, 55, 65, 75, 85), scale=10,
                   factors=(1, 1, 2)),
            Symbol("b", "ikkinchi son", "", (12, 24, 36, 48), scale=10, factors=(1, 1, 2)),
            Symbol("c", "natija", "", ()),
        ),
        cases=(
            Case(code="qoshish",
                 marker="yig'indisini toping",
                 target="c", formula="a+b", style="decimal:1", inputs=("a", "b"),
                 question="{a} va {b} o'nli kasrlarning yig'indisini toping.",
                 label="yig'indi", unit="",
                 # (1) answered with the first addend, (2) with the second,
                 # (3) dropped both decimal parts, (4) dropped the second decimal part
                 wrong=("a", "b", "floor(a)+floor(b)", "a+floor(b)", "floor(a)+b"),
                 distinct=(("a", "b"),)),
            Case(code="ayirish",
                 marker="ayirmasini toping",
                 target="c", formula="a-b", style="decimal:1", inputs=("a", "b"),
                 question="{a} va {b} o'nli kasrlarning ayirmasini toping.",
                 label="ayirma", unit="",
                 # (1) answered with the first number, (2) with the second,
                 # (3) added instead of subtracting, (4) dropped both decimal parts
                 wrong=("a", "b", "a+b", "floor(a)-floor(b)", "floor(a)-b"),
                 order=(("a", "b"),), distinct=(("a", "b"),)),
        ),
        competence="matematika.sonlar",
    ),
    CurriculumFamily(
        code="matematika-30",
        title="Ko'pburchak perimetri",
        pin=TopicPin(book=BOOK_1, title_re=r"^Ko'pburchak perimetri$", grade=5,
                     directions=("GEOMETRY",),
                     keywords=("perimetri", "perimetrini", "to\u2018g\u2018ri to\u2018rtburchak")),
        symbols=(
            Symbol("a", "bo'yi", "sm", (8, 9, 10, 11, 12, 14, 15, 16, 18, 20), factors=(1, 1, 2)),
            Symbol("b", "eni", "sm", (4, 5, 6, 7, 8, 9, 10, 12, 15), factors=(1, 1, 2)),
            Symbol("P", "perimetr", "sm", ()),
        ),
        cases=(
            Case(code="perimetr",
                 marker="perimetrini toping",
                 target="P", formula="2*(a+b)", inputs=("a", "b"),
                 question="Bo'yi {a} va eni {b} bo'lgan to'g'ri to'rtburchakning perimetrini toping.",
                 label="perimetr", unit="sm",
                 # (1) forgot the factor 2, (2) area instead of perimeter, (3) doubled one side only
                 wrong=("a+b", "a*b", "2*a+b")),
            Case(code="tomon",
                 marker="enini toping",
                 target="b", formula="P/2-a", inputs=("P", "a"),
                 question="Perimetri {P} va bo'yi {a} bo'lgan to'g'ri to'rtburchakning enini toping.",
                 label="eni", unit="sm",
                 # (1) forgot to halve, (2) added instead of subtracted, (3) doubled a, not P,
                 # (4) used the half-perimeter, (5) added the two sides
                 wrong=("P-a", "P/2+a", "P-2*a", "P/2", "a+b"),
                 derived=(("P", "2*(a+b)"),), distinct=(("a", "b"),)),
        ),
        competence="matematika.geometriya",
    ),
)

register_families(SUBJECT, FAMILIES)
