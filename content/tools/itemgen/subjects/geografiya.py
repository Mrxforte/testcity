"""Geography: 20 formula families (scale, population density, climate, rivers).

Every item keeps its own data in `tags` so `validate_family_item` recomputes the
answer independently, and evidence is a real sentence from the geography books.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "geografiya"

MAP_CM = (1, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20)
SCALE = (10000, 25000, 50000, 100000, 200000, 500000, 1000000, 2500000)
PEOPLE = (50000, 120000, 250000, 400000, 600000, 900000, 1500000, 4000000, 12000000)
AREA = (500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 450000)
TEMPERATURE = (-20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 35, 40)
RAIN = (120, 240, 360, 480, 600, 720, 960, 1200, 1800, 2400)
HEIGHT = (100, 200, 300, 500, 800, 1000, 1500, 2000, 3000, 4000)
RIVER = (100, 200, 300, 400, 600, 800, 1000, 1500, 2000, 2500)
PERCENT = (2, 3, 5, 6, 8, 10, 12, 15, 20, 25, 30)
DEGREES = (15, 30, 45, 60, 90, 120, 150, 180, 210)

FAMILIES = (
    FormulaFamily(
        code="geografiya-01", title="Xaritadagi masofa", topic="masshtab",
        formula="D*100000/k", answer_label="xaritadagi masofa", answer_unit="sm",
        question="Yerda {D} masofa {k} masshtabli xaritada necha santimetr bo'ladi?",
        symbols=(SymbolSpec("D", "haqiqiy masofa", "km", (1, 2, 3, 5, 8, 10, 15, 20, 25, 30)),
                 SymbolSpec("k", "masshtab maxraji", "", SCALE)),
        grade=5, competence="masshtab.masofa", wrong=("D*1000000/k", "k*D/100000"),
        keywords=("masshtab",),
    ),
    FormulaFamily(
        code="geografiya-02", title="Haqiqiy masofa", topic="masshtab",
        formula="d*k/100000", answer_label="haqiqiy masofa", answer_unit="km",
        question="Xaritada {d} masofa {k} masshtabda qanday haqiqiy masofaga to'g'ri keladi?",
        symbols=(SymbolSpec("d", "xaritadagi masofa", "sm", MAP_CM),
                 SymbolSpec("k", "masshtab maxraji", "", SCALE)),
        grade=5, competence="masshtab.masofa", wrong=("d*k/1000000", "k/(d*100000)"),
        keywords=("masshtab",),
    ),
    FormulaFamily(
        code="geografiya-03", title="Masshtab maxraji", topic="masshtab",
        formula="D*100000/d", answer_label="masshtab maxraji", answer_unit="",
        question="Yerda {D} masofa xaritada {d} bilan ko'rsatilgan. Xaritaning masshtab maxraji qancha?",
        symbols=(SymbolSpec("D", "haqiqiy masofa", "km", (1, 2, 3, 5, 8, 10, 15, 20)),
                 SymbolSpec("d", "xaritadagi masofa", "sm", MAP_CM)),
        grade=6, competence="masshtab.maxraj", wrong=("D*1000000/d", "d*100000/D"),
        keywords=("masshtab",),
    ),
    FormulaFamily(
        code="geografiya-04", title="Aholi zichligi", topic="aholi",
        formula="P/S", answer_label="aholi zichligi", answer_unit="kishi/km²",
        question="Hududning maydoni {S}, aholisi {P}. Aholi zichligi qancha?",
        symbols=(SymbolSpec("P", "aholi soni", "kishi", PEOPLE, boost_limit=10 ** 9),
                 SymbolSpec("S", "maydon", "km²", AREA)),
        grade=8, competence="aholi.zichlik", wrong=("P*S", "S/P"),
        keywords=("aholi", "zichlik"),
    ),
    FormulaFamily(
        code="geografiya-05", title="Aholi soni (zichlikdan)", topic="aholi",
        formula="rho*S", answer_label="aholi soni", answer_unit="kishi",
        question="Aholi zichligi {rho}, hudud maydoni {S}. Aholi soni qancha?",
        symbols=(SymbolSpec("rho", "zichlik", "kishi/km²", (5, 10, 20, 25, 40, 50, 75, 100, 150, 200)),
                 SymbolSpec("S", "maydon", "km²", AREA)),
        grade=8, competence="aholi.zichlik", wrong=("rho/S", "S/rho"),
        keywords=("aholi", "zichlik"),
    ),
    FormulaFamily(
        code="geografiya-06", title="Hudud maydoni", topic="maydon",
        formula="P/rho", answer_label="maydon", answer_unit="km²",
        question="Aholisi {P}, zichligi {rho}. Hududning maydoni qancha?",
        symbols=(SymbolSpec("P", "aholi soni", "kishi", PEOPLE, boost_limit=10 ** 9),
                 SymbolSpec("rho", "zichlik", "kishi/km²", (5, 10, 20, 25, 40, 50, 100))),
        grade=8, competence="aholi.zichlik", wrong=("P*rho", "rho/P"),
        keywords=("maydon", "aholi"),
    ),
    FormulaFamily(
        code="geografiya-07", title="Harorat amplitudasi", topic="harorat",
        formula="tmax-tmin", answer_label="amplituda", answer_unit="°C",
        question="Eng yuqori harorat {tmax}, eng past harorat {tmin}. Harorat amplitudasi qancha?",
        symbols=(SymbolSpec("tmax", "eng yuqori harorat", "°C", (15, 20, 25, 30, 35, 40)),
                 SymbolSpec("tmin", "eng past harorat", "°C", (-25, -20, -15, -10, -5, 0, 5))),
        grade=6, competence="iqlim.amplituda", wrong=("tmax+tmin", "tmin-tmax"),
        keywords=("harorat",),
    ),
    FormulaFamily(
        code="geografiya-08", title="O'rtacha harorat", topic="harorat",
        formula="(t1+t2+t3)/3", answer_label="o'rtacha harorat", answer_unit="°C",
        question="Uch kunda harorat {t1}, {t2} va {t3} bo'ldi. O'rtacha harorat qancha?",
        symbols=(SymbolSpec("t1", "birinchi kun harorati", "°C", TEMPERATURE),
                 SymbolSpec("t2", "ikkinchi kun harorati", "°C", TEMPERATURE),
                 SymbolSpec("t3", "uchinchi kun harorati", "°C", TEMPERATURE)),
        grade=6, competence="iqlim.ortacha", wrong=("t1+t2+t3", "(t1+t2)/3"),
        keywords=("harorat",),
    ),
    FormulaFamily(
        code="geografiya-09", title="Aholining o'sish sur'ati", topic="aholi",
        formula="(P2-P1)*100/P1", answer_label="o'sish sur'ati", answer_unit="%",
        question="Aholi soni {P1} dan {P2} ga yetdi. O'sish sur'ati necha foiz?",
        symbols=(SymbolSpec("P1", "dastlabki aholi", "kishi", (100000, 200000, 300000, 400000, 500000, 750000)),
                 SymbolSpec("P2", "keyingi aholi", "kishi", (110000, 220000, 360000, 500000, 600000, 900000))),
        grade=8, competence="aholi.osish", wrong=("(P2-P1)*100/P2", "(P2+P1)*100/P1"),
        keywords=("aholi",),
    ),
    FormulaFamily(
        code="geografiya-10", title="Aholi soni (o'sishdan keyin)", topic="aholi",
        formula="P1*(100+p)/100", answer_label="aholi soni", answer_unit="kishi",
        question="Aholi soni {P1}, yillik o'sish {p}. Bir yildan keyin aholi qancha bo'ladi?",
        symbols=(SymbolSpec("P1", "aholi soni", "kishi", (100000, 200000, 250000, 400000, 500000, 800000)),
                 SymbolSpec("p", "o'sish", "%", PERCENT)),
        grade=8, competence="aholi.osish", wrong=("P1*p/100", "P1*(p-100)/100"),
        keywords=("aholi",),
    ),
    FormulaFamily(
        code="geografiya-11", title="Aholi soni (o'sishdan oldin)", topic="aholi",
        formula="P2*100/(100+p)", answer_label="aholi soni", answer_unit="kishi",
        question="Bir yildan keyin aholi {P2} ga yetdi, yillik o'sish {p}. Dastlab qancha aholi bo'lgan?",
        symbols=(SymbolSpec("P2", "keyingi aholi", "kishi", (110000, 210000, 250000, 420000, 550000, 880000)),
                 SymbolSpec("p", "o'sish", "%", PERCENT)),
        grade=8, competence="aholi.osish", wrong=("P2*p/100", "P2*(100+p)/100"),
        keywords=("aholi",),
    ),
    FormulaFamily(
        code="geografiya-12", title="O'rtacha oylik yog'in", topic="iqlim",
        formula="y/12", answer_label="o'rtacha oylik yog'in", answer_unit="mm",
        question="Yillik yog'in miqdori {y}. O'rtacha oylik yog'in qancha?",
        symbols=(SymbolSpec("y", "yillik yog'in", "mm", RAIN),),
        grade=6, competence="iqlim.yogin", wrong=("y*12", "12/y"),
        phrasings=("{y} yillik yog'inda har oyga o'rtacha qancha to'g'ri keladi?",
                   "Yillik yog'in {y} bo'lsa, bir oydagi o'rtacha miqdor qancha?"),
        keywords=("iqlim",),
    ),
    FormulaFamily(
        code="geografiya-13", title="Balandlikka qarab harorat pasayishi", topic="harorat",
        formula="h/1000*6", answer_label="harorat farqi", answer_unit="°C",
        question="Tog' cho'qqisiga {h} ko'tarilganda harorat qanchaga pasayadi? (har 1000 m da 6 °C)",
        symbols=(SymbolSpec("h", "balandlik", "m", HEIGHT),),
        grade=6, competence="iqlim.balandlik", wrong=("h/100*6", "h/1000/6"),
        phrasings=("Balandlik {h} bo'lsa, harorat qanchaga kamayadi?",),
        keywords=("harorat",),
    ),
    FormulaFamily(
        code="geografiya-14", title="Balandlik (harorat farqidan)", topic="harorat",
        formula="t*1000/6", answer_label="balandlik", answer_unit="m",
        question="Harorat {t} ga pasaygan. Balandlik qancha? (har 1000 m da 6 °C)",
        symbols=(SymbolSpec("t", "harorat farqi", "°C", (3, 6, 9, 12, 15, 18, 21, 24, 30)),),
        grade=6, competence="iqlim.balandlik", wrong=("t*100/6", "t*6"),
        keywords=("harorat",),
    ),
    FormulaFamily(
        code="geografiya-15", title="Daryo nishabi", topic="daryo",
        formula="h*100/L", answer_label="nishab", answer_unit="sm/km",
        question="Daryo manbasi {h} balandlikda, uzunligi {L}. Nishabi qancha? (nishab = h / L, sm/km)",
        symbols=(SymbolSpec("h", "balandlik", "m", (100, 200, 300, 400, 500, 800, 1000)),
                 SymbolSpec("L", "daryo uzunligi", "km", RIVER)),
        grade=7, competence="daryo.nishab", wrong=("h*1000/L", "L*100/h"),
        keywords=("daryo",),
    ),
    FormulaFamily(
        code="geografiya-16", title="Daryo uzunligi", topic="daryo",
        formula="h*100/n", answer_label="uzunlik", answer_unit="km",
        question="Daryo manbasi balandligi {h}, nishabi {n}. Daryo uzunligi qancha?",
        symbols=(SymbolSpec("h", "balandlik", "m", (100, 200, 300, 400, 500, 800, 1000)),
                 SymbolSpec("n", "nishab", "sm/km", (2, 4, 5, 10, 20, 25, 50))),
        grade=7, competence="daryo.nishab", wrong=("h*1000/n", "n*100/h"),
        keywords=("daryo",),
    ),
    FormulaFamily(
        code="geografiya-17", title="Vaqt mintaqalari farqi", topic="gradus",
        formula="d*4", answer_label="vaqt farqi", answer_unit="minut",
        question="Ikki shahar orasidagi uzunlik farqi {d}. Ularning mahalliy vaqtlari qanchaga farq qiladi? (1° = 4 minut)",
        symbols=(SymbolSpec("d", "uzunlik farqi", "°", DEGREES),),
        grade=6, competence="vaqt.mintaqa", wrong=("d/4", "d*15"),
        phrasings=("Uzunliklar {d} ga farq qilsa, vaqt farqi qancha?",),
        keywords=("gradus",),
    ),
    FormulaFamily(
        code="geografiya-18", title="Uzunlik farqi (vaqtdan)", topic="gradus",
        formula="t/4", answer_label="uzunlik farqi", answer_unit="°",
        question="Nuqtalar mahalliy vaqti {t} ga farq qiladi. Uzunlik farqi qancha? (1° = 4 minut)",
        symbols=(SymbolSpec("t", "vaqt farqi", "minut", (20, 40, 60, 80, 120, 180, 240, 360)),),
        grade=6, competence="vaqt.mintaqa", wrong=("t*4", "t/15"),
        keywords=("gradus",),
    ),
    FormulaFamily(
        code="geografiya-19", title="Aholining bir qismi (foiz)", topic="foiz",
        formula="p*N/100", answer_label="kishi soni", answer_unit="kishi",
        question="Aholining {p} shahar aholisi. Umumiy aholi {N}. Shahar aholisi qancha?",
        symbols=(SymbolSpec("p", "ulush", "%", PERCENT),
                 SymbolSpec("N", "umumiy aholi", "kishi", (100000, 200000, 400000, 500000, 800000))),
        grade=8, competence="aholi.foiz", wrong=("p*N", "N*100/p"),
        keywords=("foiz", "aholi"),
    ),
    FormulaFamily(
        code="geografiya-20", title="Umumiy aholi (foizdan)", topic="foiz",
        formula="N*100/p", answer_label="umumiy aholi", answer_unit="kishi",
        question="Shahar aholisi {N} va bu umumiy aholining {p} ini tashkil qiladi. Umumiy aholi qancha?",
        symbols=(SymbolSpec("N", "shahar aholisi", "kishi", (50000, 100000, 150000, 200000, 400000)),
                 SymbolSpec("p", "ulush", "%", PERCENT)),
        grade=8, competence="aholi.foiz", wrong=("N*p/100", "N*p"),
        keywords=("foiz", "aholi"),
    ),
)

register_families(SUBJECT, FAMILIES)
