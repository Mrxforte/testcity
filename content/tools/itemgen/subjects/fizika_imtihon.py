"""Fizika: imtihon namunalaridan olingan oilalar (8–11 sinf).

Har bir oila real test savoli shaklidan yasalgan (30.06.2019 fizika varianti):
Om qonuni, izotermik jarayon, Lorens kuchi, fotoeffekt, suyuqlik bosimi,
tovush to'lqini, og'irlik kuchi, ketma-ket kondensator, mol → hajm.

Bir bosqichli 7-sinf drillidan farqi: savol birlik almashtirishni (km/s, mT,
μm, mol, kPa) va formulani tanlashni talab qiladi, javob esa 2–3 hisobdan keyin
chiqadi. `itemgen.formula` javobni ikki marta (builder + validator) hisoblaydi.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "fizika"
GRADES = (8, 9, 10, 11)

CHARGE = (60, 120, 180, 240, 360, 600)
SECONDS = (60, 120, 240, 300)
OHM = (10, 20, 30, 40, 50, 60, 80)
PRESSURE_KPA = (100, 200, 400, 500)
VOLUME_L = (2, 4, 5, 6, 8, 10, 12)
SPEED_KMS = (1000, 2000, 5000, 10000)
INDUCTION_MT = (1, 2, 5, 10, 20)
WAVELENGTH_UM = (0.15, 0.2, 0.25, 0.3, 0.4)
THRESHOLD_UM = (0.5, 0.6, 0.8, 1.0)
LIQUID_DENSITY = (800, 900, 1000, 1030, 1360)
COLUMN_HEIGHT = (2, 5, 10, 15, 20, 25)
SOUND_SPEED = (300, 330, 340, 350)
FREQUENCY = (50, 100, 170, 340, 500, 680)
BODY_MASS = (10, 20, 50, 60, 80)
GRAVITY = (1.6, 3.7, 9.8, 24.8)
CAPACITANCE = (2, 3, 4, 6, 12, 24)
AMOUNT = (1, 2, 5, 10, 100)
MOLAR_MASS = (27, 56, 64, 200, 201)
DENSITY = (2700, 7800, 8900, 13600)

FAMILIES = (
    FormulaFamily(
        code="fizika-31", title="Om qonuni (kuchlanish)", topic="elektr",
        formula="q/t*R", answer_label="kuchlanish", answer_unit="V",
        question=("O'tkazgichdan {t} vaqt ichida {q} zaryad o'tdi. O'tkazgichning "
                  "qarshiligi {R} bo'lsa, uning uchlaridagi kuchlanishni toping."),
        symbols=(SymbolSpec("q", "zaryad", "C", CHARGE),
                 SymbolSpec("t", "vaqt", "s", SECONDS),
                 SymbolSpec("R", "qarshilik", "Ω", OHM)),
        grade=8, grades=GRADES, difficulty="hard", competence="elektr.om_qonuni",
        wrong=("q/t", "t*R/q", "q/t*R/1000"),
        keywords=("Om qonuni", "tok kuchi", "kuchlanish"),
    ),
    FormulaFamily(
        code="fizika-32", title="Izotermik jarayon", topic="gaz qonunlari",
        formula="P*V1/V2", answer_label="oxirgi bosim", answer_unit="kPa",
        question=("Gaz {V1} hajmdan {V2} hajmgacha izotermik siqildi. Boshlang'ich bosimi "
                  "{P} bo'lsa, oxirgi bosimini toping."),
        symbols=(SymbolSpec("P", "bosim", "kPa", PRESSURE_KPA, factors=(1,), offsets=(0,)),
                 SymbolSpec("V1", "hajm", "l", VOLUME_L, factors=(1,), offsets=(0,)),
                 SymbolSpec("V2", "hajm", "l", VOLUME_L, factors=(1,), offsets=(0,))),
        grade=10, grades=GRADES, difficulty="hard", competence="molekulyar.izotermik",
        wrong=("P*V2/V1", "P*(V1-V2)", "P+(V1-V2)*10"),
        keywords=("izotermik", "Boyl-Mariott"),
    ),
    FormulaFamily(
        code="fizika-33", title="Lorens kuchi (magnit maydon)", topic="magnit",
        formula="1.6*v*B*10**-4", answer_label="kuch", answer_unit="10⁻¹⁵ N",
        question=("Zaryadi 1,6·10⁻¹⁹ C bo'lgan zarra induksiyasi {B} bo'lgan magnit maydonda "
                  "{v} tezlik bilan harakatlanmoqda. Zarraga ta'sir etuvchi kuchni "
                  "(10⁻¹⁵ N) toping."),
        symbols=(SymbolSpec("v", "tezlik", "km/s", SPEED_KMS),
                 SymbolSpec("B", "induksiya", "mT", INDUCTION_MT)),
        grade=11, grades=GRADES, difficulty="hard", competence="magnit.lorens",
        wrong=("1.6*v*B*10**-3", "1.6*v/B*10**-4", "1.6*v*B*10**-5"),
        keywords=("magnit maydon", "Lorens kuchi"),
    ),
    FormulaFamily(
        code="fizika-34", title="Fotoeffekt (kinetik energiya ulushi)", topic="optika",
        formula="(1-l/l0)*100", answer_label="ulush", answer_unit="%",
        question=("To'lqin uzunligi {l} bo'lgan yorug'lik qizil chegarasi {l0} bo'lgan "
                  "metall sirtiga tushmoqda. Foton energiyasining necha foizi elektronning "
                  "kinetik energiyasiga aylanadi?"),
        symbols=(SymbolSpec("l", "to'lqin uzunligi", "μm", WAVELENGTH_UM,
                            factors=(1,), offsets=(0,)),
                 SymbolSpec("l0", "qizil chegara", "μm", THRESHOLD_UM,
                            factors=(1,), offsets=(0,))),
        grade=11, grades=GRADES, difficulty="hard", competence="optika.fotoeffekt",
        wrong=("(1-l/l0)*100", "l/l0*100", "l0/l*100"),
        keywords=("fotoeffekt", "qizil chegara"),
    ),
    FormulaFamily(
        code="fizika-35", title="Suyuqlik ustuni bosimi", topic="gidrostatika",
        formula="rho*10*h/1000", answer_label="bosim", answer_unit="kPa",
        question=("Zichligi {rho} bo'lgan suyuqlik ustunining balandligi {h}. Ustunning "
                  "ostidagi bosimni (kPa) toping."),
        symbols=(SymbolSpec("rho", "zichlik", "kg/m³", LIQUID_DENSITY),
                 SymbolSpec("h", "balandlik", "m", COLUMN_HEIGHT, factors=(1, 2),
                            offsets=(0,))),
        grade=8, grades=GRADES, difficulty="hard", competence="gidrostatika.bosim",
        wrong=("rho*h/1000", "rho*10*h", "rho*10/h"),
        keywords=("suyuqlik bosimi", "gidrostatik bosim"),
    ),
    FormulaFamily(
        code="fizika-36", title="Tovush to'lqin uzunligi", topic="tebranish",
        formula="v/nu", answer_label="to'lqin uzunligi", answer_unit="m",
        question="Chastotasi {nu} bo'lgan tovushning to'lqin uzunligini toping. Tovush tezligi {v}.",
        symbols=(SymbolSpec("v", "tezlik", "m/s", SOUND_SPEED),
                 SymbolSpec("nu", "chastota", "Hz", FREQUENCY)),
        grade=9, grades=GRADES, difficulty="hard", competence="tebranish.tolqin",
        wrong=("v*nu/1000", "nu/v", "v/nu/2"),
        keywords=("tovush", "to'lqin uzunligi"),
    ),
    FormulaFamily(
        code="fizika-37", title="Og'irlik kuchi (turli sayyora)", topic="dinamika",
        formula="m*g", answer_label="og'irlik kuchi", answer_unit="N",
        question=("Massasi {m} bo'lgan jism erkin tushish tezlanishi {g} bo'lgan osmon "
                  "jismida turibdi. Jismga ta'sir etuvchi og'irlik kuchini toping."),
        symbols=(SymbolSpec("m", "massa", "kg", BODY_MASS, factors=(1, 2, 5)),
                 SymbolSpec("g", "erkin tushish tezlanishi", "m/s²", GRAVITY,
                            factors=(1,), offsets=(0,))),
        grade=9, grades=GRADES, difficulty="hard", competence="dinamika.ogirlik",
        wrong=("m/g", "m*g*2", "g/m"),
        keywords=("og'irlik kuchi", "erkin tushish"),
    ),
    FormulaFamily(
        code="fizika-38", title="Kondensatorlar ketma-ket ulanishi", topic="elektr",
        formula="C1*C2/(C1+C2)", answer_label="umumiy sig'im", answer_unit="μF",
        question=("Sig'imlari {C1} va {C2} bo'lgan ikkita kondensator ketma-ket ulangan. "
                  "Umumiy sig'imni toping."),
        symbols=(SymbolSpec("C1", "sig'im", "μF", CAPACITANCE, factors=(1,), offsets=(0,)),
                 SymbolSpec("C2", "sig'im", "μF", CAPACITANCE, factors=(1,), offsets=(0,))),
        grade=9, grades=GRADES, difficulty="hard", competence="elektr.kondensator",
        wrong=("C1+C2", "C1*C2", "C1+C2/2"),
        keywords=("kondensator", "ketma-ket ulanish"),
    ),
    FormulaFamily(
        code="fizika-39", title="Modda hajmi (mol orqali)", topic="molekulyar",
        formula="n*M/rho", answer_label="hajm", answer_unit="l",
        question=("Miqdori {n} bo'lgan moddaning molyar massasi {M}, zichligi {rho}. "
                  "Moddaning hajmini (l) toping."),
        symbols=(SymbolSpec("n", "modda miqdori", "mol", AMOUNT, factors=(1, 2, 5, 10),
                            offsets=(0,)),
                 SymbolSpec("M", "molyar massa", "g/mol", MOLAR_MASS,
                            factors=(1,), offsets=(0,)),
                 SymbolSpec("rho", "zichlik", "kg/m³", DENSITY)),
        grade=10, grades=GRADES, difficulty="hard", competence="molekulyar.mol_hajm",
        wrong=("n*M", "n*M/(rho*10)", "n*M/rho/1000"),
        keywords=("molyar massa", "modda miqdori", "zichlik"),
    ),
)

register_families(SUBJECT, FAMILIES)

__all__ = ["FAMILIES"]
