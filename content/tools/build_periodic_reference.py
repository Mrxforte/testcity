"""Write the periodic-table reference used for chemistry entity resolution.

The textbooks mention ~73 of the 118 elements, and their element names arrive in
prose ("temir (Fe)", "Fe — temir"), so a curated reference table is what makes
symbol <-> name <-> atomic number questions reliable. Records carry
`source: "reference"`, meaning they are *not* quoted from a textbook page.

Usage (from testcity/):
  python content/tools/build_periodic_reference.py
Writes content/kimyo/reference/periodic_table.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "kimyo" / "reference" / "periodic_table.json"

NONMETALS = {"H", "C", "N", "O", "P", "S", "Se"}
METALLOIDS = {"B", "Si", "Ge", "As", "Sb", "Te"}
HALOGENS = {"F", "Cl", "Br", "I", "At", "Ts"}
NOBLE_GASES = {"He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"}

# symbol, English name, Uzbek name, period, group
TABLE = [
    ("H", "Hydrogen", "vodorod", 1, 1),
    ("He", "Helium", "geliy", 1, 18),
    ("Li", "Lithium", "litiy", 2, 1),
    ("Be", "Beryllium", "berilliy", 2, 2),
    ("B", "Boron", "bor", 2, 13),
    ("C", "Carbon", "uglerod", 2, 14),
    ("N", "Nitrogen", "azot", 2, 15),
    ("O", "Oxygen", "kislorod", 2, 16),
    ("F", "Fluorine", "ftor", 2, 17),
    ("Ne", "Neon", "neon", 2, 18),
    ("Na", "Sodium", "natriy", 3, 1),
    ("Mg", "Magnesium", "magniy", 3, 2),
    ("Al", "Aluminium", "alyuminiy", 3, 13),
    ("Si", "Silicon", "kremniy", 3, 14),
    ("P", "Phosphorus", "fosfor", 3, 15),
    ("S", "Sulfur", "oltingugurt", 3, 16),
    ("Cl", "Chlorine", "xlor", 3, 17),
    ("Ar", "Argon", "argon", 3, 18),
    ("K", "Potassium", "kaliy", 4, 1),
    ("Ca", "Calcium", "kaltsiy", 4, 2),
    ("Sc", "Scandium", "skandiy", 4, 3),
    ("Ti", "Titanium", "titan", 4, 4),
    ("V", "Vanadium", "vanadiy", 4, 5),
    ("Cr", "Chromium", "xrom", 4, 6),
    ("Mn", "Manganese", "marganets", 4, 7),
    ("Fe", "Iron", "temir", 4, 8),
    ("Co", "Cobalt", "kobalt", 4, 9),
    ("Ni", "Nickel", "nikel", 4, 10),
    ("Cu", "Copper", "mis", 4, 11),
    ("Zn", "Zinc", "rux", 4, 12),
    ("Ga", "Gallium", "galliy", 4, 13),
    ("Ge", "Germanium", "germaniy", 4, 14),
    ("As", "Arsenic", "mishyak", 4, 15),
    ("Se", "Selenium", "selen", 4, 16),
    ("Br", "Bromine", "brom", 4, 17),
    ("Kr", "Krypton", "kripton", 4, 18),
    ("Rb", "Rubidium", "rubidiy", 5, 1),
    ("Sr", "Strontium", "strontsiy", 5, 2),
    ("Y", "Yttrium", "ittriy", 5, 3),
    ("Zr", "Zirconium", "tsirkoniy", 5, 4),
    ("Nb", "Niobium", "niobiy", 5, 5),
    ("Mo", "Molybdenum", "molibden", 5, 6),
    ("Tc", "Technetium", "texnetsiy", 5, 7),
    ("Ru", "Ruthenium", "ruteniy", 5, 8),
    ("Rh", "Rhodium", "rodiy", 5, 9),
    ("Pd", "Palladium", "palladiy", 5, 10),
    ("Ag", "Silver", "kumush", 5, 11),
    ("Cd", "Cadmium", "kadmiy", 5, 12),
    ("In", "Indium", "indiy", 5, 13),
    ("Sn", "Tin", "qalay", 5, 14),
    ("Sb", "Antimony", "surma", 5, 15),
    ("Te", "Tellurium", "tellur", 5, 16),
    ("I", "Iodine", "yod", 5, 17),
    ("Xe", "Xenon", "ksenon", 5, 18),
    ("Cs", "Caesium", "seziy", 6, 1),
    ("Ba", "Barium", "bariy", 6, 2),
    ("La", "Lanthanum", "lantan", 6, 3),
    ("Ce", "Cerium", "seriy", 6, 3),
    ("Pr", "Praseodymium", "prazeodim", 6, 3),
    ("Nd", "Neodymium", "neodim", 6, 3),
    ("Pm", "Promethium", "prometiy", 6, 3),
    ("Sm", "Samarium", "samariy", 6, 3),
    ("Eu", "Europium", "yevropiy", 6, 3),
    ("Gd", "Gadolinium", "gadoliniy", 6, 3),
    ("Tb", "Terbium", "terbiy", 6, 3),
    ("Dy", "Dysprosium", "disproziy", 6, 3),
    ("Ho", "Holmium", "golmiy", 6, 3),
    ("Er", "Erbium", "erbiy", 6, 3),
    ("Tm", "Thulium", "tuliy", 6, 3),
    ("Yb", "Ytterbium", "iterbiy", 6, 3),
    ("Lu", "Lutetium", "lyutetsiy", 6, 3),
    ("Hf", "Hafnium", "gafniy", 6, 4),
    ("Ta", "Tantalum", "tantal", 6, 5),
    ("W", "Tungsten", "volfram", 6, 6),
    ("Re", "Rhenium", "reniy", 6, 7),
    ("Os", "Osmium", "osmiy", 6, 8),
    ("Ir", "Iridium", "iridiy", 6, 9),
    ("Pt", "Platinum", "platina", 6, 10),
    ("Au", "Gold", "oltin", 6, 11),
    ("Hg", "Mercury", "simob", 6, 12),
    ("Tl", "Thallium", "talliy", 6, 13),
    ("Pb", "Lead", "qo\u2018rg\u2018oshin", 6, 14),
    ("Bi", "Bismuth", "vismut", 6, 15),
    ("Po", "Polonium", "poloniy", 6, 16),
    ("At", "Astatine", "astat", 6, 17),
    ("Rn", "Radon", "radon", 6, 18),
    ("Fr", "Francium", "fransiy", 7, 1),
    ("Ra", "Radium", "radiy", 7, 2),
    ("Ac", "Actinium", "aktiniy", 7, 3),
    ("Th", "Thorium", "toriy", 7, 3),
    ("Pa", "Protactinium", "protaktiniy", 7, 3),
    ("U", "Uranium", "uran", 7, 3),
    ("Np", "Neptunium", "neptuniy", 7, 3),
    ("Pu", "Plutonium", "plutoniy", 7, 3),
    ("Am", "Americium", "ameritsiy", 7, 3),
    ("Cm", "Curium", "kyuriy", 7, 3),
    ("Bk", "Berkelium", "berkeliy", 7, 3),
    ("Cf", "Californium", "kaliforniy", 7, 3),
    ("Es", "Einsteinium", "eynshteyniy", 7, 3),
    ("Fm", "Fermium", "fermiy", 7, 3),
    ("Md", "Mendelevium", "mendeleviy", 7, 3),
    ("No", "Nobelium", "nobeliy", 7, 3),
    ("Lr", "Lawrencium", "lourensiy", 7, 3),
    ("Rf", "Rutherfordium", "rezerfordiy", 7, 4),
    ("Db", "Dubnium", "dubniy", 7, 5),
    ("Sg", "Seaborgium", "siborgiy", 7, 6),
    ("Bh", "Bohrium", "boriy", 7, 7),
    ("Hs", "Hassium", "hassiy", 7, 8),
    ("Mt", "Meitnerium", "meytneriy", 7, 9),
    ("Ds", "Darmstadtium", "darmshtadtiy", 7, 10),
    ("Rg", "Roentgenium", "rentgeniy", 7, 11),
    ("Cn", "Copernicium", "kopernitsiy", 7, 12),
    ("Nh", "Nihonium", "nihoniy", 7, 13),
    ("Fl", "Flerovium", "fleroviy", 7, 14),
    ("Mc", "Moscovium", "moskoviy", 7, 15),
    ("Lv", "Livermorium", "livermoriy", 7, 16),
    ("Ts", "Tennessine", "tennessin", 7, 17),
    ("Og", "Oganesson", "oganesson", 7, 18),
]


def category(symbol: str, period: int, atomic_number: int) -> str:
    if symbol in NOBLE_GASES:
        return "noble_gas"
    if symbol in HALOGENS:
        return "halogen"
    if symbol in NONMETALS:
        return "nonmetal"
    if symbol in METALLOIDS:
        return "metalloid"
    if 57 <= atomic_number <= 71:
        return "lanthanide"
    if 89 <= atomic_number <= 103:
        return "actinide"
    return "metal"


def build() -> dict:
    elements = []
    for index, (symbol, english, uzbek, period, group) in enumerate(TABLE, start=1):
        elements.append({
            "z": index,
            "symbol": symbol,
            "name_uz": uzbek,
            "name_en": english,
            "period": period,
            "group": group,
            "category": category(symbol, period, index),
        })
    return {
        "source": "reference",
        "note": "Mendeleyev davriy jadvali — darslikdan olinmagan, ma'lumotnoma ma'lumoti.",
        "count": len(elements),
        "elements": elements,
    }


def main() -> int:
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({data['count']} elements)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
