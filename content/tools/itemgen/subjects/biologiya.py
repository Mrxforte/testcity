"""Biology: 20 formula families (cell division, DNA, genetics, energy flow)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.formula import FormulaFamily, SymbolSpec, register_families  # noqa: E402

SUBJECT = "biologiya"

DIVISIONS = (2, 3, 4, 5, 6, 7, 8, 10, 12)
CELLS = (2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)
NUCLEOTIDES = (60, 90, 120, 150, 180, 240, 300, 360, 600, 900, 1200)
AMINO_ACIDS = (20, 30, 50, 60, 80, 100, 120, 200, 300, 400)
PROGENY = (100, 200, 300, 400, 800, 1000, 1200, 1600, 3200)
REKOMBINANT = (5, 10, 15, 20, 25, 30, 40, 50)
POPULATION = (100, 200, 500, 1000, 2000, 5000, 10000)
PERCENT = (2, 5, 10, 15, 20, 25, 30, 40)

FAMILIES = (
    FormulaFamily(
        code="biologiya-01", title="Mitoz natijasida hujayralar soni", topic="hujayra",
        formula="2**n", answer_label="hujayralar soni", answer_unit="ta",
        question="Bitta hujayra {n} mitoz bo'lindi. Nechta hujayra hosil bo'ladi?",
        symbols=(SymbolSpec("n", "bo'linishlar soni", "marta", DIVISIONS, factors=(1, 1)),),
        grade=9, competence="hujayra.mitoz", wrong=("2*n", "n**2"),
        phrasings=("{n} bo'lingan hujayradan nechta hujayra paydo bo'ladi?",
                   "Mitoz {n} takrorlansa, hujayralar soni qancha bo'ladi?"),
        keywords=("hujayra", "mitoz"),
    ),
    FormulaFamily(
        code="biologiya-02", title="Hujayra soni (boshlang'ich sondan)", topic="hujayra",
        formula="N0*2**n", answer_label="hujayralar soni", answer_unit="ta",
        question="{N0} hujayra {n} mitoz bo'lindi. Hosil bo'lgan hujayralar soni qancha?",
        symbols=(SymbolSpec("N0", "boshlang'ich hujayralar", "ta", (2, 3, 4, 5, 6, 8, 10),
                            factors=(1, 1)),
                 SymbolSpec("n", "bo'linishlar soni", "marta", (2, 3, 4, 5), factors=(1, 1))),
        grade=9, competence="hujayra.mitoz", wrong=("N0*2*n", "N0+n"),
        keywords=("hujayra", "mitoz"),
    ),
    FormulaFamily(
        code="biologiya-03", title="DNK molekulasining uzunligi", topic="DNK",
        formula="n*0.34", answer_label="uzunlik", answer_unit="nm",
        question="DNK molekulasida {n} nukleotid bor. Uning uzunligi qancha? (1 nukleotid = 0,34 nm)",
        symbols=(SymbolSpec("n", "nukleotidlar soni", "ta", NUCLEOTIDES, boost_limit=10 ** 6),),
        grade=10, competence="dNK.uzunlik", wrong=("n/0.34", "n*3.4"),
        phrasings=("{n} nukleotiddan iborat DNK qancha uzunlikka ega?",),
        keywords=("DNK",),
    ),
    FormulaFamily(
        code="biologiya-04", title="Nukleotidlar soni (uzunlikdan)", topic="DNK",
        formula="L/0.34", answer_label="nukleotidlar soni", answer_unit="ta",
        question="DNK molekulasining uzunligi {L}. Unda nechta nukleotid bor? (1 nukleotid = 0,34 nm)",
        symbols=(SymbolSpec("L", "uzunlik", "nm", (20.4, 34, 51, 68, 102, 204, 340, 680),
                            boost_limit=10 ** 6),),
        grade=10, competence="dNK.uzunlik", wrong=("L*0.34", "L/3.4"),
        keywords=("DNK",),
    ),
    FormulaFamily(
        code="biologiya-05", title="Oqsil tarkibidagi aminokislotalar", topic="oqsil",
        formula="n/3", answer_label="aminokislotalar soni", answer_unit="ta",
        question="{n} nukleotidli gen oqsilni kodlaydi. Oqsil nechta aminokislotadan iborat?",
        symbols=(SymbolSpec("n", "nukleotidlar soni", "ta", NUCLEOTIDES, boost_limit=10 ** 6),),
        grade=10, competence="oqsil.kod", wrong=("n*3", "n/6"),
        phrasings=("Gen {n} nukleotiddan iborat bo'lsa, oqsil nechta aminokislotaga ega?",),
        keywords=("oqsil",),
    ),
    FormulaFamily(
        code="biologiya-06", title="Kodlovchi nukleotidlar soni", topic="oqsil",
        formula="aa*3", answer_label="nukleotidlar soni", answer_unit="ta",
        question="Oqsil {aa} aminokislotadan iborat. Uni kodlovchi nukleotidlar soni qancha?",
        symbols=(SymbolSpec("aa", "aminokislotalar soni", "ta", AMINO_ACIDS),),
        grade=10, competence="oqsil.kod", wrong=("aa/3", "aa*6"),
        keywords=("oqsil",),
    ),
    FormulaFamily(
        code="biologiya-07", title="Krossingover chastotasi", topic="krossingover",
        formula="r*100/t", answer_label="chastota", answer_unit="%",
        question="{t} nasldan {r} tasi rekombinant bo'ldi. Krossingover chastotasi necha foiz?",
        symbols=(SymbolSpec("r", "rekombinant nasl", "ta", (5, 10, 20, 25, 40, 50, 80, 120)),
                 SymbolSpec("t", "umumiy nasl", "ta", PROGENY, boost_limit=10 ** 6)),
        grade=11, competence="genetika.krossingover", wrong=("r*100/(t*2)", "t*100/r"),
        keywords=("krossingover",),
    ),
    FormulaFamily(
        code="biologiya-08", title="Rekombinant nasl soni", topic="krossingover",
        formula="p*t/100", answer_label="rekombinant nasl", answer_unit="ta",
        question="Krossingover chastotasi {p}, umumiy nasl {t}. Nechta rekombinant nasl kutiladi?",
        symbols=(SymbolSpec("p", "chastota", "%", PERCENT),
                 SymbolSpec("t", "umumiy nasl", "ta", PROGENY, boost_limit=10 ** 6)),
        grade=11, competence="genetika.krossingover", wrong=("p*t", "t*100/p"),
        keywords=("krossingover",),
    ),
    FormulaFamily(
        code="biologiya-09", title="Dominant fenotipli nasl (3:1)", topic="nasl",
        formula="t*3/4", answer_label="dominant nasl", answer_unit="ta",
        question="Geterozigotalar chatishuvidan {t} nasl olindi. Nechtasi dominant belgi bilan bo'ladi? (3:1)",
        symbols=(SymbolSpec("t", "umumiy nasl", "ta", PROGENY, boost_limit=10 ** 6),),
        grade=10, competence="genetika.mendel", wrong=("t/4", "t*3"),
        phrasings=("{t} naslning nechtasi dominant belgiga ega bo'ladi (3:1)?",),
        keywords=("nasl",),
    ),
    FormulaFamily(
        code="biologiya-10", title="Retsessiv fenotipli nasl (3:1)", topic="nasl",
        formula="t/4", answer_label="retsessiv nasl", answer_unit="ta",
        question="Geterozigotalar chatishuvidan {t} nasl olindi. Nechtasi retsessiv belgi bilan bo'ladi? (3:1)",
        symbols=(SymbolSpec("t", "umumiy nasl", "ta", PROGENY, boost_limit=10 ** 6),),
        grade=10, competence="genetika.mendel", wrong=("t*3/4", "t/2"),
        keywords=("nasl",),
    ),
    FormulaFamily(
        code="biologiya-11", title="Digeterozigota chatishuvi (9:3:3:1)", topic="gen",
        formula="t*9/16", answer_label="dominant nasl", answer_unit="ta",
        question="Ikki belgi bo'yicha geterozigotalar chatishuvidan {t} nasl olindi. Nechtasi ikkala belgi bo'yicha dominant bo'ladi? (9:3:3:1)",
        symbols=(SymbolSpec("t", "umumiy nasl", "ta", (160, 320, 480, 640, 960, 1600, 3200),
                            boost_limit=10 ** 6),),
        grade=11, competence="genetika.digibrid", wrong=("t*3/16", "t/4"),
        keywords=("gen",),
    ),
    FormulaFamily(
        code="biologiya-12", title="Energiyaning keyingi bo'g'inga o'tishi", topic="energiya",
        formula="E/10", answer_label="energiya", answer_unit="kJ",
        question="Oziq zanjirining bir bo'g'inida {E} energiya bor. Keyingi bo'g'inga qancha o'tadi? (10 % qoidasi)",
        symbols=(SymbolSpec("E", "energiya", "kJ", (1000, 2000, 4000, 5000, 10000, 20000, 40000, 50000),
                            factors=(1, 1, 2), boost_limit=10 ** 6),),
        grade=9, competence="ekologiya.energiya", wrong=("E*10", "E/100"),
        phrasings=("{E} energiyadan keyingi bo'g'in qancha oladi (10 %)?",),
        keywords=("energiya",),
    ),
    FormulaFamily(
        code="biologiya-13", title="Oziq zanjiridagi energiya (10 %)", topic="energiya",
        formula="E*10", answer_label="energiya", answer_unit="kJ",
        question="Keyingi bo'g'in {E} energiya oldi. Oldingi bo'g'inda qancha energiya bo'lgan? (10 % qoidasi)",
        symbols=(SymbolSpec("E", "energiya", "kJ", (100, 200, 400, 500, 1000, 2000, 4000),
                            factors=(1, 1, 2), boost_limit=10 ** 6),),
        grade=9, competence="ekologiya.energiya", wrong=("E/10", "E*100"),
        keywords=("energiya",),
    ),
    FormulaFamily(
        code="biologiya-14", title="Oqsil massasi", topic="oqsil",
        formula="aa*110", answer_label="massa", answer_unit="Da",
        question="Oqsil {aa} aminokislotadan iborat. Uning massasi qancha? (1 aminokislota = 110 Da)",
        symbols=(SymbolSpec("aa", "aminokislotalar soni", "ta", AMINO_ACIDS),),
        grade=10, competence="oqsil.massa", wrong=("aa/110", "aa*100"),
        keywords=("oqsil",),
    ),
    FormulaFamily(
        code="biologiya-15", title="Aminokislotalar soni (massadan)", topic="oqsil",
        formula="M/110", answer_label="aminokislotalar soni", answer_unit="ta",
        question="Oqsilning massasi {M}. Unda nechta aminokislota bor? (1 aminokislota = 110 Da)",
        symbols=(SymbolSpec("M", "massa", "Da", (1100, 2200, 3300, 4400, 5500, 6600, 11000, 22000)),
                 ),
        grade=10, competence="oqsil.massa", wrong=("M*110", "M/100"),
        keywords=("oqsil",),
    ),
    FormulaFamily(
        code="biologiya-16", title="Populyatsiyaning o'sishi", topic="populyatsiya",
        formula="N0*p/100", answer_label="o'sish", answer_unit="ta",
        question="Populyatsiya {N0}, yillik o'sish {p}. Bir yilda populyatsiya qanchaga ortadi?",
        symbols=(SymbolSpec("N0", "populyatsiya", "ta", POPULATION, boost_limit=10 ** 6),
                 SymbolSpec("p", "o'sish", "%", PERCENT)),
        grade=11, competence="populyatsiya.osish", wrong=("N0*100/p", "N0*p"),
        keywords=("populyatsiya",),
    ),
    FormulaFamily(
        code="biologiya-17", title="Populyatsiya soni (o'sishdan keyin)", topic="populyatsiya",
        formula="N0*(100+p)/100", answer_label="populyatsiya", answer_unit="ta",
        question="Populyatsiya {N0}, yillik o'sish {p}. Bir yildan keyin nechta bo'ladi?",
        symbols=(SymbolSpec("N0", "populyatsiya", "ta", POPULATION, boost_limit=10 ** 6),
                 SymbolSpec("p", "o'sish", "%", PERCENT)),
        grade=11, competence="populyatsiya.osish", wrong=("N0*p/100", "N0*(100-p)/100"),
        keywords=("populyatsiya",),
    ),
    FormulaFamily(
        code="biologiya-18", title="Fotosintezda ajraladigan kislorod", topic="fotosintez",
        formula="n*6", answer_label="kislorod", answer_unit="mol",
        question="Fotosintezda {n} glyukoza hosil bo'ldi. Necha mol kislorod ajralgan? (C₆H₁₂O₆ + 6O₂)",
        symbols=(SymbolSpec("n", "glyukoza", "mol", (1, 2, 3, 4, 5, 6, 8, 10)),),
        grade=10, competence="fotosintez.gaz", wrong=("n/6", "n*12"),
        keywords=("fotosintez",),
    ),
    FormulaFamily(
        code="biologiya-19", title="Fotosintez uchun glyukoza", topic="fotosintez",
        formula="O2/6", answer_label="glyukoza", answer_unit="mol",
        question="Fotosintez natijasida {O2} kislorod ajraldi. Necha mol glyukoza hosil bo'lgan?",
        symbols=(SymbolSpec("O2", "kislorod", "mol", (6, 12, 18, 24, 30, 36, 48, 60)),),
        grade=10, competence="fotosintez.gaz", wrong=("O2*6", "O2/12"),
        keywords=("fotosintez",),
    ),
    FormulaFamily(
        code="biologiya-20", title="Nafas chastotasi", topic="nafas",
        formula="N/t", answer_label="nafas chastotasi", answer_unit="marta/min",
        question="Odam {t} davomida {N} marta nafas oldi. Nafas chastotasi qancha?",
        symbols=(SymbolSpec("N", "nafaslar soni", "marta", (16, 18, 20, 24, 30, 36, 40, 48, 60)),
                 SymbolSpec("t", "vaqt", "minut", (2, 3, 4, 5, 6, 8, 10, 12))),
        grade=9, competence="nafas.chastota", wrong=("N*t", "t/N"),
        keywords=("nafas",),
    ),
)

register_families(SUBJECT, FAMILIES)
