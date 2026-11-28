"""Grade 7 physics: curriculum-pinned families for the mechanics topics.

Same contract as `matematika_5sinf`: each family is welded to exactly one real
topic of `7-sinf_Fizika` (`TopicPin`), every item carries a verbatim sentence of
that topic, and the answer is recomputed from the printed numbers alone.

Covered topics:

    fizika-7-01  To'g'ri chiziqli tekis harakat tezligi          v = s/t
    fizika-7-02  Tekis o'zgaruvchan harakatda tezlanish          a = (v - v0)/t
    fizika-7-03  Jismlarning erkin tushishi                      h = 5t^2, v = 10t
    fizika-7-04  Og'irlik kuchi                                  F = 10m
    fizika-7-05  Mexanik ish                                     A = F s
    fizika-7-06  Quvvat                                          N = A/t
    fizika-7-07  Kinetik energiya                                E = m v^2/2
    fizika-7-08  Potensial energiya                              E = 10 m h
    fizika-7-09  Foydali ish koeffitsiyenti                      eta = A_f/A_t * 100

The school constant g = 10 m/s^2 is written as a number in every formula: the
independent text resolver only sees the printed numbers, so a symbolic `g` would
make it unsolvable. Derived inputs are computed, never drawn, so every answer is
a whole number and both solvers agree.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.curriculum import (  # noqa: E402
    Case, CurriculumFamily, Symbol, TopicPin, register_families,
)

SUBJECT = "fizika"
BOOK = "7-sinf_Fizika"
MASS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 16, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 100)
SPEED = (2, 3, 4, 5, 6, 8, 10, 12, 15, 20)
TIME = (2, 3, 4, 5, 6, 8, 10, 12, 15, 20)
FALL_TIME = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15)

FAMILIES = (
    CurriculumFamily(
        code="fizika-7-01",
        title="To'g'ri chiziqli tekis harakat tezligi",
        pin=TopicPin(book=BOOK, title_re=r"^To.g.ri chiziqli tekis harakat tezligi$", grade=7,
                     directions=("CALCULATION",), keywords=("tezlik",)),
        symbols=(
            Symbol("v", "tezlik", "m/s", SPEED),
            Symbol("t", "vaqt", "s", TIME),
            Symbol("s", "yo'l", "m", ()),
        ),
        cases=(
            Case(code="tezlik", marker="tezligini toping", target="v", formula="s/t",
                 inputs=("s", "t"), derived=(("s", "v*t"),),
                 question="Jism {s} yo'lni {t} vaqt ichida bosib o'tdi. Uning tezligini toping.",
                 label="tezlik", unit="m/s",
                 wrong=("s*t", "s+t", "s-t", "2*s/t", "s/t/2")),
            Case(code="yo'l", marker="qancha yo'l", target="s", formula="v*t",
                 inputs=("v", "t"),
                 question="Tezligi {v} bo'lgan jism {t} vaqt ichida qancha yo'l bosib o'tadi?",
                 label="yo'l", unit="m",
                 wrong=("v+t", "v*t+v", "v*t+t", "2*v*t", "v*t/2")),
            Case(code="vaqt", marker="qancha vaqt", target="t", formula="s/v",
                 inputs=("s", "v"), derived=(("s", "v*t"),),
                 question="Jism {s} yo'lni {v} tezlik bilan bosib o'tdi. Bu qancha vaqt oldi?",
                 label="vaqt", unit="s",
                 wrong=("s*v", "s+v", "s-v", "2*s/v", "s/v/2")),
        ),
        competence="fizika.kinematika",
    ),
    CurriculumFamily(
        code="fizika-7-02",
        title="Tekis o'zgaruvchan harakatda tezlanish",
        pin=TopicPin(book=BOOK, title_re=r"^Tekis o.zgaruvchan harakatda tezlanish$", grade=7,
                     directions=("CALCULATION",), keywords=("tezlanish",)),
        symbols=(
            Symbol("v0", "boshlang'ich tezlik", "m/s", (1, 2, 3, 4, 5, 6, 8, 10)),
            Symbol("a", "tezlanish", "m/s²", (1, 2, 3, 4, 5)),
            Symbol("t", "vaqt", "s", TIME),
            Symbol("v", "oxirgi tezlik", "m/s", ()),
        ),
        cases=(
            Case(code="tezlanish", marker="tezlanishini toping", target="a",
                 formula="(v-v0)/t", inputs=("v0", "v", "t"),
                 derived=(("v", "v0+a*t"),),
                 question=("Jismning boshlang'ich tezligi {v0}, oxirgi tezligi {v}, "
                           "harakat vaqti {t}. Jismning tezlanishini toping."),
                 label="tezlanish", unit="m/s²",
                 wrong=("(v+v0)/t", "v-v0", "(v-v0)*t", "v/t", "v0/t",
                        "(v-v0)/2")),
            Case(code="oxirgi", marker="oxirgi tezligini toping", target="v",
                 formula="v0+a*t", inputs=("v0", "a", "t"),
                 question=("Jismning boshlang'ich tezligi {v0}, tezlanishi {a}, "
                           "harakat vaqti {t}. Uning oxirgi tezligini toping."),
                 label="oxirgi tezlik", unit="m/s",
                 wrong=("a*t", "v0+a+t", "v0*t", "a+t", "v0-a", "v0+a")),
        ),
        competence="fizika.kinematika",
    ),
    CurriculumFamily(
        code="fizika-7-03",
        title="Jismlarning erkin tushishi",
        pin=TopicPin(book=BOOK, title_re=r"^Jismlarning erkin tushishi$", grade=7,
                     directions=("CALCULATION",), keywords=("erkin tushish", "tezlanish")),
        symbols=(
            Symbol("t", "vaqt", "s", FALL_TIME),
            Symbol("h", "balandlik", "m", ()),
            Symbol("v", "tezlik", "m/s", ()),
        ),
        cases=(
            Case(code="vaqt", marker="qancha vaqt", target="t", formula="sqrt(h/5)",
                 inputs=("h",), derived=(("h", "5*t**2"),),
                 question=("Jism {h} balandlikdan erkin tusha boshladi. "
                           "U qancha vaqtda yerga yetib keladi?"),
                 label="vaqt", unit="s",
                 wrong=("h/5", "h/10", "h", "2*h", "5*h")),
            Case(code="tezlik", marker="tezligi qanday", target="v", formula="10*t",
                 inputs=("t",),
                 question=("Jism {t} vaqt davomida erkin tushdi. "
                           "Yerga yetib kelganda tezligi qanday bo'ladi?"),
                 label="tezlik", unit="m/s",
                 wrong=("10+t", "20*t", "5*t", "t", "10*t+t")),
            Case(code="balandlik", marker="qancha balandlik", target="h",
                 formula="5*t**2", inputs=("t",),
                 question="Jism {t} vaqt davomida erkin tushdi. U qancha balandlikdan tushgan?",
                 label="balandlik", unit="m",
                 wrong=("10*t", "5*t", "10*t**2", "t**2", "15*t")),
        ),
        competence="fizika.kinematika",
    ),
    CurriculumFamily(
        code="fizika-7-04",
        title="Og'irlik kuchi",
        pin=TopicPin(book=BOOK, title_re=r"^Og.irlik kuchi$", grade=7,
                     directions=("CALCULATION",), keywords=("og'irlik", "massa")),
        symbols=(
            Symbol("m", "massa", "kg", MASS),
            Symbol("F", "og'irlik kuchi", "N", ()),
        ),
        cases=(
            Case(code="kuch", marker="og'irlik kuchini toping", target="F", formula="10*m",
                 inputs=("m",),
                 question="Massasi {m} bo'lgan jismga ta'sir etuvchi og'irlik kuchini toping.",
                 label="kuch", unit="N",
                 wrong=("m/10", "m+10", "20*m", "5*m", "m")),
            Case(code="massa", marker="massasini toping", target="m", formula="F/10",
                 inputs=("F",), derived=(("F", "10*m"),),
                 question="Og'irlik kuchi {F} bo'lgan jismning massasini toping.",
                 label="massa", unit="kg",
                 wrong=("10*F", "F+10", "F/2", "F-10", "2*F")),
        ),
        competence="fizika.dinamika",
    ),
    CurriculumFamily(
        code="fizika-7-05",
        title="Mexanik ish",
        pin=TopicPin(book=BOOK, title_re=r"^Mexanik ish$", grade=7,
                     directions=("CALCULATION",), keywords=("ish", "kuch")),
        symbols=(
            Symbol("F", "kuch", "N", (5, 10, 20, 25, 30, 40, 50, 60, 80, 100)),
            Symbol("s", "yo'l", "m", (2, 3, 4, 5, 6, 8, 10, 12, 15, 20)),
            Symbol("A", "ish", "J", ()),
        ),
        cases=(
            Case(code="ish", marker="qancha ish", target="A", formula="F*s",
                 inputs=("F", "s"),
                 question=("Jismga {F} kuch ta'sir etib, u {s} yo'lni bosib o'tdi. "
                           "Bunda qancha ish bajarilgan?"),
                 label="ish", unit="J",
                 wrong=("F+s", "F*s/2", "2*F*s", "F-s", "F*s+F")),
            Case(code="kuch", marker="kuch qanday", target="F", formula="A/s",
                 inputs=("A", "s"), derived=(("A", "F*s"),),
                 question=("Bajarilgan ish {A}, bosib o'tilgan yo'l {s}. "
                           "Ta'sir etgan kuch qanday bo'lgan?"),
                 label="kuch", unit="N",
                 wrong=("A*s", "A+s", "A/s/2", "A-s", "2*A/s")),
            Case(code="yo'l", marker="qancha yo'l", target="s", formula="A/F",
                 inputs=("A", "F"), derived=(("A", "F*s"),),
                 question=("Bajarilgan ish {A}, ta'sir etgan kuch {F}. "
                           "Jism qancha yo'l bosib o'tgan?"),
                 label="yo'l", unit="m",
                 wrong=("A*F", "A+F", "A/F/2", "A-F", "2*A/F")),
        ),
        competence="fizika.energiya",
    ),
    CurriculumFamily(
        code="fizika-7-06",
        title="Quvvat",
        pin=TopicPin(book=BOOK, title_re=r"^Quvvat$", grade=7,
                     directions=("CALCULATION",), keywords=("quvvat", "vaqt")),
        symbols=(
            Symbol("N", "quvvat", "W", (10, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200)),
            Symbol("t", "vaqt", "s", TIME),
            Symbol("A", "ish", "J", ()),
        ),
        cases=(
            Case(code="quvvat", marker="quvvatini toping", target="N", formula="A/t",
                 inputs=("A", "t"), derived=(("A", "N*t"),),
                 question="Bajarilgan ish {A}, sarflangan vaqt {t}. Qurilmaning quvvatini toping.",
                 label="quvvat", unit="W",
                 wrong=("A*t", "A+t", "2*A/t", "A-t", "A/t/2")),
            Case(code="ish", marker="qancha ish", target="A", formula="N*t",
                 inputs=("N", "t"),
                 question=("Quvvati {N} bo'lgan qurilma {t} vaqt ichida "
                           "qancha ish bajaradi?"),
                 label="ish", unit="J",
                 wrong=("N/t", "N+t", "2*N*t", "N*t/2", "N-t")),
            Case(code="vaqt", marker="qancha vaqt", target="t", formula="A/N",
                 inputs=("A", "N"), derived=(("A", "N*t"),),
                 question=("Bajarilgan ish {A}. Quvvati {N} bo'lgan qurilma uni "
                           "qancha vaqtda bajaradi?"),
                 label="vaqt", unit="s",
                 wrong=("A*N", "A+N", "A/N/2", "A-N", "2*A/N")),
        ),
        competence="fizika.energiya",
    ),
    CurriculumFamily(
        code="fizika-7-07",
        title="Kinetik energiya",
        pin=TopicPin(book=BOOK, title_re=r"^Kinetik energiya$", grade=7,
                     directions=("CALCULATION",), keywords=("kinetik", "tezlik")),
        symbols=(
            Symbol("m", "massa", "kg", (2, 4, 6, 8, 10, 12, 20, 40, 50)),
            Symbol("v", "tezlik", "m/s", SPEED),
            Symbol("E", "kinetik energiya", "J", ()),
        ),
        cases=(
            Case(code="energiya", marker="kinetik energiyasini toping", target="E",
                 formula="m*v**2/2", inputs=("m", "v"),
                 question=("Massasi {m} bo'lgan jism {v} tezlik bilan harakatlanmoqda. "
                           "Uning kinetik energiyasini toping."),
                 label="energiya", unit="J",
                 wrong=("m*v**2", "m*v/2", "m*v", "2*m*v**2", "m*v**2/4")),
            Case(code="tezlik", marker="tezligi qanday", target="v", formula="sqrt(2*E/m)",
                 inputs=("E", "m"), derived=(("E", "m*v**2/2"),),
                 question=("Kinetik energiyasi {E} bo'lgan jismning massasi {m}. "
                           "Uning tezligi qanday?"),
                 label="tezlik", unit="m/s",
                 wrong=("2*E/m", "E/m", "E*m", "E/2", "2*E")),
            Case(code="massa", marker="massasini toping", target="m", formula="2*E/v**2",
                 inputs=("E", "v"), derived=(("E", "m*v**2/2"),),
                 question=("Kinetik energiyasi {E} bo'lgan jism {v} tezlik bilan "
                           "harakatlanmoqda. Uning massasini toping."),
                 label="massa", unit="kg",
                 wrong=("E/v**2", "2*E/v", "E*v**2", "E/v", "2*E*v", "4*E/v**2")),
        ),
        competence="fizika.energiya",
    ),
    CurriculumFamily(
        code="fizika-7-08",
        title="Potensial energiya",
        pin=TopicPin(book=BOOK, title_re=r"^Potensial energiya$", grade=7,
                     directions=("CALCULATION",), keywords=("potensial", "balandlik")),
        symbols=(
            Symbol("m", "massa", "kg", (1, 2, 4, 5, 10, 20, 25, 50)),
            Symbol("h", "balandlik", "m", (2, 3, 4, 5, 6, 8, 10, 12, 15, 20)),
            Symbol("E", "potensial energiya", "J", ()),
        ),
        cases=(
            Case(code="energiya", marker="potensial energiyasini toping", target="E",
                 formula="10*m*h", inputs=("m", "h"),
                 question=("Massasi {m} bo'lgan jism {h} balandlikda turibdi. "
                           "Uning potensial energiyasini toping."),
                 label="energiya", unit="J",
                 wrong=("10*m/h", "10*(m+h)", "20*m*h", "5*m*h", "m+h")),
            Case(code="balandlik", marker="qanday balandlik", target="h",
                 formula="E/(10*m)", inputs=("E", "m"), derived=(("E", "10*m*h"),),
                 question=("Potensial energiyasi {E} bo'lgan jismning massasi {m}. "
                           "U qanday balandlikda turibdi?"),
                 label="balandlik", unit="m",
                 wrong=("E*m/10", "E/m", "E/(20*m)", "E-m", "2*E/(10*m)")),
            Case(code="massa", marker="massasini toping", target="m", formula="E/(10*h)",
                 inputs=("E", "h"), derived=(("E", "10*m*h"),),
                 question=("Potensial energiyasi {E} bo'lgan jism {h} balandlikda turibdi. "
                           "Uning massasini toping."),
                 label="massa", unit="kg",
                 wrong=("E*h/10", "E/h", "E/(20*h)", "E-h", "2*E/(10*h)")),
        ),
        competence="fizika.energiya",
    ),
    CurriculumFamily(
        code="fizika-7-09",
        title="Foydali ish koeffitsiyenti",
        pin=TopicPin(book=BOOK,
                     title_re=r"^Tabiatda energiyaning saqlanishi. Foydali ish koeffitsiyenti$",
                     grade=7, directions=("CALCULATION",),
                     keywords=("foydali ish", "foiz")),
        symbols=(
            Symbol("n", "foydali ish koeffitsiyenti", "%",
                   (10, 15, 20, 25, 30, 40, 50, 60, 75, 80), factors=(1,)),
            Symbol("At", "to'la ish", "J",
                   (20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 240, 300)),
            Symbol("Af", "foydali ish", "J", ()),
        ),
        cases=(
            Case(code="fik", marker="koeffitsiyentini toping", target="n",
                 formula="Af*100/At", inputs=("Af", "At"), derived=(("Af", "At*n/100"),),
                 question=("Bajarilgan foydali ish {Af}, to'la ish {At}. "
                           "Foydali ish koeffitsiyentini toping."),
                 label="foydali ish koeffitsiyenti", unit="%",
                 wrong=("At*100/Af", "(At-Af)*100/At", "At-Af", "(Af*100/At)+10",
                        "100-Af*100/At", "(Af*100/At)+25", "(Af*100/At)*2")),
            Case(code="foydali", marker="foydali ish qancha", target="Af",
                 formula="At*n/100", inputs=("At", "n"),
                 question=("To'la ish {At}, foydali ish koeffitsiyenti {n}. "
                           "Bunda foydali ish qancha bo'lgan?"),
                 label="foydali ish", unit="J",
                 wrong=("At*n", "At*100/n", "At*(100-n)/100", "At-n", "At+n")),
            Case(code="tola", marker="to'la ish qancha", target="At",
                 formula="Af*100/n", inputs=("Af", "n"), derived=(("Af", "At*n/100"),),
                 question=("Foydali ish {Af}, foydali ish koeffitsiyenti {n}. "
                           "Bunda to'la ish qancha bo'lgan?"),
                 label="to'la ish", unit="J",
                 wrong=("Af*n/100", "Af*n", "Af+100", "Af-n", "Af*100")),
        ),
        competence="fizika.energiya",
    ),
)

register_families(SUBJECT, FAMILIES)
