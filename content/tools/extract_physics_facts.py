"""Turn a physics textbook text into structured records the generator can use.

Input is the `<<<PAGE n>>>` text produced by `pdf_to_text.py` / `ocr_pdf_book.py`.
Output is one JSON file per record kind under `<book>/facts/`:

    definition      {term, definition}          "X deyiladi / deb ataladi / — bu Y"
    quantity        {name, description, unit}   derived from definitions that measure something
    formula         {lhs, rhs, expression}      symbolic equations (a = F/m)
    constant        {symbol, name, value, unit} g = 9,8 m/s²
    unit            {name, symbol, equivalence} Joul (J), 1 N = 1 kg·m/s²
    law             {name, statement}           Nyutonning ikkinchi qonuni
    scientist       {name, statement}           Nyuton, Om, Faradey ...
    device          {name, usage}               ampermetr, voltmetr, reostat ...
    phenomenon      {name, description}         elektr toki hodisasi, o‘zinduksiya ...
    classification  {concept, items}            "... turlari: ..."
    figure          {number, caption}           1.3-rasm. ...
    table           {number, caption}           1-jadval
    lab_work        {title}                     Laboratoriya ishi: ...
    problem         {number, statement, answer} 1-masala. ... Javob: ...

Every record carries `page` and `evidence` (a verbatim snippet of the textbook
sentence/line), so `validate_facts.py`-style checks and answer explanations can
quote the book.

Usage (from testcity/):
  python content/tools/extract_physics_facts.py --book 10-sinf_Fizika
  python content/tools/extract_physics_facts.py --in <txt> --out-dir <facts dir> [--quiet]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "fizika"

PAGE_MARK = re.compile(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$")

SCIENTISTS = (
    "Aristotel", "Arximed", "Galiley", "Nyuton", "Guk", "Paskal", "Torrichelli",
    "Boyl", "Mariott", "Karno", "Joul", "Om", "Amper", "Volta", "Kulon",
    "Faradey", "Lents", "Ersted", "Maksvell", "Gers", "Tesla", "Doppler",
    "Kepler", "Kopernik", "Plank", "Eynshteyn", "Rezerford", "Bor", "Lebedev",
    "Gyuygens", "Frenel", "Koriolis", "Shteyner", "Klapeyron", "Mendeleyev",
    "Boltsman", "Kladni", "Xladni", "Soddi",
)
DEVICES = (
    "ampermetr", "voltmetr", "galvanometr", "ommetr", "vattmetr", "reostat",
    "potensiometr", "dinamometr", "barometr", "manometr", "termometr",
    "kalorimetr", "areometr", "tarozi", "transformator", "generator",
    "kondensator", "rezistor", "diod", "tranzistor", "akkumulyator",
    "galvanik element", "elektromagnit", "mikroskop", "teleskop", "spektroskop",
    "lazer", "mayatnik", "kalorimetr", "periskop", "proyeksion apparat",
)

DEFINITION_RE = re.compile(
    r"(?P<term>[^,.;:()]{3,70}?)\s+(?P<marker>deb ataladi|deyiladi|ataladi)", re.IGNORECASE
)
QUANTITY_DEF_RE = re.compile(
    r"kattalikka\s+(?P<term>[^,.;:()]{3,60}?)\s+(?:deyiladi|deb ataladi|ataladi|aytiladi)",
    re.IGNORECASE,
)
DASH_DEFINITION_RE = re.compile(
    r"(?P<term>[A-Za-zO\u2018\u2019'\u0400-\u04ff][^.;:]{2,60}?)\s*[\u2014\u2013]\s*bu\s+(?P<def>[^.;]{5,200})",
    re.IGNORECASE,
)
FORMULA_LINE_RE = re.compile(
    r"^[ \t]*(?P<lhs>[A-Za-z\u0391-\u03c9\u0394][A-Za-z\u0391-\u03c9\u03940-9_/]{0,4})"
    r"[ \t]*=[ \t]*(?P<rhs>[^=]{1,40})$"
)
CONSTANT_RE = re.compile(
    r"(?<![\w\u0391-\u03c9])(?P<symbol>[A-Za-z\u0391-\u03c9\u0394][A-Za-z0-9\u0391-\u03c9\u03940-9]{0,2})\s*=\s*"
    r"(?P<value>-?\d+(?:[,.]\d+)?(?:\s*[·x]\s*10[\u207b\u2070-\u2079\-^0-9]{0,5})?)\s*"
    r"(?P<unit>[A-Za-z\u00b0\u03a9\u00b5/][A-Za-z0-9\u00b0\u03a9\u00b5/²³·\u00b2\u00b3\s]{0,12})?"
)
UNIT_EQ_RE = re.compile(
    r"1\s*(?P<left>[A-Za-z\u0391-\u03c9][\w/²³·]{0,10})\s*=\s*(?P<right>[^.;\n]{1,30})"
)
UNIT_NAME_RE = re.compile(r"birligi\s+(?:sifatida\s+)?(?P<name>[A-Z\u0410-\u042f][\w\u2018\u2019'-]{2,20})\s*\((?P<symbol>[^)]{1,10})\)")
LAW_RE = re.compile(
    r"(?P<name>[A-Z\u0410-\u042f\u0391-\u03a9][\w\u2018\u2019'.-]*(?:\s+[\w\u2018\u2019'.-]+){0,3}\s+"
    r"(?:qonuni|qonuniyati|qonunlari|prinsipi|postulati|qoidasi))"
)
FIGURE_RE = re.compile(r"^[ \t]*(?P<num>\d+(?:[.,]\d+)?)-rasm\b\.?\s*(?P<caption>[^\n]{0,120})")
TABLE_RE = re.compile(r"^[ \t]*(?P<num>\d+)-jadval\b\.?\s*(?P<caption>[^\n]{0,120})")
LAB_RE = re.compile(r"Laboratoriya ishi\s*[:\u2014-]?\s*(?P<title>[^.\n]{3,120})")
PROBLEM_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})-masala\.\s*")
PROBLEM_STOP = re.compile(r"\n\s*(?:Beri\s*lga\s*n|Berilgan|Formulasi|Yechilishi|Javob)\b")
ANSWER_RE = re.compile(r"Javob\s*:\s*(?P<answer>[^\n]{1,90})")
CLASSIFICATION_RE = re.compile(
    r"(?P<concept>[^.;:]{3,60}?)\s+(?:quyidagilarga\s+)?(?:turlari|bo\u2018linadi|bo'linadi|xillari)\s*:\s*(?P<items>[^.;]{5,200})",
    re.IGNORECASE,
)
PHENOMENON_RE = re.compile(
    r"(?P<name>[A-Za-z\u2018\u2019'\u0400-\u04ff][\w\u2018\u2019' -]{3,40}?)\s+(?:hodisasi|jarayoni)\b"
)

STOPWORDS = {
    "bunday", "bu", "shunday", "shu", "u", "ular", "hamda", "va", "yoki", "masalan",
    "ya\u2019ni", "ya'ni", "demak", "lekin", "ammo", "natijada", "shuningdek", "agar",
    "bunda", "unda", "xuddi", "har", "barcha", "ayrim", "ba\u2019zi", "ba'zi",
    "kattalikka", "kattalik", "uni", "uning", "ularning", "shuning", "endi", "yana", "bois",
}
CASE_SUFFIXES = ("ga", "ka", "qa", "ni", "ning", "dan", "da")
VALUE_RHS = re.compile(r"^-?\d[\d\s.,\u00b7x\u00d7^\-\u207b\u2070-\u2079]*\s*[A-Za-z\u00b0\u00c5\u03a9\u00b5/²³·]{1,12}\s*$")
EQUATION_NUMBER = re.compile(r"\(\d+(?:\.\d+)?\)")
PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")
CONSTANT_SYMBOLS = {"g", "G", "c", "h", "k", "R", "NA", "Na", "e", "me", "mp", "ε0", "μ0", "F", "σ"}
CONSTANT_KEYWORDS = (
    "doimiy", "doimiysi", "constant", "avogadro", "boltsman", "plank",
    "gravitatsion", "yorug\u2018lik tezligi", "yorug'lik tezligi",
    "elementar zaryad", "universal", "normal sharoit",
)
UNIT_TOKEN = re.compile(r"^[A-Za-z\u00b0\u03a9\u00b5][A-Za-z0-9\u00b0\u03a9\u00b5/\u00b2\u00b3\u00b7^\-\u207b\u2070-\u2079]{0,11}$")
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//")

OPTION_LETTERS = {"\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0414": "D"}
OPTION_LETTER = r"[\u0410\u0412\u0421\u0414ABCD]"
MCQ_RE = re.compile(
    rf"(?<!\d)(?P<num>\d{{1,2}})\.\s(?P<question>[^?.]{{10,250}}[?.])\s*"
    rf"(?P<options>(?:{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}};\s*){{2,}}"
    rf"{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}}\.?)(?=\s|$)"
)
OPTION_SPLIT = re.compile(rf";\s*(?={OPTION_LETTER}\s*[).])")
OPTION_RE = re.compile(rf"^(?P<letter>{OPTION_LETTER})\s*[).]\s*(?P<text>.+)$")
TASK_RE = re.compile(
    r"(?i)(?:amaliy\s+topshiriq|topshiriq)\s*[:\u2014.-]?\s*(?P<text>[^.;]{10,240})"
)
EXPERIMENT_RE = re.compile(
    r"(?i)(?P<lead>tajriba\w*\s+(?:o\u2018tkaz\w+|ko\u2018rsat\w+|tasdiqla\w+)|tajriba\s*[:.\u2014-])"
)
YEAR_RE = re.compile(r"(?<!\d)(?P<year>1[5-9]\d{2}|20[0-2]\d)\s*-?\s*(?:yil|yili|yilda)")
APPLICATION_RE = re.compile(r"(?i)qo[\u2018']llaniladi")

JUNK_MARKERS = ("....", "testmakon", "bepul darsliklar", "http", "\u00a9", "//")


def trim_term(term: str, max_words: int = 3) -> str:
    words = clean(term).split()
    while words and words[0].lower().strip(",.;:") in STOPWORDS:
        words.pop(0)
    if len(words) > max_words:
        words = words[-max_words:]
    if len(words) == 3 and not words[0][:1].isupper():
        if words[0].endswith(CASE_SUFFIXES) and words[1][:1].islower():
            words = words[1:]
        elif words[0].endswith(("lar", "lari")) and words[1][:1].islower():
            words = words[1:]
    return clean(" ".join(words)).strip(" ,.;:\u2014-")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def join_hyphenated(text: str) -> str:
    """Re-join words split across lines ("kuchay-\\ntirishgan")."""
    return re.sub(r"(?<=[a-z\u2018\u2019'])-[ \t]*\n[ \t]*(?=[a-z\u2018\u2019'])", "", text)


def load_pages(path: Path) -> list[tuple[int, str]]:
    raw = join_hyphenated(path.read_text(encoding="utf-8"))
    marks = list(PAGE_MARK.finditer(raw))
    pages: list[tuple[int, str]] = []
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
        pages.append((int(mark.group(1)), raw[mark.end():end]))
    return pages


def sentences(page_text: str) -> list[str]:
    flat = clean(page_text)
    parts = re.split(r"(?<=[.!?])\s+", flat)
    return [p for p in parts if len(p) > 15]


def is_junk(text: str) -> bool:
    low = text.lower()
    return any(marker in low for marker in JUNK_MARKERS)


def bad_term(term: str, max_words: int = 3) -> bool:
    return not (3 <= len(term) <= 60) or len(term.split()) > max_words or bool(TERM_BAD.search(term))


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            record[key] = [clean(str(item)) for item in value if str(item).strip()]
        else:
            record[key] = clean(str(value))
    records.append(record)


def extract_definitions(pages, records: list[dict]) -> None:
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            quantity_match = QUANTITY_DEF_RE.search(sentence)
            if quantity_match:
                term = trim_term(quantity_match.group("term"), max_words=4)
                if not bad_term(term, max_words=4):
                    add(records, "definition", page, sentence, term=term, definition=sentence)
                    continue
            dash_match = DASH_DEFINITION_RE.search(sentence)
            if dash_match:
                term = trim_term(dash_match.group("term"))
                if not bad_term(term):
                    add(records, "definition", page, sentence,
                        term=term, definition=clean(dash_match.group("def")))
                continue
            match = DEFINITION_RE.search(sentence)
            if not match:
                continue
            term = trim_term(match.group("term"))
            if not bad_term(term):
                add(records, "definition", page, sentence, term=term, definition=sentence)


def extract_quantities(records: list[dict]) -> None:
    """A definition describes a quantity when it mentions measuring or a unit."""
    for item in list(records):
        if item["kind"] != "definition":
            continue
        text = item["definition"].lower()
        unit = unit_in_text(item["definition"])
        if "kattalik" in text or "o\u2018lchanadi" in text or "o'lchanadi" in text or unit:
            add(records, "quantity", item["page"], item["definition"],
                name=item["term"], description=item["definition"], unit=unit or "")


def unit_in_text(text: str) -> str:
    match = UNIT_NAME_RE.search(text)
    if match:
        return f"{match.group('name')} ({match.group('symbol')})"
    match = re.search(r"\[([A-Za-z\u00b0\u03a9\u00b5/²³·]{1,10})\]", text)
    return match.group(1) if match else ""


def extract_formulas(pages, records: list[dict]) -> None:
    for page, body in pages:
        for line in body.splitlines():
            line = clean(line)
            if PRIVATE_USE.search(line):
                continue  # missing glyphs from the PDF text layer
            match = FORMULA_LINE_RE.match(line)
            if not match or len(line) > 48:
                continue
            lhs = match.group("lhs")
            rhs = EQUATION_NUMBER.sub("", match.group("rhs")).strip(" .,;:")
            if not rhs or "?" in rhs or is_junk(line):
                continue
            if re.search(r"[+=·/(\-–]\s*$", rhs) or rhs.startswith(("+", "=")):
                continue
            if VALUE_RHS.match(rhs):
                continue  # "s = 36 km", "mo = 3,1·10-26 kg" — givens, not relations
            if len(rhs.split()) > 5:
                continue
            add(records, "formula", page, line, lhs=lhs, rhs=rhs, expression=f"{lhs} = {rhs}")


def extract_constants(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for match in CONSTANT_RE.finditer(sentence):
                symbol = clean(match.group("symbol"))
                value = clean(match.group("value"))
                raw_unit = clean(match.group("unit") or "")
                unit = raw_unit.split()[0] if raw_unit else ""
                if symbol not in CONSTANT_SYMBOLS and not any(k in sentence.lower() for k in CONSTANT_KEYWORDS):
                    continue  # worked-example givens (a = 0,1 m/s²) are not constants
                if not re.fullmatch(r"[A-Za-z\u0391-\u03c9\u0394][A-Za-z0-9]{0,2}", symbol):
                    continue  # g, c, k, R, NA — not ordinary words
                if unit and not UNIT_TOKEN.match(unit):
                    continue  # "S = 0,6 m linligi" is OCR noise, not a constant
                if "," not in value and "." not in value:
                    continue  # 9,8 / 6,67 / 3·10^8 only; plain integers are givens
                key = f"{symbol.lower()}={value}"
                if key in seen:
                    continue
                seen.add(key)
                add(records, "constant", page, sentence, symbol=symbol, value=value, unit=unit)


def extract_units(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = UNIT_NAME_RE.search(sentence)
            if match:
                key = match.group("symbol").lower()
                if key not in seen:
                    seen.add(key)
                    add(records, "unit", page, sentence,
                        name=match.group("name"), symbol=match.group("symbol"),
                        equivalence=clean(sentence))
            match = UNIT_EQ_RE.search(sentence)
            if match and len(match.group("right").split()) <= 5:
                key = f"{match.group('left')}{match.group('right')}".lower()
                if key not in seen:
                    seen.add(key)
                    add(records, "unit", page, sentence, name=clean(match.group("left")),
                        symbol=clean(match.group("left")),
                        equivalence=f"1 {clean(match.group('left'))} = {clean(match.group('right'))}")


def extract_laws(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 45:
                continue
            if re.search(r"\bbob\b|bob\.|\u201c|\u201d", sentence):
                continue  # contents/chapter titles, not statements
            match = LAW_RE.search(sentence)
            if not match or sentence.rstrip().endswith("?"):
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
                    key = f"{scientist}:{sentence[:60].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "scientist", page, sentence, name=scientist, statement=sentence)
                    break


def extract_devices(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            low = sentence.lower()
            for device in DEVICES:
                if device in low and re.search(r"o\u2018lchaydi|o'lchaydi|aniqlaydi|ishlatiladi|ulanadi|qo\u2018llaniladi|qo'llaniladi", low):
                    key = f"{device}:{sentence[:50].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "device", page, sentence, name=device.title(), usage=sentence)
                    break


def extract_phenomena(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = PHENOMENON_RE.search(sentence)
            if not match:
                continue
            name = trim_term(match.group("name"))
            if not 3 <= len(name) <= 45 or name.lower() in seen:
                continue
            if re.search(r"\b(va|bilan|hamda)\b", name):
                continue  # sentence fragment, not a phenomenon name
            seen.add(name.lower())
            add(records, "phenomenon", page, sentence, name=name, description=sentence)


def extract_classifications(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = CLASSIFICATION_RE.search(sentence)
            if not match:
                continue
            concept = clean(match.group("concept")).split(",")[-1].strip()
            if not 3 <= len(concept) <= 60 or concept.lower() in seen:
                continue
            seen.add(concept.lower())
            add(records, "classification", page, sentence, concept=concept, items=clean(match.group("items")))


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
                if not re.search(r"[A-Za-z\u0400-\u04ff]{2,}", caption):
                    caption = ""  # formula or bare reference, no usable description
                add(records, "figure", page, line, number=key, caption=caption)
            for match in TABLE_RE.finditer(line):
                key = match.group("num")
                if key in tables:
                    continue
                tables.add(key)
                caption = match.group("caption").strip(" .;:")
                add(records, "table", page, line, number=key, caption=caption)


def extract_lab_works(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for line in body.splitlines():
            line = clean(line)
            if is_junk(line):
                continue  # TOC entries and running headers
            match = LAB_RE.search(line)
            if not match:
                continue
            title = match.group("title").strip(" .;:")
            if not 3 <= len(title) or title.lower() in seen:
                continue
            seen.add(title.lower())
            add(records, "lab_work", page, line, title=title)


def extract_problems(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in PROBLEM_RE.finditer(body):
            tail = body[match.end(): match.end() + 900]
            tail = re.sub(r"<<<PAGE \d+>>>|testmakon\.uz[^\n]*", " ", tail)
            stop = PROBLEM_STOP.search(tail)
            statement = clean(tail[: stop.start()] if stop else tail[:400])
            if len(statement) < 15 or "...." in statement:
                continue
            answer_match = ANSWER_RE.search(body[match.end(): match.end() + 2000])
            add(records, "problem", page, statement, number=match.group("num"),
                statement=statement, answer=answer_match.group("answer") if answer_match else "")


def extract_mcqs(pages, records: list[dict]) -> None:
    """The book's own chapter tests: question + four options."""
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
                continue  # options leaked into the question text
            add(records, "mcq", page, match.group(0), number=match.group("num"),
                question=question, options=options)


