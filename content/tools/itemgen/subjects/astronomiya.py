"""Astronomy: 20 formula families (Kepler, parsec, astronomical units, motion).

Values are drawn with the seeded RNG and re-checked with sympy, so the same rule
yields thousands of different problems.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "astronomiya"

SEMI_MAJOR = (1, 1.5, 2, 3, 4, 5, 6, 8, 9, 10, 16, 25, 36, 49)
PERIOD = (1, 2, 3, 4, 5, 8, 9, 11, 12, 16, 25, 27, 30, 36, 45, 64)
PARSEC = (1, 2, 3, 4, 5, 8, 10, 12, 15, 20, 25, 30, 50, 100)
LIGHT_YEAR = (1, 2, 4, 8, 10, 20, 26, 50, 100, 200, 300, 400)
AU = (1, 2, 3, 4, 5, 10, 20, 30, 40, 50, 100)
KM = (150, 300, 450, 600, 750, 900, 1500, 3000, 6000, 9000)
SECONDS = (100, 200, 300, 400, 500, 600, 800, 1000, 1200, 2000)
DAYS = (29.5, 59, 88.5, 118, 147.5, 177, 206.5, 236, 265.5, 295, 354, 590, 885)
REVOLUTIONS = (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 24)
RADIUS = (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12)
FOCAL = (400, 500, 600, 750, 800, 900, 1000, 1200, 1500, 2000)
LENS = (10, 12, 15, 20, 25, 30, 40, 50)

FAMILIES = (
    FormulaFamily(
        code="astronomiya-01", title="Kepler III qonuni (davr)", topic="Kepler",
        formula="sqrt(a**3)", answer_label="aylanish davri", answer_unit="yil",
        question="Sayyoraning Quyoshdan o'rtacha masofasi {a} bo'lsa, uning aylanish davri necha yil?",
        symbols=(SymbolSpec("a", "katta yarim o'q", "a.b.", SEMI_MAJOR,
                            factors=(1, 1, 2, 3)),),
        grade=11, competence="kepler.davr", wrong=("a**3", "a/2"),
        phrasings=("Katta yarim o'qi {a} bo'lgan sayyoraning aylanish davrini toping.",
                   "Sayyora orbitasining katta yarim o'qi {a} ga teng. T = ?"),
        keywords=("Kepler",),
    ),
    FormulaFamily(
        code="astronomiya-02", title="Kepler III qonuni (masofa)", topic="Kepler",
        formula="cbrt(T**2)", answer_label="katta yarim o'q", answer_unit="a.b.",
        question="Sayyoraning aylanish davri {T} bo'lsa, katta yarim o'qi necha a.b.?",
        symbols=(SymbolSpec("T", "aylanish davri", "yil", PERIOD,
                            factors=(1, 1, 2, 3)),),
        grade=11, competence="kepler.masofa", wrong=("T**2", "T/2"),
        phrasings=("Davri {T} bo'lgan sayyoraning katta yarim o'qini toping.",),
        keywords=("Kepler",),
    ),
    FormulaFamily(
        code="astronomiya-03", title="Parsekni yorug'lik yiliga aylantirish", topic="parsek",
        formula="3.26*pc", answer_label="masofa", answer_unit="yorug'lik yili",
        question="Yulduzgacha masofa {pc}. Bu necha yorug'lik yiliga teng? (1 pc = 3,26 yorug'lik yili)",
        symbols=(SymbolSpec("pc", "masofa", "pc", PARSEC),),
        grade=11, competence="masofa.parsek", wrong=("pc/3.26", "pc*10"),
        phrasings=("{pc} masofani yorug'lik yilida ifodalang.",),
        keywords=("parsek",),
    ),
    FormulaFamily(
        code="astronomiya-04", title="Yorug'lik yilini parsekka aylantirish", topic="parsek",
        formula="ly/3.26", answer_label="masofa", answer_unit="pc",
        question="Yulduzgacha masofa {ly}. Bu necha parsekka teng? (1 pc = 3,26 yorug'lik yili)",
        symbols=(SymbolSpec("ly", "masofa", "yorug'lik yili", LIGHT_YEAR),),
        grade=11, competence="masofa.parsek", wrong=("ly*3.26", "ly/10"),
        phrasings=("{ly} masofani parsekda ifodalang.",),
        keywords=("parsek",),
    ),
    FormulaFamily(
        code="astronomiya-05", title="Astronomik birlikni kilometrga aylantirish", topic="astronomik birlik",
        formula="au*150000000", answer_label="masofa", answer_unit="km",
        question="Masofa {au}. Bu necha kilometrga teng? (1 a.b. = 150 mln km)",
        symbols=(SymbolSpec("au", "masofa", "a.b.", AU, boost_limit=10 ** 9),),
        grade=11, competence="masofa.astronomik birlik", wrong=("au*15000000", "au/150000000"),
        phrasings=("{au} masofani kilometrlarda ifodalang.",),
        keywords=("astronomik birlik",),
    ),
    FormulaFamily(
        code="astronomiya-06", title="Kilometrni astronomik birlikka aylantirish", topic="astronomik birlik",
        formula="km*1000000/150000000", answer_label="masofa", answer_unit="a.b.",
        question="Jismgacha masofa {km} mln km. Bu necha astronomik birlikka teng? (1 a.b. = 150 mln km)",
        symbols=(SymbolSpec("km", "masofa", "mln km", KM, boost_limit=10 ** 9),),
        grade=11, competence="masofa.astronomik birlik", wrong=("km*150/100", "km*150"),
        phrasings=("{km} mln km masofani astronomik birliklarda ifodalang.",),
        keywords=("astronomik birlik",),
    ),
    FormulaFamily(
        code="astronomiya-07", title="Aylanish davri", topic="davr",
        formula="t/N", answer_label="aylanish davri", answer_unit="kun",
        question="Jism {t} kunda {N} marta aylanadi. Bir marta aylanish davri necha kun?",
        symbols=(SymbolSpec("t", "vaqt", "kun", (30, 60, 90, 120, 180, 240, 300, 360)),
                 SymbolSpec("N", "aylanishlar soni", "marta", REVOLUTIONS)),
        grade=11, competence="harakat.davr", wrong=("t*N", "N/t"),
        keywords=("davr",),
    ),
    FormulaFamily(
        code="astronomiya-08", title="Aylanishlar soni", topic="davr",
        formula="t/T", answer_label="aylanishlar soni", answer_unit="marta",
        question="Aylanish davri {T} kun bo'lgan jism {t} kunda necha marta aylanadi?",
        symbols=(SymbolSpec("t", "vaqt", "kun", (300, 360, 600, 720, 900, 1200, 1800)),
                 SymbolSpec("T", "davr", "kun", (5, 10, 12, 15, 20, 30, 50))),
        grade=11, competence="harakat.davr", wrong=("t*T", "T/t"),
        keywords=("davr",),
    ),
    FormulaFamily(
        code="astronomiya-09", title="Oy fazalarining davri", topic="Oy",
        formula="29.5*N", answer_label="vaqt", answer_unit="kun",
        question="Oyning sinodik davri 29,5 kun. {N} ta to'lin Oy orasida qancha kun o'tadi?",
        symbols=(SymbolSpec("N", "davrlar soni", "marta", (2, 3, 4, 5, 6, 8, 10, 12)),),
        grade=11, competence="oy.fazalar", wrong=("N/29.5", "29.5/N"),
        phrasings=("{N} marta yangi Oy ko'rinishi uchun qancha vaqt kerak?",),
        keywords=("Oy",),
    ),
    FormulaFamily(
        code="astronomiya-10", title="Oy fazalari soni", topic="Oy",
        formula="t/29.5", answer_label="fazalar soni", answer_unit="marta",
        question="Sinodik davr 29,5 kun. {t} kunda Oy necha marta to'liq faza siklini o'taydi?",
        symbols=(SymbolSpec("t", "vaqt", "kun", (59, 88.5, 118, 147.5, 177, 236, 295, 354)),),
        grade=11, competence="oy.fazalar", wrong=("t*29.5", "29.5/t"),
        keywords=("Oy",),
    ),
    FormulaFamily(
        code="astronomiya-11", title="Yorug'lik bosib o'tgan masofa", topic="masofa",
        formula="300000*t", answer_label="masofa", answer_unit="km",
        question="Yorug'lik {t} s davomida qancha masofani bosib o'tadi? (c = 300 000 km/s)",
        symbols=(SymbolSpec("t", "vaqt", "s", SECONDS, boost_limit=10 ** 9),),
        grade=11, competence="yoruglik.masofa", wrong=("300000/t", "t/300000"),
        phrasings=("{t} s ichida yorug'lik qancha yo'l bosadi?",),
        keywords=("masofa",),
    ),
    FormulaFamily(
        code="astronomiya-12", title="Yorug'likning borish vaqti", topic="masofa",
        formula="s/300000", answer_label="vaqt", answer_unit="s",
        question="Jismgacha masofa {s}. Yorug'lik bu masofani qancha vaqtda bosib o'tadi? (c = 300 000 km/s)",
        symbols=(SymbolSpec("s", "masofa", "km", (300000, 600000, 900000, 1500000, 3000000,
                                                  6000000, 9000000, 15000000),
                            boost_limit=10 ** 9),),
        grade=11, competence="yoruglik.masofa", wrong=("s*300000", "300000/s"),
        keywords=("masofa",),
    ),
    FormulaFamily(
        code="astronomiya-13", title="Oyda erkin tushish yo'li", topic="Oy",
        formula="1.6*t**2/2", answer_label="yo'l", answer_unit="m",
        question="Oyda erkin tushish tezlanishi 1,6 m/s². Jism {t} s ichida qancha yo'l bosadi?",
        symbols=(SymbolSpec("t", "vaqt", "s", (1, 2, 3, 4, 5, 6, 8, 10)),),
        grade=11, competence="oy.harakat", wrong=("1.6*t", "1.6*t**2"),
        phrasings=("Oy sirtida jism {t} s da qancha masofaga tushadi (g = 1,6 m/s²)?",),
        keywords=("Oy",),
    ),
    FormulaFamily(
        code="astronomiya-14", title="Oyda tushish tezligi", topic="Oy",
        formula="1.6*t", answer_label="tezlik", answer_unit="m/s",
        question="Oyda erkin tushayotgan jism {t} s dan keyin qanday tezlikka erishadi? (g = 1,6 m/s²)",
        symbols=(SymbolSpec("t", "vaqt", "s", (1, 2, 3, 4, 5, 6, 8, 10)),),
        grade=11, competence="oy.harakat", wrong=("1.6*t**2", "1.6/t"),
        keywords=("Oy",),
    ),
    FormulaFamily(
        code="astronomiya-15", title="Teleskopning fokus masofasi", topic="teleskop",
        formula="F/D", answer_label="fokus masofasi", answer_unit="mm",
        question="Ob'ektivning fokus masofasi {F}, okulyarning fokus masofasi {D}. Teleskopning fokus masofasi qancha? (F = f_ob / f_ok)",
        symbols=(SymbolSpec("F", "ob'ektiv fokus masofasi", "mm", FOCAL),
                 SymbolSpec("D", "okulyar fokus masofasi", "mm", LENS)),
        grade=11, competence="teleskop.kattalashtirish", wrong=("F*D", "D/F"),
        keywords=("teleskop",),
    ),
    FormulaFamily(
        code="astronomiya-16", title="Teleskop kattalashtirishi (fokus bo'yicha)", topic="teleskop",
        formula="F/f", answer_label="kattalashtirish", answer_unit="marta",
        question="Ob'ektiv fokus masofasi {F}, okulyar fokus masofasi {f}. Teleskop necha marta kattalashtiradi?",
        symbols=(SymbolSpec("F", "ob'ektiv fokus masofasi", "mm", FOCAL),
                 SymbolSpec("f", "okulyar fokus masofasi", "mm", LENS)),
        grade=11, competence="teleskop.kattalashtirish", wrong=("F*f", "f/F"),
        keywords=("teleskop",),
    ),
    FormulaFamily(
        code="astronomiya-17", title="Okulyar fokus masofasi", topic="teleskop",
        formula="F/k", answer_label="fokus masofasi", answer_unit="mm",
        question="Ob'ektiv fokus masofasi {F}, kerakli kattalashtirish {k} marta. Okulyarning fokus masofasi qancha?",
        symbols=(SymbolSpec("F", "ob'ektiv fokus masofasi", "mm", FOCAL),
                 SymbolSpec("k", "kattalashtirish", "marta", (20, 25, 30, 40, 50, 60, 80, 100))),
        grade=11, competence="teleskop.kattalashtirish", wrong=("F*k", "k/F"),
        keywords=("teleskop",),
    ),
    FormulaFamily(
        code="astronomiya-18", title="Yulduz sirtining yuzasi", topic="yulduz",
        formula="4*3.14*R**2", answer_label="yuza", answer_unit="mln km²",
        question="Yulduzning radiusi {R} mln km. Sirtining yuzasi qancha? (S = 4πR², π = 3,14)",
        symbols=(SymbolSpec("R", "radius", "mln km", RADIUS, factors=(1, 1, 2)),),
        grade=11, competence="yulduz.yuza", wrong=("3.14*R**2", "4*3.14*R"),
        keywords=("yulduz",),
    ),
    FormulaFamily(
        code="astronomiya-19", title="Yulduzning hajmi", topic="yulduz",
        formula="4*3.14*R**3/3", answer_label="hajm", answer_unit="mln km³",
        question="Yulduzning radiusi {R} mln km. Hajmi qancha? (V = 4πR³/3, π = 3,14)",
        symbols=(SymbolSpec("R", "radius", "mln km", RADIUS, factors=(1, 1, 2)),),
        grade=11, competence="yulduz.hajm", wrong=("4*3.14*R**2", "4*3.14*R**3"),
        keywords=("yulduz",),
    ),
    FormulaFamily(
        code="astronomiya-20", title="Quyoshning o'rtacha zichligi", topic="Quyosh",
        formula="m/V", answer_label="zichlik", answer_unit="kg/m³",
        question="Quyoshning massasi {m} kg, hajmi {V} m³ deb olinsa, o'rtacha zichligi qancha?",
        symbols=(SymbolSpec("m", "massa", "kg", (2, 4, 6, 8, 10, 20, 40),
                            factors=(1, 1, 2), boost_limit=10 ** 6),
                 SymbolSpec("V", "hajm", "m³", (2, 4, 5, 8, 10, 20, 25),
                            factors=(1, 1, 2))),
        grade=11, competence="quyosh.zichlik", wrong=("m*V", "V/m"),
        keywords=("Quyosh",),
    ),
)

register_families(SUBJECT, FAMILIES)
