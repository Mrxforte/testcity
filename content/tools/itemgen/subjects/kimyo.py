"""Chemistry: 20 formula families built on the shared `itemgen.formula` engine.

Molar mass is always given in the statement (no periodic table needed), so every
item stays solvable from its own text while values and wording change each draw.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "kimyo"

MOLAR = (16, 18, 20, 23, 28, 32, 34, 40, 44, 46, 56, 58, 64, 80, 98, 100, 108, 120)
MASS = (2, 4, 5, 6, 8, 9, 10, 11, 12, 16, 18, 20, 22, 24, 30, 32, 36, 40, 44, 48)
MOLES = (0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)
VOLUME = (0.5, 1, 2, 3, 4, 5, 6, 8, 10, 11.2, 22.4, 44.8)
PERCENT = (5, 8, 10, 12, 15, 20, 25, 30, 40, 50)
SOLUTION = (50, 100, 150, 200, 250, 300, 400, 500, 600, 800, 1000)
CONCENTRATION = (0.1, 0.2, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5)
LITRES = (0.1, 0.2, 0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5)
MOLAR_VOLUME = 22.4

FAMILIES = (
    FormulaFamily(
        code="kimyo-01", title="Modda miqdori (mol)", topic="mol",
        formula="m/M", answer_label="modda miqdori", answer_unit="mol",
        question="Massasi {m}, molyar massasi {M} bo'lgan moddaning modda miqdori qancha?",
        symbols=(SymbolSpec("m", "massa", "g", MASS), SymbolSpec("M", "molyar massa", "g/mol", MOLAR)),
        grade=7, competence="mol.modda miqdori", wrong=("m*M", "M/m"),
        keywords=("mol", "modda miqdori"),
    ),
    FormulaFamily(
        code="kimyo-02", title="Massa (mol bo'yicha)", topic="mol",
        formula="n*M", answer_label="massa", answer_unit="g",
        question="{n} moddaning molyar massasi {M}. Uning massasi qancha?",
        symbols=(SymbolSpec("n", "modda miqdori", "mol", MOLES),
                 SymbolSpec("M", "molyar massa", "g/mol", MOLAR)),
        grade=7, competence="mol.massa", wrong=("n/M", "M/n"),
        keywords=("mol", "massa"),
    ),
    FormulaFamily(
        code="kimyo-03", title="Molyar massa", topic="molyar",
        formula="m/n", answer_label="molyar massa", answer_unit="g/mol",
        question="Massasi {m} bo'lgan modda {n} miqdorida olingan. Molyar massasi qancha?",
        symbols=(SymbolSpec("m", "massa", "g", MASS),
                 SymbolSpec("n", "modda miqdori", "mol", MOLES)),
        grade=8, competence="mol.molyar massa", wrong=("m*n", "n/m"),
        keywords=("molyar massa", "molyar"),
    ),
    FormulaFamily(
        code="kimyo-04", title="Gaz hajmi (normal sharoit)", topic="gaz",
        formula=f"n*{MOLAR_VOLUME}", answer_label="hajm", answer_unit="l",
        question="Normal sharoitda {n} gaz qanday hajmni egallaydi?",
        symbols=(SymbolSpec("n", "modda miqdori", "mol", MOLES),),
        grade=8, competence="gaz.hajm", wrong=(f"n/{MOLAR_VOLUME}", f"{MOLAR_VOLUME}/n"),
        keywords=("gaz", "normal sharoit"),
    ),
    FormulaFamily(
        code="kimyo-05", title="Gaz modda miqdori", topic="gaz",
        formula=f"V/{MOLAR_VOLUME}", answer_label="modda miqdori", answer_unit="mol",
        question="Normal sharoitda {V} hajmni egallagan gazning modda miqdori qancha?",
        symbols=(SymbolSpec("V", "hajm", "l", VOLUME),),
        grade=8, competence="gaz.modda miqdori", wrong=(f"V*{MOLAR_VOLUME}", f"{MOLAR_VOLUME}/V"),
        phrasings=(
            "Normal sharoitda {V} hajmli gazda necha mol modda bor?",
            "{V} gazning normal sharoitdagi modda miqdorini toping.",
            "Hajmi {V} bo'lgan gaz normal sharoitda necha mol?",
        ),
        keywords=("gaz", "hajm"),
    ),
    FormulaFamily(
        code="kimyo-06", title="Gaz massasi (hajmdan)", topic="gaz",
        formula=f"V*M/{MOLAR_VOLUME}", answer_label="massa", answer_unit="g",
        question="Normal sharoitda {V} hajmli gazning molyar massasi {M}. Gaz massasi qancha?",
        symbols=(SymbolSpec("V", "hajm", "l", VOLUME),
                 SymbolSpec("M", "molyar massa", "g/mol", MOLAR)),
        grade=8, competence="gaz.massa", wrong=("V*M", f"M/(V*{MOLAR_VOLUME})"),
        keywords=("gaz", "massa"),
    ),
    FormulaFamily(
        code="kimyo-07", title="Gaz hajmi (massadan)", topic="gaz",
        formula=f"m*{MOLAR_VOLUME}/M", answer_label="hajm", answer_unit="l",
        question="Normal sharoitda massasi {m}, molyar massasi {M} bo'lgan gaz qanday hajmni egallaydi?",
        symbols=(SymbolSpec("m", "massa", "g", MASS),
                 SymbolSpec("M", "molyar massa", "g/mol", MOLAR)),
        grade=8, competence="gaz.hajm", wrong=(f"m*M/{MOLAR_VOLUME}", f"M*{MOLAR_VOLUME}/m"),
        keywords=("gaz", "normal sharoit"),
    ),
    FormulaFamily(
        code="kimyo-08", title="Erigan moddaning massa ulushi", topic="massa ulushi",
        formula="m1*100/m2", answer_label="massa ulushi", answer_unit="%",
        question="{m2} eritmada {m1} modda erigan. Massa ulushi necha foiz?",
        symbols=(SymbolSpec("m1", "erigan modda", "g", (5, 10, 15, 20, 25, 30, 40, 50, 60, 80)),
                 SymbolSpec("m2", "eritma massasi", "g", SOLUTION)),
        grade=7, competence="eritma.massa ulushi", wrong=("m1*200/m2", "m2*100/m1"),
        keywords=("massa ulushi", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-09", title="Erigan modda massasi", topic="massa ulushi",
        formula="w*m2/100", answer_label="massa", answer_unit="g",
        question="{w} li {m2} eritmada qancha modda erigan?",
        symbols=(SymbolSpec("w", "massa ulushi", "%", PERCENT),
                 SymbolSpec("m2", "eritma massasi", "g", SOLUTION)),
        grade=7, competence="eritma.massa ulushi", wrong=("w*m2", "m2*100/w"),
        keywords=("massa ulushi", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-10", title="Eritma massasi", topic="eritma",
        formula="m1*100/w", answer_label="eritma massasi", answer_unit="g",
        question="{m1} moddadan {w} li eritma tayyorlash uchun qancha eritma kerak?",
        symbols=(SymbolSpec("m1", "erigan modda", "g", (5, 10, 20, 25, 30, 40, 50, 60)),
                 SymbolSpec("w", "massa ulushi", "%", PERCENT)),
        grade=7, competence="eritma.massa ulushi", wrong=("m1*w/100", "m1*w"),
        keywords=("eritma", "massa ulushi"),
    ),
    FormulaFamily(
        code="kimyo-11", title="Suv massasi", topic="eritma",
        formula="m2-m1", answer_label="suv massasi", answer_unit="g",
        question="{m2} eritmada {m1} modda erigan. Bunga qancha suv ishlatilgan?",
        symbols=(SymbolSpec("m1", "erigan modda", "g", (5, 10, 20, 25, 30, 40, 50)),
                 SymbolSpec("m2", "eritma massasi", "g", SOLUTION)),
        grade=7, competence="eritma.tarkib", wrong=("m2+m1", "m1"),
        keywords=("eritma", "suv"),
    ),
    FormulaFamily(
        code="kimyo-12", title="Molyar konsentratsiya", topic="konsentratsiya",
        formula="n/V", answer_label="konsentratsiya", answer_unit="mol/l",
        question="{V} eritmada {n} modda erigan. Molyar konsentratsiya qancha?",
        symbols=(SymbolSpec("n", "modda miqdori", "mol", MOLES),
                 SymbolSpec("V", "eritma hajmi", "l", LITRES)),
        grade=11, competence="eritma.konsentratsiya", wrong=("n*V", "V/n"),
        keywords=("konsentratsiya", "molyar"),
    ),
    FormulaFamily(
        code="kimyo-13", title="Eritmadagi modda miqdori", topic="konsentratsiya",
        formula="C*V", answer_label="modda miqdori", answer_unit="mol",
        question="Konsentratsiyasi {C} bo'lgan {V} eritmada qancha modda bor?",
        symbols=(SymbolSpec("C", "konsentratsiya", "mol/l", CONCENTRATION),
                 SymbolSpec("V", "eritma hajmi", "l", LITRES)),
        grade=11, competence="eritma.konsentratsiya", wrong=("C/V", "V/C"),
        keywords=("konsentratsiya", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-14", title="Eritma hajmi", topic="konsentratsiya",
        formula="n/C", answer_label="hajm", answer_unit="l",
        question="{n} moddadan {C} konsentratsiyali eritma tayyorlandi. Hajmi qancha?",
        symbols=(SymbolSpec("n", "modda miqdori", "mol", MOLES),
                 SymbolSpec("C", "konsentratsiya", "mol/l", CONCENTRATION)),
        grade=11, competence="eritma.konsentratsiya", wrong=("n*C", "C/n"),
        keywords=("konsentratsiya", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-15", title="Suyultirish qonuni", topic="konsentratsiya",
        formula="C1*V1/V2", answer_label="konsentratsiya", answer_unit="mol/l",
        question="Konsentratsiyasi {C1} bo'lgan {V1} eritmaga suv qo'shib hajm {V2} ga yetkazildi. Yangi konsentratsiya qancha?",
        symbols=(SymbolSpec("C1", "dastlabki konsentratsiya", "mol/l", CONCENTRATION),
                 SymbolSpec("V1", "dastlabki hajm", "l", (0.1, 0.2, 0.5, 1, 2)),
                 SymbolSpec("V2", "yangi hajm", "l", (1, 2, 4, 5, 10))),
        grade=11, competence="eritma.konsentratsiya", wrong=("C1*V2/V1", "C1*V1*V2"),
        keywords=("konsentratsiya", "suyultirish"),
    ),
    FormulaFamily(
        code="kimyo-16", title="Erigan modda massasi (konsentratsiyadan)", topic="konsentratsiya",
        formula="C*V*M", answer_label="massa", answer_unit="g",
        question="Konsentratsiyasi {C}, hajmi {V} bo'lgan eritmadagi moddaning molyar massasi {M}. Erigan modda massasi qancha?",
        symbols=(SymbolSpec("C", "konsentratsiya", "mol/l", CONCENTRATION),
                 SymbolSpec("V", "eritma hajmi", "l", (0.5, 1, 2, 3, 4, 5)),
                 SymbolSpec("M", "molyar massa", "g/mol", MOLAR)),
        grade=11, competence="eritma.konsentratsiya", wrong=("C*V/M", "C*M/V"),
        keywords=("konsentratsiya", "molyar"),
    ),
    FormulaFamily(
        code="kimyo-17", title="Aralashmadagi massa ulushi", topic="aralashma",
        formula="m1*100/(m1+mw)", answer_label="massa ulushi", answer_unit="%",
        question="{m1} tuz {mw} suvda eritildi. Hosil bo'lgan eritmadagi tuzning massa ulushi necha foiz?",
        symbols=(SymbolSpec("m1", "tuz", "g", (5, 10, 15, 20, 25, 30, 40, 50)),
                 SymbolSpec("mw", "suv", "g", (50, 100, 150, 200, 250, 400, 500))),
        grade=7, competence="eritma.massa ulushi", wrong=("m1*100/mw", "m1*100*mw"),
        keywords=("massa ulushi", "aralashma"),
    ),
    FormulaFamily(
        code="kimyo-18", title="Eritma zichligi", topic="zichlik",
        formula="m/V", answer_label="zichlik", answer_unit="g/ml",
        question="Hajmi {V} bo'lgan eritmaning massasi {m}. Zichligi qancha?",
        symbols=(SymbolSpec("m", "massa", "g", (50, 100, 120, 150, 200, 250, 300, 400)),
                 SymbolSpec("V", "hajm", "ml", (50, 100, 150, 200, 250, 300, 400, 500))),
        grade=7, competence="eritma.zichlik", wrong=("m*V", "V/m"),
        keywords=("zichlik", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-19", title="Eritma massasi (zichlikdan)", topic="zichlik",
        formula="rho*V", answer_label="massa", answer_unit="g",
        question="Zichligi {rho} bo'lgan eritmaning hajmi {V}. Massasi qancha?",
        symbols=(SymbolSpec("rho", "zichlik", "g/ml", (1, 1.05, 1.1, 1.2, 1.25, 1.4, 1.5, 1.8)),
                 SymbolSpec("V", "hajm", "ml", (50, 100, 200, 250, 400, 500, 1000))),
        grade=7, competence="eritma.zichlik", wrong=("rho/V", "V/rho"),
        keywords=("zichlik", "eritma"),
    ),
    FormulaFamily(
        code="kimyo-20", title="Eritma hajmi (zichlikdan)", topic="zichlik",
        formula="m/rho", answer_label="hajm", answer_unit="ml",
        question="Massasi {m}, zichligi {rho} bo'lgan eritma qanday hajmni egallaydi?",
        symbols=(SymbolSpec("m", "massa", "g", (50, 100, 150, 200, 250, 300, 400, 500)),
                 SymbolSpec("rho", "zichlik", "g/ml", (1, 1.05, 1.1, 1.2, 1.25, 1.4, 1.5))),
        grade=7, competence="eritma.zichlik", wrong=("m*rho", "rho/m"),
        keywords=("zichlik", "hajm"),
    ),
)

register_families(SUBJECT, FAMILIES)


# Formula-based items (H2O, CaCO3 ...) live in their own module.
from itemgen.subjects import kimyo_formula  # noqa: E402,F401
