"""Physics: 20 formula families (data, not bespoke code).

Each entry is one school rule; `itemgen.formula` turns it into an algorithm with a
seeded builder, mistake-based distractors and an independent recompute. Adding a
rule means adding a row — no new code path.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "fizika"

SPEED = (20, 25, 30, 40, 50, 60, 72, 80, 90, 100)
DISTANCE = (100, 120, 150, 180, 200, 240, 300, 360, 400, 480, 500, 600)
TIME = (4, 5, 6, 8, 10, 12, 15, 20, 25, 30)
MASS = (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 40)
VOLUME = (1, 2, 3, 4, 5, 6, 8, 10, 12, 20, 25, 50)
DENSITY = (400, 500, 700, 780, 800, 900, 1000, 1030, 11300, 7800)
FORCE = (10, 20, 25, 30, 40, 50, 60, 80, 100, 120, 200)
ACCEL = (1, 2, 3, 4, 5, 6, 8, 10)
AREA = (0.5, 1, 2, 2.5, 4, 5, 10, 20)
PRESSURE = (1000, 2000, 2500, 4000, 5000, 10000, 20000)
POWER = (100, 200, 250, 400, 500, 600, 800, 1000, 2000)

FAMILIES = (
    FormulaFamily(
        code="fizika-01", title="Tekis harakat tezligi", topic="tezlik",
        formula="s/t", answer_label="tezlik", answer_unit="m/s",
        question="Avtomobil {s} yo'lni {t} da bosib o'tdi. Uning tezligi qanday?",
        symbols=(SymbolSpec("s", "yo'l", "m", DISTANCE), SymbolSpec("t", "vaqt", "s", TIME)),
        grade=7, competence="mexanika.tezlik", wrong=("s*t", "t/s"),
        keywords=("tezlik", "tekis harakat"),
    ),
    FormulaFamily(
        code="fizika-02", title="Bosib o'tilgan yo'l", topic="tezlik",
        formula="v*t", answer_label="yo'l", answer_unit="m",
        question="Jism {v} tezlik bilan {t} davomida tekis harakatlandi. Qancha yo'l bosadi?",
        symbols=(SymbolSpec("v", "tezlik", "m/s", SPEED), SymbolSpec("t", "vaqt", "s", TIME)),
        grade=7, competence="mexanika.tezlik", wrong=("v/t", "t/v"),
        keywords=("tezlik", "bosib o'tilgan yo'l"),
    ),
    FormulaFamily(
        code="fizika-03", title="Harakat vaqti", topic="tezlik",
        formula="s/v", answer_label="vaqt", answer_unit="s",
        question="Poyezd {s} masofani {v} tezlik bilan bosib o'tadi. Bu qancha vaqt oladi?",
        symbols=(SymbolSpec("s", "masofa", "m", DISTANCE), SymbolSpec("v", "tezlik", "m/s", SPEED)),
        grade=7, competence="mexanika.tezlik", wrong=("s*v", "v/s"),
        keywords=("tezlik", "harakat vaqti"),
    ),
    FormulaFamily(
        code="fizika-04", title="Modda zichligi", topic="zichlik",
        formula="m/V", answer_label="zichlik", answer_unit="kg/m³",
        question="Hajmi {V} bo'lgan jismning massasi {m}. Moddaning zichligi qanday?",
        symbols=(SymbolSpec("m", "massa", "kg", MASS), SymbolSpec("V", "hajm", "m³", VOLUME)),
        grade=7, competence="modda.zichlik", wrong=("m*V", "V/m"),
        keywords=("zichlik",),
    ),
    FormulaFamily(
        code="fizika-05", title="Jism massasi", topic="zichlik",
        formula="rho*V", answer_label="massa", answer_unit="kg",
        question="Zichligi {rho} bo'lgan moddadan {V} hajmli jism tayyorlandi. Massasi qancha?",
        symbols=(SymbolSpec("rho", "zichlik", "kg/m³", DENSITY),
                 SymbolSpec("V", "hajm", "m³", VOLUME)),
        grade=7, competence="modda.zichlik", wrong=("rho/V", "V/rho"),
        keywords=("zichlik", "massa"),
    ),
    FormulaFamily(
        code="fizika-06", title="Jism hajmi", topic="zichlik",
        formula="m/rho", answer_label="hajm", answer_unit="m³",
        question="Massasi {m}, zichligi {rho} bo'lgan jismning hajmi qancha?",
        symbols=(SymbolSpec("m", "massa", "kg", MASS),
                 SymbolSpec("rho", "zichlik", "kg/m³", DENSITY)),
        grade=7, competence="modda.zichlik", wrong=("m*rho", "rho/m"),
        keywords=("zichlik", "hajm"),
    ),
    FormulaFamily(
        code="fizika-07", title="Nyuton II qonuni", topic="kuch",
        formula="m*a", answer_label="kuch", answer_unit="N",
        question="Massasi {m} jism {a} tezlanish bilan harakatlanmoqda. Unga ta'sir etuvchi kuch qanday?",
        symbols=(SymbolSpec("m", "massa", "kg", MASS), SymbolSpec("a", "tezlanish", "m/s²", ACCEL)),
        grade=7, competence="mexanika.kuch", wrong=("m/a", "a/m"),
        keywords=("kuch", "Nyuton"),
    ),
    FormulaFamily(
        code="fizika-08", title="Tezlanish", topic="kuch",
        formula="F/m", answer_label="tezlanish", answer_unit="m/s²",
        question="{m} massali jismga {F} kuch ta'sir etmoqda. Tezlanish qanday?",
        symbols=(SymbolSpec("F", "kuch", "N", FORCE), SymbolSpec("m", "massa", "kg", MASS)),
        grade=8, competence="mexanika.kuch", wrong=("F*m", "m/F"),
        keywords=("kuch", "tezlanish"),
    ),
    FormulaFamily(
        code="fizika-09", title="Jism massasi (kuch bo'yicha)", topic="kuch",
        formula="F/a", answer_label="massa", answer_unit="kg",
        question="{F} kuch jismga {a} tezlanish bermoqda. Jismning massasi qancha?",
        symbols=(SymbolSpec("F", "kuch", "N", FORCE),
                 SymbolSpec("a", "tezlanish", "m/s²", ACCEL)),
        grade=8, competence="mexanika.kuch", wrong=("F*a", "a/F"),
        keywords=("kuch", "massa"),
    ),
    FormulaFamily(
        code="fizika-10", title="Qattiq jism bosimi", topic="bosim",
        formula="F/S", answer_label="bosim", answer_unit="Pa",
        question="{F} kuch {S} yuzaga tik ta'sir etmoqda. Hosil bo'lgan bosim qancha?",
        symbols=(SymbolSpec("F", "kuch", "N", FORCE), SymbolSpec("S", "yuza", "m²", AREA)),
        grade=7, competence="mexanika.bosim", wrong=("F*S", "S/F"),
        keywords=("bosim",),
    ),
    FormulaFamily(
        code="fizika-11", title="Bosim kuchi", topic="bosim",
        formula="p*S", answer_label="kuch", answer_unit="N",
        question="Yuzasi {S} bo'lgan sirtga {p} bosim berilmoqda. Bosim kuchi qancha?",
        symbols=(SymbolSpec("p", "bosim", "Pa", PRESSURE), SymbolSpec("S", "yuza", "m²", AREA)),
        grade=7, competence="mexanika.bosim", wrong=("p/S", "S/p"),
        keywords=("bosim", "bosim kuchi"),
    ),
    FormulaFamily(
        code="fizika-12", title="Tayanch yuzasi", topic="bosim",
        formula="F/p", answer_label="yuza", answer_unit="m²",
        question="{F} kuch {p} bosim hosil qiladi. Tayanch yuzasi qancha?",
        symbols=(SymbolSpec("F", "kuch", "N", FORCE), SymbolSpec("p", "bosim", "Pa", PRESSURE)),
        grade=7, competence="mexanika.bosim", wrong=("F*p", "p/F"),
        keywords=("bosim", "yuza"),
    ),
    FormulaFamily(
        code="fizika-13", title="Mexanik ish", topic="ish",
        formula="F*s", answer_label="ish", answer_unit="J",
        question="{F} kuch ta'sirida jism {s} ga ko'chdi. Bajarilgan ish qancha?",
        symbols=(SymbolSpec("F", "kuch", "N", FORCE), SymbolSpec("s", "ko'chish", "m", DISTANCE)),
        grade=7, competence="mexanika.ish", wrong=("F/s", "s/F"),
        keywords=("ish", "mexanik ish"),
    ),
    FormulaFamily(
        code="fizika-14", title="Quvvat", topic="quvvat",
        formula="A/t", answer_label="quvvat", answer_unit="W",
        question="{t} davomida {A} ish bajarildi. Quvvat qancha?",
        symbols=(SymbolSpec("A", "ish", "J", (100, 200, 300, 500, 600, 800, 1000, 1200, 2000)),
                 SymbolSpec("t", "vaqt", "s", TIME)),
        grade=7, competence="mexanika.quvvat", wrong=("A*t", "t/A"),
        keywords=("quvvat",),
    ),
    FormulaFamily(
        code="fizika-15", title="Bajarilgan ish (quvvat bo'yicha)", topic="quvvat",
        formula="N*t", answer_label="ish", answer_unit="J",
        question="Quvvati {N} bo'lgan qurilma {t} ishladi. Qancha ish bajaradi?",
        symbols=(SymbolSpec("N", "quvvat", "W", POWER), SymbolSpec("t", "vaqt", "s", TIME)),
        grade=7, competence="mexanika.quvvat", wrong=("N/t", "t/N"),
        keywords=("quvvat", "ish"),
    ),
    FormulaFamily(
        code="fizika-16", title="Suyuqlik ustuni bosimi", topic="bosim",
        formula="rho*10*h", answer_label="bosim", answer_unit="Pa",
        question="Zichligi {rho} bo'lgan suyuqlik ustunining balandligi {h}. Idish tubidagi bosim qancha? (g = 10 m/s²)",
        symbols=(SymbolSpec("rho", "zichlik", "kg/m³", (700, 800, 900, 1000, 1030, 13600)),
                 SymbolSpec("h", "balandlik", "m", (1, 2, 3, 4, 5, 6, 8, 10))),
        grade=7, competence="gidrostatika.bosim", wrong=("rho*h", "rho*10/h"),
        keywords=("suyuqlik", "bosim", "gidrostatik"),
    ),
    FormulaFamily(
        code="fizika-17", title="Arximed kuchi", topic="Arximed",
        formula="rho*10*V", answer_label="kuch", answer_unit="N",
        question="Hajmi {V} bo'lgan jism zichligi {rho} bo'lgan suyuqlikka to'liq botirildi. Arximed kuchi qancha? (g = 10 m/s²)",
        symbols=(SymbolSpec("rho", "suyuqlik zichligi", "kg/m³", (700, 800, 900, 1000, 1030)),
                 SymbolSpec("V", "hajm", "m³", VOLUME)),
        grade=7, competence="gidrostatika.arximed", wrong=("rho*V", "10*V"),
        keywords=("Arximed", "botirilgan"),
    ),
    FormulaFamily(
        code="fizika-18", title="Kinetik energiya", topic="energiya",
        formula="m*v**2/2", answer_label="energiya", answer_unit="J",
        question="Massasi {m} jism {v} tezlik bilan harakatlanmoqda. Kinetik energiyasi qancha?",
        symbols=(SymbolSpec("m", "massa", "kg", MASS), SymbolSpec("v", "tezlik", "m/s", SPEED)),
        grade=8, competence="energiya.kinetik", wrong=("m*v/2", "m*v**2"),
        keywords=("kinetik energiya", "energiya"),
    ),
    FormulaFamily(
        code="fizika-19", title="Potensial energiya", topic="energiya",
        formula="m*10*h", answer_label="energiya", answer_unit="J",
        question="Massasi {m} jism {h} balandlikka ko'tarildi. Potensial energiyasi qancha? (g = 10 m/s²)",
        symbols=(SymbolSpec("m", "massa", "kg", MASS),
                 SymbolSpec("h", "balandlik", "m", (1, 2, 3, 4, 5, 6, 8, 10, 12))),
        grade=8, competence="energiya.potensial", wrong=("m*h", "m*10/h"),
        keywords=("potensial energiya", "energiya"),
    ),
    FormulaFamily(
        code="fizika-20", title="Isitish uchun issiqlik miqdori", topic="issiqlik",
        formula="c*m*dt", answer_label="issiqlik miqdori", answer_unit="J",
        question="Massasi {m} jismni {dt} ga isitish uchun qancha issiqlik kerak? Moddaning solishtirma issiqlik sig'imi {c}.",
        symbols=(SymbolSpec("c", "issiqlik sig'imi", "J/(kg·°C)", (400, 420, 500, 880, 900, 130, 2100)),
                 SymbolSpec("m", "massa", "kg", (1, 2, 3, 4, 5, 6, 10)),
                 SymbolSpec("dt", "harorat o'zgarishi", "°C", (10, 20, 30, 40, 50, 60))),
        grade=8, competence="issiqlik.issiqlik miqdori", wrong=("c*m/dt", "c*dt/m", "c*m*dt/2"),
        keywords=("issiqlik miqdori", "solishtirma issiqlik"),
    ),
)

register_families(SUBJECT, FAMILIES)

# Curriculum-pinned grade-7 mechanics families (fizika-7-01 .. fizika-7-09) are
# imported the same way the grade-5 mathematics families are.
from itemgen.subjects import fizika_7sinf  # noqa: E402,F401

# Exam-style families (Om qonuni, izotermik, Lorens, fotoeffekt, ...) built from
# the real 30-question variant, grades 8-11.
from itemgen.subjects import fizika_imtihon  # noqa: E402,F401