def extract_tasks(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = TASK_RE.search(sentence)
            if not match:
                continue
            task = clean(match.group("text")).strip(" .;:")
            if len(task) < 15 or task.lower() in seen:
                continue
            seen.add(task.lower())
            add(records, "task", page, sentence, task=task)


def extract_experiments(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40:
                continue
            if not EXPERIMENT_RE.search(sentence):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "experiment", page, sentence, description=sentence)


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


def extract_applications(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40:
                continue
            if not APPLICATION_RE.search(sentence):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "application", page, sentence, statement=sentence)


SENTENCE_RELATION_WORDS = ("ifodalanadi", "ko\u2018rinishida", "ko'rinishida", "tenglamasi", "formulasi", "tenglama")


def add_relationships(pages, records: list[dict]) -> None:
    """Link a named law to the page's single symbolic formula ("Nyutonning 2-qonuni F = ma")."""
    formulas_by_page: dict[int, list[dict]] = {}
    for record in records:
        if record["kind"] == "formula":
            formulas_by_page.setdefault(record["page"], []).append(record)

    seen: set[tuple[str, str]] = set()
    for page, body in pages:
        formulas = formulas_by_page.get(page, [])
        if len(formulas) != 1:
            continue  # several equations on the page — cannot tell which one belongs to the law
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            low = sentence.lower()
            if not any(word in low for word in SENTENCE_RELATION_WORDS):
                continue
            law = LAW_RE.search(sentence)
            if not law:
                continue
            name = trim_term(law.group("name"), max_words=4)
            key = (name.lower(), formulas[0]["expression"])
            if key in seen:
                continue
            seen.add(key)
            add(records, "relationship", page, sentence, law=name, formula=formulas[0]["expression"])


EXTRACTORS = (
    extract_definitions, extract_formulas, extract_constants, extract_units, extract_laws,
    extract_scientists, extract_devices, extract_phenomena, extract_classifications,
    extract_figures_tables, extract_lab_works, extract_problems,
    extract_mcqs, extract_tasks, extract_experiments, extract_history,
    extract_applications,
)


def build(pages, book: str) -> dict[str, list[dict]]:
    records: list[dict] = []
    for extractor in EXTRACTORS:
        extractor(pages, records)
    add_relationships(pages, records)
    extract_quantities(records)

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
        grouped.setdefault(record["kind"], []).append(record)
    return grouped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured physics records from a textbook")
    parser.add_argument("--book", default="", help="book folder, e.g. 10-sinf_Fizika")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--in", dest="src", default="", help="textbook text (<<<PAGE n>>> format)")
    parser.add_argument("--out-dir", default="", help="facts directory (default: <book>/facts)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not args.book and not args.src:
        parser.error("either --book or --in is required")

    book_dir = ROOT / args.subject / "books" / args.book if args.book else None
    src = Path(args.src) if args.src else book_dir / "source" / "Fizika.txt"
    if not src.exists():
        print(f"ERROR: text not found -> {src}", file=sys.stderr)
        return 1
    book = args.book or src.parent.parent.name
    out_dir = Path(args.out_dir) if args.out_dir else (book_dir / "facts" if book_dir else src.parent / "facts")

    pages = load_pages(src)
    if not pages:
        print(f"ERROR: no <<<PAGE n>>> markers in {src}", file=sys.stderr)
        return 1

    grouped = build(pages, book)
    out_dir.mkdir(parents=True, exist_ok=True)

    index = {"book": book, "source": str(src), "pages": len(pages), "kinds": {}}
    for kind in sorted(grouped):
        items = grouped[kind]
        payload = {"book": book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        index["kinds"][kind] = len(items)
        if not args.quiet:
            print(f"  {kind:15s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(index["kinds"].values())
    if not args.quiet:
        print(f"{book}: {total} records, {len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
