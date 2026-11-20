"""Extract structured chemistry records from a textbook text.

Input is the `<<<PAGE n>>>` text produced by `pdf_to_text.py --engine pymupdf`
(PyMuPDF keeps subscripts inline, which chemical formulas need) or by
`ocr_pdf_book.py` for scanned books.

Output: `<book>/facts/<kind>.json` for every record kind below.

    definition      term, definition            "… deyiladi"
    substance       name, formula               "H2SO4 — sulfat kislota"
    element         symbol, name                "Fe — temir"
    ion             formula, charge, name       "Na+ — natriy ioni"
    equation        reactants[], products[]     "2H2 + O2 = 2H2O"
    property        substance, property         "suv 100 °C da qaynaydi"
    compound_class  concept, items              "oksidlar, kislotalar, asoslar"
    key_term        term, topic_terms           "BKM elementlari. …"
    valency         element, value              "… valentlik …"
    law             name, statement
    scientist       name, statement
    apparatus       name, usage
    quantity        name, description, unit
    unit            name, symbol, equivalence
    constant        symbol, value, unit
    problem         number, statement, answer
    mcq             number, question, options[]
    task            task
    table           number, caption
    figure          number, caption
    lab_work        title
    experiment      description
    application     statement
    history         year, statement

Usage (from testcity/):
  python content/tools/extract_chemistry_facts.py --book 8-sinf_Kimyo
  python content/tools/extract_chemistry_facts.py --in <txt> --out-dir <facts dir> --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "kimyo"
REFERENCE_PATH = ROOT / "kimyo" / "reference" / "periodic_table.json"


def load_element_names() -> tuple[dict[str, str], dict[str, int]]:
    """symbol -> canonical Uzbek name and symbol -> atomic number."""
    if not REFERENCE_PATH.exists():
        return {}, {}
    data = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))
    names: dict[str, str] = {}
    numbers: dict[str, int] = {}
    for entry in data.get("elements", []):
        symbol, name, z = entry.get("symbol"), entry.get("name_uz"), entry.get("z")
        if symbol and name:
            names[symbol] = name
            numbers[symbol] = int(z)
    return names, numbers


ELEMENT_UZ, ELEMENT_Z = load_element_names()

ELEMENT_SYMBOLS = {
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si", "P",
    "S", "Cl", "Ar", "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu",
    "Zn", "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc",
    "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn", "Sb", "Te", "I", "Xe", "Cs", "Ba", "La",
    "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu",
    "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg", "Tl", "Pb", "Bi", "Po", "At",
    "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es",
    "Fm", "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn",
}

SCIENTISTS = (
    "Mendeleyev", "Lomonosov", "Lavuazye", "Avogadro", "Dalton", "Prust", "Bertolle",
    "Bertlo", "Berulli", "Arrenius", "Van't-Goff", "Butlerov", "Zinin", "Markovnikov",
    "Kekule", "Zemlyanskiy", "Priestley", "Kyuri", "Rezerford", "Bor", "Kyuri",
    "Gey-Lyussak", "Devon", "Kirxgoff", "Bunzen", "Faradey", "Kurnakov", "Chugayev",
    "Verner", "Kablukov", "Brønsted", "Lyuis", "Nernst", "Ostvald", "Gess", "Paskal",
)

APPARATUS = (
    "probirka", "probirkalar", "kolba", "byuretka", "pipetka", "voronka", "retorta",
    "gazometr", "spirt lampa", "spirt lampasi", "eksikator", "kristallizator", "tigel",
    "shisha tayoqcha", "indikator", "filtr", "shtativ", "menzurka", "tsilindr",
    "termometr", "tarozi", "gorelka", "desikator", "kalorimetr", "aparati",
)

COMPOUND_CLASSES = (
    "oksidlar", "kislotalar", "asoslar", "tuzlar", "gidroksidlar", "peroksidlar",
    "galogenidlar", "sulfidlar", "karbonatlar", "nitratlar", "sulfatlar", "fosfatlar",
    "silikatlar", "organik moddalar", "to\u2018yingan uglevodorodlar", "spirtlar",
    "karbonson kislotalar", "aminokislotalar", "uglevodlar", "lipidlar", "oksidlar",
)

FORMULA_TOKEN = re.compile(
    r"^(?:\d+)?(?:[A-Z][a-z]?\d*)+(?:\((?:[A-Z][a-z]?\d*)+\)\d*)?$"
)
FORMULA_IN_TEXT = re.compile(
    r"(?<![\w/])(?:\d+)?(?:[A-Z][a-z]?\d*){1,8}(?:\((?:[A-Z][a-z]?\d*)+\)\d*)?(?![\w/])"
)
DEFINITION_RE = re.compile(
    r"(?P<term>[^,.;:()]{3,70}?)\s+(?:deb ataladi|deyiladi|ataladi)", re.IGNORECASE
)
QUANTITY_DEF_RE = re.compile(
    r"kattalikka\s+(?P<term>[^,.;:()]{3,60}?)\s+(?:deyiladi|deb ataladi|ataladi)",
    re.IGNORECASE,
)
DASH_NAME_RE = re.compile(
    r"(?P<formula>(?:\d+)?(?:[A-Z][a-z]?\d*){1,8}(?:\([A-Za-z0-9]+\)\d*)?)\s*[\u2014\u2013-]\s*"
    r"(?P<name>[A-Za-z\u2018\u2019']{3,40}(?:\s+[A-Za-z\u2018\u2019']{2,20}){0,3})"
)
NAME_FORMULA_RE = re.compile(
    r"(?P<name>[A-Za-z\u2018\u2019']{3,40}(?:\s+[A-Za-z\u2018\u2019']{2,20}){0,3})\s*"
    r"\((?P<formula>(?:\d+)?(?:[A-Z][a-z]?\d*){1,8}(?:\([A-Za-z0-9]+\)\d*)?)\)"
)
SPECIES = r"(?:\d+\s*)?(?:[A-Z][a-z]?\d*)+(?:\([A-Za-z0-9]+\)\d*)?[\u2191\u2193]*"
SPECIES_SIDE = rf"{SPECIES}(?:\s*\+\s*{SPECIES}){{0,5}}"
EQUATION_RE = re.compile(
    rf"(?P<lhs>{SPECIES_SIDE})\s*(?:=|→|\u2192|\u21c4)\s*(?P<rhs>{SPECIES_SIDE})"
)
ION_RE = re.compile(
    r"(?P<formula>(?:[A-Z][a-z]?\d*){1,6}(?:\([A-Za-z0-9]+\)\d*)?)(?P<charge>\d*[+\u2212]|[\u2212]\d*[+\u2212])"
)
CHEM_NOUNS_SET = set()
CHEM_NOUNS = (
    "kislota", "asos", "tuz", "oksid", "gidroksid", "sulfat", "nitrat", "xlorid",
    "karbonat", "gidrid", "peroksid", "modda", "gaz", "suv", "eritma", "spirt",
    "uglerod", "metall", "element", "fosfat", "silikat", "sulfid", "karbid",
    "amalgama", "malham", "aralashma", "indikator", "oksidlovchi", "qaytaruvchi",
    "katalizator", "ion", "atom", "molekula", "kristall", "ruda", "mineral",
    "birikma", "uglevodorod", "alkogol", "aldegid", "keton", "ester", "amin",
) + tuple(name.lower() for name in (
    "vodorod", "kislorod", "azot", "uglerod", "oltingugurt", "fosfor", "xlor", "ftor",
    "brom", "yod", "natriy", "kaliy", "kaltsiy", "magniy", "alyuminiy", "temir", "mis",
    "rux", "qo\u2018rg\u2018oshin", "simob", "kumush", "oltin", "kremniy", "bor", "geliy",
    "neon", "argon", "misl", "qalay", "nikel", "xrom", "marganets", "bariy",
))


CHEM_NOUNS_SET = {name.lower() for name in CHEM_NOUNS}


def chem_name(name: str) -> bool:
    words = name.lower().split()
    return bool(words) and any(word.rstrip(".,;:") in CHEM_NOUNS for word in words)
BKM_RE = re.compile(r"(?im)^[ \t]*BKM\s+elementlari\s*\.?\s*(?P<terms>[^\n]{3,300})")
TASK_SECTION_RE = re.compile(r"(?im)^[ \t]*SAVOL\s+VA\s+TOPSHIRIQLAR[ \t]*$")
NUMBERED_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})\.\s*(?P<text>[^\n]{10,300})")
EQUATION_NUMBER = re.compile(r"\(\d+(?:\.\d+)?\)")
PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")

PROPERTY_MARKERS = (
    "rangi", "rangsiz", "hidsiz", "hidli", "zaharli", "eriydi", "erimaydi", "qaynaydi",
    "suyuqlanadi", "zichligi", "qattiq", "suyuq", "gaz", "kristall", "\u00b0c", "\u00b0s",
    "g/sm", "kg/m", "oksidlanadi", "qaytariladi", "reaksiyaga kirishadi",
)
LAW_RE = re.compile(
    r"(?P<name>[A-Z\u0410-\u042f][\w\u2018\u2019'.-]*(?:\s+[\w\u2018\u2019'.-]+){0,3}\s+"
    r"(?:qonuni|qonuniyati|qonunlari|prinsipi|qoidasi))"
)
FIGURE_RE = re.compile(r"^[ \t]*(?P<num>\d+(?:[.,]\d+)?)-rasm\b\.?\s*(?P<caption>[^\n]{0,120})")
TABLE_RE = re.compile(r"^[ \t]*(?P<num>\d+)-jadval\b\.?\s*(?P<caption>[^\n]{0,120})")
LAB_RE = re.compile(r"(?:Laboratoriya ishi|Amaliy ish)\s*[:\u2014-]?\s*(?P<title>[^.\n]{3,120})")
PROBLEM_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})-masala\.\s*")
PROBLEM_STOP = re.compile(r"\n\s*(?:Beri\s*lga\s*n|Berilgan|Formulasi|Yechilishi|Javob)\b")
ANSWER_RE = re.compile(r"Javob\s*:\s*(?P<answer>[^\n]{1,120})")
YEAR_RE = re.compile(r"(?<!\d)(?P<year>1[6-9]\d{2}|20[0-2]\d)\s*-?\s*(?:yil|yili|yilda)")
APPLICATION_RE = re.compile(r"(?i)qo[\u2018']llaniladi|ishlatiladi|foydalaniladi")
OPTION_LETTERS = {"\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0414": "D"}
OPTION_LETTER = r"[\u0410\u0412\u0421\u0414ABCD]"
MCQ_RE = re.compile(
    rf"(?<!\d)(?P<num>\d{{1,2}})\.\s(?P<question>[^?.]{{10,250}}[?.])\s*"
    rf"(?P<options>(?:{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}};\s*){{2,}}"
    rf"{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}}\.?)(?=\s|$)"
)
OPTION_SPLIT = re.compile(rf";\s*(?={OPTION_LETTER}\s*[).])")
OPTION_RE = re.compile(rf"^(?P<letter>{OPTION_LETTER})\s*[).]\s*(?P<text>.+)$")

STOPWORDS = {
    "bunday", "bu", "shunday", "shu", "u", "ular", "hamda", "va", "yoki", "masalan",
    "ya\u2019ni", "ya'ni", "demak", "lekin", "ammo", "natijada", "shuningdek", "agar",
    "bunda", "unda", "xuddi", "har", "barcha", "ayrim", "ba\u2019zi", "ba'zi",
    "kattalikka", "kattalik", "uni", "uning", "endi", "yana",
}
CASE_SUFFIXES = ("ga", "ka", "qa", "ni", "ning", "dan", "da")
JUNK_MARKERS = ("....", "testmakon", "bepul darsliklar", "http", "\u00a9", "//", "eduportal")
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//")


RUNNING_HEADER = re.compile(
    r"(?im)^[ \t]*(?:\d{1,3}|[IVX]{1,4}\s*BOB[^\n]{0,60}|\d+\s*SINF[^\n]{0,40}|BKM[^\n]{0,80}|"
    r"MUNDARIJA|[A-Z\s\u2018\u2019]{25,})[ \t]*$"
)
FORMULA_DECOR = re.compile(r"[\u2191\u2193\u00ad\ue000-\uf8ff]")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace("\u00ad", "")).strip()


def strip_noise(text: str) -> str:
    """Drop running headers/footers and broken glyphs before sentence splitting."""
    lines = []
    for line in text.splitlines():
        if RUNNING_HEADER.match(line):
            continue
        stripped = line.strip()
        letters = [ch for ch in stripped if ch.isalpha()]
        if len(letters) >= 10 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.85:
            continue  # section heading in caps, not a sentence
        line = FORMULA_DECOR.sub("", line)
        if not stripped:
            continue
        lines.append(line)
    return "\n".join(lines)


def strip_case(word: str) -> str:
    """Remove Uzbek case endings from a term's last word ("kislotaning" -> "kislota")."""
    for suffix in ("ning", "larning", "dan", "da", "ga", "ni"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 5:
            return word[: -len(suffix)]
    return word


NAME_STOPWORDS = {
    "a\u2019ni", "a'ni", "ya\u2019ni", "ya'ni", "bitta", "ikkita", "uchta", "har", "bir",
    "deb", "deyiladi", "bu", "shu", "yana", "ham", "va", "yoki",
}


def normalize_name(name: str) -> str:
    words = clean(name).split()
    while words and words[0].lower().strip(",.;:") in NAME_STOPWORDS:
        words.pop(0)
    if len(words) > 2:
        words = words[-2:]
    if not words:
        return ""
    words[-1] = strip_case(words[-1])
    joined = " ".join(words)
    if joined[:1].isupper() and joined[1:2].islower():
        joined = joined[0].lower() + joined[1:]  # "Temir" -> "temir"
    return joined


NUMBER_WORDS = ("bitta", "ikkita", "uchta", "to\u2018rt", "to'rt", "beshta", "oltita", "yettita")
QUANTITY_WORDS = ("massa", "massasi", "zichlik", "hajm", "miqdor", "ulush", "konsentratsiya", "nisbiy")


def bad_substance_name(name: str, formula: str = "") -> bool:
    words = name.lower().split()
    if not 1 <= len(words) <= 3:
        return True
    if re.search(r"\d", name):
        return True
    if any(word.rstrip(".,;:") in (QUANTITY_WORDS + NUMBER_WORDS) for word in words):
        return True
    if len(words) == 1 and words[0] in CHEM_NOUNS_SET and len(set(re.findall(r"[A-Z][a-z]?", formula))) > 1:
        return True  # "fosfor (P2O5)": element name paired with a compound formula
    return not chem_name(name)


def strip_caps_prefix(sentence: str) -> str:
    """Drop an all-caps section label glued to the sentence ("OKSIDLAR moddalar ...")."""
    return re.sub(r"^[A-Z\u0400-\u04FF]{4,}(?:\s+[A-Z\u0400-\u04FF]{3,})?\s+", "", sentence)


def join_hyphenated(text: str) -> str:
    return re.sub(r"(?<=[a-z\u2018\u2019'])-[ \t]*\n[ \t]*(?=[a-z\u2018\u2019'])", "", text)


def trim_term(term: str, max_words: int = 3) -> str:
    words = clean(term).split()
    while words and words[0].lower().strip(",.;:") in STOPWORDS:
        words.pop(0)
    if len(words) > max_words:
        words = words[-max_words:]
    if len(words) == 3 and not words[0][:1].isupper():
        if words[0].endswith(CASE_SUFFIXES) and words[1][:1].islower():
            words = words[1:]
    return clean(" ".join(words)).strip(" ,.;:\u2014-")


def is_junk(text: str) -> bool:
    low = text.lower()
    return any(marker in low for marker in JUNK_MARKERS)


def bad_term(term: str, max_words: int = 3) -> bool:
    return not (3 <= len(term) <= 60) or len(term.split()) > max_words or bool(TERM_BAD.search(term))


def valid_formula(token: str) -> bool:
    if re.fullmatch(r"[IVX]+", token):  # roman-numeral valency, not a formula
        return False
    if token.isupper() and len(token) > 3 and not any(ch.isdigit() for ch in token):
        return False  # "ISBN"-style word
    if not FORMULA_TOKEN.fullmatch(token):
        return False
    symbols = re.findall(r"[A-Z][a-z]?", token)
    return bool(symbols) and all(symbol in ELEMENT_SYMBOLS for symbol in symbols)


def load_pages(path: Path) -> list[tuple[int, str]]:
    raw = join_hyphenated(path.read_text(encoding="utf-8"))
    marks = list(re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", raw))
    pages: list[tuple[int, str]] = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
        pages.append((int(mark.group(1)), raw[mark.end():end]))
    return pages


def sentences(page_text: str) -> list[str]:
    text = re.sub(r"testmakon\.uz[^\n]*|bepul darsliklar", " ", page_text)
    text = strip_noise(text)
    flat = clean(text)
    parts = [strip_caps_prefix(part) for part in re.split(r"(?<=[.!?])\s+", flat)]
    return [part for part in parts if len(part) > 15]


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            record[key] = [clean(str(item)) for item in value if str(item).strip()]
        else:
            record[key] = clean(str(value))
    records.append(record)


QUESTION_START = ("qanday", "nima", "qaysi", "nechta", "nimaga", "nega")


def is_question_like(sentence: str) -> bool:
    low = sentence.lower()
    return "?" in sentence or low.startswith(QUESTION_START) or bool(re.search(r"\b[a-d]\)", sentence))


def extract_definitions(pages, records: list[dict]) -> None:
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or is_question_like(sentence):
                continue
            match = QUANTITY_DEF_RE.search(sentence) or DEFINITION_RE.search(sentence)
            if not match:
                continue
            term = trim_term(match.group("term"), max_words=4)
            if not bad_term(term, max_words=4):
                add(records, "definition", page, sentence, term=term, definition=sentence)


def split_species(side: str) -> list[str]:
    species: list[str] = []
    for raw in re.split(r"\s*\+\s*", side):
        token = clean(FORMULA_DECOR.sub("", raw)).strip(" .,;:")
        token = re.sub(r"^\d+(?=[A-Z])", "", token)  # stoichiometric coefficient
        if token and valid_formula(token):
            species.append(token)
    return species


def looks_like_word(formula: str) -> bool:
    """Reject all-caps words that mirror a formula (ISBN, SULFA)."""
    return formula.isupper() and not any(ch.isdigit() for ch in formula) and len(formula) > 3


def extract_equations(pages, records: list[dict]) -> None:
    for page, body in pages:
        flat = clean(body)
        for match in EQUATION_RE.finditer(flat):
            lhs, rhs = match.group("lhs"), match.group("rhs")
            if "?" in lhs + rhs:
                continue
            reactants, products = split_species(lhs), split_species(rhs)
            if not reactants or not products:
                continue
            if len(reactants) + len(products) < 2:
                continue
            equation = f"{' + '.join(reactants)} = {' + '.join(products)}"
            tail = flat[match.end(): match.end() + 3]
            partial = bool(re.match(r"\s*[+\u2191\u2193]", tail))
            add(records, "equation", page, match.group(0), equation=equation,
                reactants=reactants, products=products, partial=partial)


def atomic_number(symbol: str) -> int:
    return ELEMENT_Z.get(symbol, 0)


def extract_substances(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for pattern in (DASH_NAME_RE, NAME_FORMULA_RE):
                for match in pattern.finditer(sentence):
                    formula, name = match.group("formula"), normalize_name(match.group("name"))
                    if not valid_formula(formula) or bad_substance_name(name, formula):
                        continue
                    key = f"{formula}:{name}".lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "substance", page, sentence, name=name, formula=formula)


def element_name_matches(symbol: str, name: str) -> bool:
    """The prose name must be the reference Uzbek name of that symbol."""
    expected = ELEMENT_UZ.get(symbol)
    if not expected:
        return False
    if normalize_name(name).lower() == expected.lower():
        return True
    return strip_case(name.lower().strip()) == strip_case(expected.lower())


def extract_elements(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for pattern in (DASH_NAME_RE, NAME_FORMULA_RE):
                for match in pattern.finditer(sentence):
                    symbol = match.group("formula")
                    name = normalize_name(match.group("name"))
                    if symbol not in ELEMENT_SYMBOLS or not element_name_matches(symbol, name):
                        continue
                    key = f"{symbol}:{name}".lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "element", page, sentence, symbol=symbol,
                        name=ELEMENT_UZ.get(symbol, name), z=atomic_number(symbol))


def extract_ions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        flat = clean(body)
        if "isbn" in flat.lower():
            continue
        for match in ION_RE.finditer(flat):
            formula, charge = match.group("formula"), match.group("charge").replace("\u2212", "-")
            if not valid_formula(formula) or looks_like_word(formula):
                continue
            if not (any(ch.isdigit() for ch in formula) or any(ch.islower() for ch in formula)
                    or "(" in formula):
                continue  # "Ca+" alone is too weak; formulas carry a digit, subscript or group
            key = f"{formula}{charge}".lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "ion", page, match.group(0), formula=formula, charge=charge)
        for sentence in sentences(body):
            if "ioni" not in sentence or is_junk(sentence):
                continue
            match = re.search(r"(?P<name>[a-z\u2018\u2019'-]{4,30})\s+ioni", sentence)
            if match:
                name = clean(match.group("name"))
                if " " in name or len(name) < 4:
                    continue
                add(records, "ion", page, sentence, name=name, charge="", formula="")


def extract_valency(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if "valentlik" not in sentence.lower() or is_junk(sentence):
                continue
            match = re.search(r"\b(?P<el>[A-Z][a-z]?)\b[^.]{0,40}?\b(?P<val>I{1,3}|IV|V|VI|VII)\b", sentence)
            if not match or match.group("el") not in ELEMENT_SYMBOLS:
                continue
            key = f"{match.group('el')}:{match.group('val')}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "valency", page, sentence, element=match.group("el"),
                value=match.group("val"))


def extract_properties(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence) or PRIVATE_USE.search(sentence):
                continue
            if not any(marker in low for marker in PROPERTY_MARKERS):
                continue
            formula_match = FORMULA_IN_TEXT.search(sentence)
            formula = formula_match.group(0) if formula_match else ""
            if formula and not valid_formula(formula):
                formula = ""
            key = sentence[:80].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "property", page, sentence, substance=formula, property=sentence)


def extract_compound_classes(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence):
                continue
            found = [cls for cls in COMPOUND_CLASSES if cls in low]
            if len(found) < 2:
                continue
            concept = found[0]
            if concept in seen:
                continue
            seen.add(concept)
            add(records, "compound_class", page, sentence, concept=concept, items=found)


def extract_key_terms(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in BKM_RE.finditer(body):
            raw = match.group("terms")
            terms = [clean(term).strip(" .,;:") for term in re.split(r",\s*", raw)]
            terms = [term for term in terms if 3 <= len(term) <= 60]
            if not terms:
                continue
            for term in terms:
                add(records, "key_term", page, match.group(0), term=term, topic_terms=terms)


def extract_laws(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 45 or sentence.rstrip().endswith("?"):
                continue
            match = LAW_RE.search(sentence)
            if not match:
                continue
            name = trim_term(match.group("name"), max_words=4)
            if name.lower() in seen:
                continue
            seen.add(name.lower())
            add(records, "law", page, sentence, name=name, statement=sentence)


def extract_scientists(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for scientist in SCIENTISTS:
                if re.search(rf"\b{re.escape(scientist)}\b", sentence):
                    key = f"{scientist}:{sentence[:50].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "scientist", page, sentence, name=scientist, statement=sentence)
                    break


def extract_apparatus(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence):
                continue
            for device in APPARATUS:
                if device in low:
                    key = f"{device}:{sentence[:50].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "apparatus", page, sentence, name=device.title(), usage=sentence)
                    break


def extract_quantities(pages, records: list[dict]) -> None:
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence):
                continue
            if "kattalik" not in low and "o\u2018lchanadi" not in low and "o'lchanadi" not in low:
                continue
            match = DEFINITION_RE.search(sentence)
            if not match:
                continue
            term = trim_term(match.group("term"), max_words=4)
            if bad_term(term, max_words=4):
                continue
            unit_match = re.search(r"\[([A-Za-z\u00b0\u03a9\u00b5/%·]{1,10})\]", sentence)
            add(records, "quantity", page, sentence, name=term, description=sentence,
                unit=unit_match.group(1) if unit_match else "")


def extract_units(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    pattern = re.compile(
        r"(?P<name>[a-z\u2018\u2019'-]{3,25})\s*\(\s*(?P<symbol>[A-Za-z\u00b0%/·]{1,12})\s*\)"
    )
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or "birlik" not in sentence.lower():
                continue
            match = pattern.search(sentence)
            if not match:
                continue
            key = match.group("symbol").lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "unit", page, sentence, name=clean(match.group("name")),
                symbol=match.group("symbol"), equivalence=sentence)


def extract_constants(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    pattern = re.compile(
        r"(?P<name>[A-Za-z\u0391-\u03c9][\w\s\u2018\u2019'-]{2,25}?)\s*(?:doimiysi|soni)?\s*[=:—–-]\s*"
        r"(?P<value>\d+[,.]\d+(?:\s*[·x]\s*10[\u207b\u2070-\u2079\-^0-9]{0,5})?)\s*"
        r"(?P<unit>[A-Za-z\u00b0%/µ·²³\-]{1,12})?"
    )
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence) or not any(word in low for word in ("doimiy", "soni", "avogadro", "molyar hajm")):
                continue
            match = pattern.search(sentence)
            if not match:
                continue
            key = f"{match.group('name').strip().lower()}={match.group('value')}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "constant", page, sentence, symbol=clean(match.group("name")),
                value=match.group("value"), unit=clean(match.group("unit") or ""))


def extract_problems(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in PROBLEM_RE.finditer(body):
            tail = body[match.end(): match.end() + 900]
            tail = re.sub(r"<<<PAGE \d+>>>|testmakon\.uz[^\n]*", " ", tail)
            stop = PROBLEM_STOP.search(tail)
            statement = clean(tail[: stop.start()] if stop else tail[:400])
            if len(statement) < 15 or "...." in statement:
                continue
            answer = ANSWER_RE.search(body[match.end(): match.end() + 2000])
            add(records, "problem", page, statement, number=match.group("num"),
                statement=statement, answer=answer.group("answer") if answer else "")


def extract_mcqs(pages, records: list[dict]) -> None:
    for page, body in pages:
        flat = clean(body)
        for match in MCQ_RE.finditer(flat):
            options = []
            for raw in OPTION_SPLIT.split(match.group("options")):
                option = OPTION_RE.match(clean(raw).strip(" ."))
                if option:
                    letter = OPTION_LETTERS.get(option.group("letter"), option.group("letter").upper())
                    options.append(f"{letter}) {clean(option.group('text'))}")
            if len(options) < 4:
                continue
            question = clean(match.group("question"))
            if re.search(rf"{OPTION_LETTER}\s*[).]", question):
                continue
            add(records, "mcq", page, match.group(0), number=match.group("num"),
                question=question, options=options)


def extract_tasks(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        section = TASK_SECTION_RE.search(body)
        if not section:
            continue
        tail = body[section.end():]
        for match in NUMBERED_RE.finditer(tail):
            text = clean(match.group("text"))
            if len(text) < 15 or text.lower() in seen:
                continue
            seen.add(text.lower())
            add(records, "task", page, text, task=text)


def extract_figures_tables(pages, records: list[dict]) -> None:
    figures: set[str] = set()
    tables: set[str] = set()
    for page, body in pages:
        for line in body.splitlines():
            line = clean(line)
            if is_junk(line):
                continue
            for match in FIGURE_RE.finditer(line):
                key = match.group("num")
                if key in figures:
                    continue
                figures.add(key)
                caption = PRIVATE_USE.sub("", match.group("caption")).strip(" .;:")
                add(records, "figure", page, line, number=key, caption=caption)
            for match in TABLE_RE.finditer(line):
                key = match.group("num")
                if key in tables:
                    continue
                tables.add(key)
                add(records, "table", page, line, number=key,
                    caption=match.group("caption").strip(" .;:"))


def extract_lab_works(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for line in body.splitlines():
            line = clean(line)
            if is_junk(line):
                continue
            match = LAB_RE.search(line)
            if not match:
                continue
            title = match.group("title").strip(" .;:")
            if len(title) < 3 or title.lower() in seen:
                continue
            seen.add(title.lower())
            add(records, "lab_work", page, line, title=title)


def extract_experiments(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40:
                continue
            if not re.search(r"(?i)tajriba", sentence):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "experiment", page, sentence, description=sentence)


def extract_applications(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40 or not APPLICATION_RE.search(sentence):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "application", page, sentence, statement=sentence)


def extract_history(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = YEAR_RE.search(sentence)
            if not match:
                continue
            key = f"{match.group('year')}:{sentence[:50].lower()}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "history", page, sentence, year=match.group("year"), statement=sentence)


def extract_element_mentions(pages, records: list[dict]) -> None:
    """Which elements the book actually talks about (symbol appears >= 3 times)."""
    counts: dict[str, int] = {}
    first_page: dict[str, int] = {}
    for page, body in pages:
        for symbol in ELEMENT_SYMBOLS:
            found = len(re.findall(rf"(?<![A-Za-z]){symbol}(?![a-z])", body))
            if not found:
                continue
            counts[symbol] = counts.get(symbol, 0) + found
            first_page.setdefault(symbol, page)
    for symbol, count in counts.items():
        if count < 3:
            continue
        add(records, "element_mention", first_page[symbol], symbol,
            symbol=symbol, name=ELEMENT_UZ.get(symbol, ""), z=ELEMENT_Z.get(symbol, 0),
            count=count)


EXTRACTORS = (
    extract_definitions, extract_equations, extract_substances, extract_elements,
    extract_element_mentions, extract_ions, extract_valency, extract_properties,
    extract_compound_classes, extract_key_terms, extract_laws, extract_scientists,
    extract_apparatus, extract_quantities, extract_units, extract_constants,
    extract_problems, extract_mcqs, extract_tasks, extract_figures_tables,
    extract_lab_works, extract_experiments, extract_applications, extract_history,
)


def build(pages, book: str, grade: int) -> dict[str, list[dict]]:
    records: list[dict] = []
    for extractor in EXTRACTORS:
        extractor(pages, records)

    grouped: dict[str, list[dict]] = {}
    seen: Counter = Counter()
    for record in records:
        key = json.dumps({k: v for k, v in record.items() if k not in ("evidence", "page")},
                         sort_keys=True, ensure_ascii=False)
        dedupe = (record["kind"], key)
        if seen[dedupe]:
            continue
        seen[dedupe] += 1
        record["book"] = book
        record["grade"] = grade
        grouped.setdefault(record["kind"], []).append(record)
    return grouped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured chemistry records")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="book folder, e.g. 8-sinf_Kimyo")
    parser.add_argument("--in", dest="src", default="", help="textbook text (<<<PAGE n>>> format)")
    parser.add_argument("--out-dir", default="", help="facts directory (default: <book>/facts)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not args.book and not args.src:
        parser.error("either --book or --in is required")

    book_dir = ROOT / args.subject / "books" / args.book if args.book else None
    src = Path(args.src) if args.src else book_dir / "source" / "Kimyo.txt"
    if not src.exists():
        print(f"ERROR: text not found -> {src}", file=sys.stderr)
        return 1
    book = args.book or src.parent.parent.name
    out_dir = Path(args.out_dir) if args.out_dir else (book_dir / "facts" if book_dir else src.parent / "facts")
    grade = int(re.match(r"(\d+)", book).group(1)) if re.match(r"(\d+)", book) else 0

    pages = load_pages(src)
    if not pages:
        print(f"ERROR: no <<<PAGE n>>> markers in {src}", file=sys.stderr)
        return 1

    grouped = build(pages, book, grade)
    out_dir.mkdir(parents=True, exist_ok=True)
    index = {"book": book, "source": str(src), "pages": len(pages), "kinds": {}}
    for kind in sorted(grouped):
        items = grouped[kind]
        payload = {"book": book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        index["kinds"][kind] = len(items)
        if not args.quiet:
            print(f"  {kind:15s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    if not args.quiet:
        print(f"{book}: {sum(index['kinds'].values())} records, {len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
