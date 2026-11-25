"""Extract structured biology records from a textbook text.

Input is the `<<<PAGE n>>>` text produced by `pdf_to_text.py --engine pymupdf`
or by `ocr_pdf_book.py` for scanned books.

Output: `<book>/facts/<kind>.json` for every record kind below.

    section           number, title                "1- §. Tirik organizmlarning ..."
    definition        term, definition             "Biokimyo - ... haqidagi fan."
    function          subject, value               "Mitoxondriya vazifasi - ATF sintezlaydi."
    organelle         name, description            organ/organoid/tizim nomlari
    process           name, description            "fotosintez jarayoni"
    disease           name, statement              "ateroskleroz kasalligi"
    enzyme            name, statement              "amilaza fermenti"
    hormone           name, statement              "insulin gormoni"
    vitamin           letter, name, statement      "D vitamini"
    biomolecule       name, class, statement       oqsil / uglevod / lipid / DNK
    classification    name, group                 "X - Y tipi"
    genetics_problem  number, statement, cross     "AaBb x aabb"
    law               name, statement             "gomologik qatorlar qonuni"
    scientist         name, statement
    history           year, statement
    figure            number, caption             "3-rasm. Suv molekulasi."
    table             number, caption
    lab_work          title
    task              task                        "Savol va topshiriqlar" ro'yxati
    mcq               number, question, options[]
    experiment        description
    application       statement
    feeding           prey, statement              "... bilan oziqlanadi"
    habitat           place, statement             "... da yashaydi"
    key_term          term, topic_terms            "Tayanch so'zlar: ..."

Usage (from testcity/):
  python content/tools/extract_biology_facts.py --book 9-sinf-biologiya
  python content/tools/extract_biology_facts.py --in <txt> --out-dir <facts dir> --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "biologiya"
SOURCE_NAME = "Biologiya.txt"
REFERENCE_PATH = ROOT / "biologiya" / "reference" / "vitamins.json"

PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")
SOFT_HYPHEN = "\u00ad"

SECTION_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2})\s*[-\u2013]\s*[\u00a7Ss$]\s*\.\s*(?P<title>[^\n]{0,120})"
)
CAPS_LINE = re.compile(r"^[A-Z\u0400-\u04ff\u2018\u2019\u2019\s.,'\u2013\u2014-]{3,90}$")

DEFINITION_DASH = re.compile(
    r"^(?P<term>[A-Z\u0400-\u04ff\u2018\u0410-\u044f][^.;:()\u2013\u2014]{2,48}?)\s+"
    r"[\u2013\u2014]\s+(?P<definition>[A-Z\u0400-\u04ff\u2018][^.]{25,260}\.)"
)
DEFINITION_VERB = re.compile(
    r"(?P<term>[^,.;:()\u2013\u2014]{3,70}?)\s+(?:deb\s+ataladi|deb\s+aytiladi|deyiladi|ataladi)"
)
FUNCTION_DASH = re.compile(
    r"(?P<subject>[^\u2013\u2014.;:]{3,60}?)\s+(?:ning\s+)?(?:asosiy\s+)?"
    r"(?:vazifasi|funksiyasi)\s*[\u2013\u2014:\-]\s*(?P<value>[^.]{12,220}\.)",
    re.IGNORECASE,
)
FUNCTION_VERB = re.compile(
    r"(?P<subject>[^\u2013\u2014.;:]{3,60}?)\s+(?:ning\s+)?(?:asosiy\s+)?"
    r"(?:vazifasini|funksiyasini)\s+bajaradi",
    re.IGNORECASE,
)
DISEASE_RE = re.compile(
    r"(?P<name>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,40}(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'-]{3,20}){0,2})"
    r"\s+kasallig(?:i|ining|iga|ini|ida|idan)\b",
    re.IGNORECASE,
)
ENZYME_RE = re.compile(
    r"(?P<name>[A-Za-z\u2018\u2019'\-\u2019]{4,32})\s+ferment(?:i|lari|larining|ining|lar)\b",
    re.IGNORECASE,
)
HORMONE_RE = re.compile(
    r"(?P<name>[A-Za-z\u2018\u2019'\-\u2019]{4,32})\s+gormon(?:i|lari|larining|ining|lar)\b",
    re.IGNORECASE,
)
VITAMIN_AFTER = re.compile(r"(?i)(?P<letter>B\d{1,2}|PP|[A-EK])\s+vitamin(?:i|lari|lar|ining|larining)\b")
VITAMIN_BEFORE = re.compile(r"(?i)vitamin(?:i|lar)?\s+(?P<letter>B\d{1,2}|PP|[A-EK])\b")
BIOMOLECULES = (
    "oqsillar", "oqsil", "uglevodlar", "uglevod", "lipidlar", "lipid", "yog'lar",
    "nuklein kislotalar", "nuklein kislota", "DNK", "RNK", "ATF", "fermentlar",
    "vitaminlar", "gormonlar", "aminokislotalar",
)
CLASSIFICATION_RE = re.compile(
    r"(?P<name>[A-Z\u0400-\u04ff\u2018][^.;:\u2013\u2014]{2,45}?)\s+[\u2013\u2014]\s+"
    r"(?P<group>[^.]{3,45}?(?:tipi|sinfi|guruhi|bo['\u2018]limi|oilasi|turkumi|tartibi))\b"
)
GENOTYPE = r"(?:[A-Z][A-Z]?[a-z]?){1,3}"
CROSS_RE = re.compile(rf"(?P<a>{GENOTYPE})\s*[x\u00d7\u2715]\s*(?P<b>{GENOTYPE})\b")
PROBLEM_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})-masala\.\s*")
PROBLEM_STOP = re.compile(r"\n\s*(?:Berilgan|Berilga\s*n|Yechilishi|Javob|Formulasi)\b")
ANSWER_RE = re.compile(r"Javob\s*:\s*(?P<answer>[^\n]{1,120})")
LAW_RE = re.compile(
    r"(?P<name>[A-Za-z\u0400-\u04ff\u2018\u2019'.-]+(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'.-]+){0,4}\s+"
    r"(?:qonuni|qonuniyati|qonunlari|qoidasi|nazariyasi))\b"
)
YEAR_RE = re.compile(r"(?<!\d)(?P<year>1[7-9]\d{2}|20[0-2]\d)\s*(?:-\s*)?(?:yil|yili|yilda|yillar)")
FIGURE_RE = re.compile(r"^[ \t]*(?P<num>\d{1,3})\s*-\s*rasm\b\.?\s*(?P<caption>[^\n]{0,160})")
TABLE_RE = re.compile(r"^[ \t]*(?P<num>\d{1,3})\s*-\s*jadval\b\.?\s*(?P<caption>[^\n]{0,160})")
LAB_RE = re.compile(
    r"(?:Laboratoriya ishi|Amaliy ish|Amaliy mashg['\u2018]ulot)\s*[:\u2014\u2013.\-]?\s*"
    r"(?P<title>[^.\n]{3,120})"
)
TASK_SECTION_RE = re.compile(
    r"(?im)^[ \t]*(?:savol\s+va\s+topshiriqlar|topshiriqlar|mustaqil\s+bajarish\s+uchun\s+topshiriqlar|"
    r"nazorat\s+savollari|mashqlar)\s*:?[ \t]*$"
)
NUMBERED_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})\.\s*(?P<text>[^\n]{10,320})")
KEY_TERMS_RE = re.compile(r"(?im)^[ \t]*Tayanch\s+so['\u2018]zlar\s*:?\s*(?P<terms>[^\n]{3,300})")
FEEDING_RE = re.compile(
    r"(?P<prey>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,40}(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'-]{3,20}){0,2})"
    r"\s+bilan\s+oziqlanadi",
    re.IGNORECASE,
)
HABITAT_RE = re.compile(
    r"(?P<place>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,40}(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'-]{3,20}){0,2})"
    r"\s+(?:da|ida)\s+yashaydi",
    re.IGNORECASE,
)
OPTION_LETTERS = {"\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0414": "D"}
OPTION_LETTER = r"[\u0410\u0412\u0421\u0414ABCD]"
MCQ_RE = re.compile(
    rf"(?<!\d)(?P<num>\d{{1,2}})\.\s(?P<question>[^?.]{{10,250}}[?.])\s*"
    rf"(?P<options>(?:{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}};\s*){{2,}}"
    rf"{OPTION_LETTER}\s*[).]\s*[^;.?]{{1,120}}\.?)(?=\s|$)"
)
OPTION_SPLIT = re.compile(rf";\s*(?={OPTION_LETTER}\s*[).])")
OPTION_RE = re.compile(rf"^(?P<letter>{OPTION_LETTER})\s*[).]\s*(?P<text>.+)$")

SCIENTISTS = (
    "Darvin", "Lamarck", "Mendel", "Morgan", "Paster", "Pavlov", "Mechnikov", "Boveri",
    "Sutton", "Gekkel", "Linney", "Aristotel", "Ibn Sino", "Beruniy", "Vavilov",
    "Timiryazev", "Uotson", "Krik", "Flemming", "Golji", "Virxov", "Shleyden", "Shvann",
    "Misher", "Ulisson", "Bekkerel", "Korren", "Guk", "Levenguk", "Broun", "Gertvig",
    "Chargaff", "Charga\u0439", "Koltsov", "Navashin", "Ivanovskiy", "Zabolotniy",
    "Vernadskiy", "Sukachyov", "Elton", "Shvarts", "Severtsov", "Shmalgauzen",
    "Dubinin", "Chetverikov", "Xardi", "Vaynberg", "Berg", "Kovalevskiy",
)
SCIENTIST_VERBS = (
    "kashf", "yarat", "aniqla", "taklif", "isbot", "kirit", "o\u2018rgandi", "o'rgandi",
    "nomi bilan bog", "tajriba", "ta'rifla", "tasvirlab", "asosladi", "ilmiy ish",
)

RUNNING_HEADER = re.compile(
    r"(?im)^[ \t]*(?:\d{1,3}|[IVX]{1,4}\s*(?:BOB|BO['\u2018]LIM)[^\n]{0,60}|"
    r"\d+\s*SINF[^\n]{0,40}|MUNDARIJA|[A-Z\s\u2018\u2019]{25,})[ \t]*$"
)
JUNK_MARKERS = ("....", "testmakon", "bepul darsliklar", "http", "\u00a9", "//", "eduportal", "isbn")
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//")
TERM_STOP = {
    "bunday", "bu", "shu", "shunday", "u", "ular", "hamda", "va", "yoki", "masalan",
    "ya\u2019ni", "demak", "lekin", "ammo", "shuningdek", "agar", "bunda", "unda",
    "uning", "shulardan", "mening", "onam", "lekin", "hozirgi", "taqqoslash",
    "rivojlanish", "barcha", "ayrim", "ba\u2019zi", "har", "bir", "ikki", "uch",
    "keyin", "endi", "yana", "chunki", "shu bilan",
}
SUBJECT_STOP = {
    "bajaradigan", "tuzilishi", "kelib", "chiqishi", "asosiy", "mazkur", "bu",
    "shu", "uning", "ularning", "ayrim", "barcha", "har",
}
QUESTION_START = ("qanday", "nima", "qaysi", "nechta", "nimaga", "nega", "kim")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace(SOFT_HYPHEN, "")).strip()


def load_pages(path: Path) -> list[tuple[int, str]]:
    raw = path.read_text(encoding="utf-8").replace(SOFT_HYPHEN, "")
    raw = re.sub(r"http:?/*eduportal\.uz|testmakon\.uz[^\n]*", " ", raw)
    raw = re.sub(r"(?<=[a-z\u2018\u2019'])-[ \t]*\n[ \t]*(?=[a-z\u2018\u2019'])", "", raw)
    marks = list(re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", raw))
    pages: list[tuple[int, str]] = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
        pages.append((int(mark.group(1)), raw[mark.end():end]))
    return pages


def strip_noise(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if RUNNING_HEADER.match(line):
            continue
        stripped = line.strip()
        letters = [ch for ch in stripped if ch.isalpha()]
        if len(letters) >= 10 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.85:
            continue  # section heading in caps, not a sentence
        if stripped:
            lines.append(PRIVATE_USE.sub("", line))
    return "\n".join(lines)


def sentences(page_text: str) -> list[str]:
    flat = clean(strip_noise(page_text))
    parts = re.split(r"(?<=[.!?])\s+", flat)
    return [part for part in parts if len(part) > 15]


def is_junk(text: str) -> bool:
    low = text.lower()
    return any(marker in low for marker in JUNK_MARKERS)


def is_question(sentence: str) -> bool:
    low = sentence.lower()
    return "?" in sentence or low.startswith(QUESTION_START) or bool(re.search(r"\b[a-d]\)", sentence))


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            record[key] = [clean(str(item)) for item in value if str(item).strip()]
        elif isinstance(value, bool):
            record[key] = value
        else:
            record[key] = clean(str(value))
    records.append(record)


def trim_term(term: str, max_words: int = 4) -> str:
    words = clean(term).split()
    while words and words[0].lower().strip(",.;:") in TERM_STOP:
        words.pop(0)
    if len(words) > max_words:
        words = words[-max_words:]
    return clean(" ".join(words)).strip(" ,.;:\u2014\u2013-")


BOUNDARY_WORDS = {
    "va", "yoki", "hamda", "bilan", "uchun", "deb", "esa", "ham", "kam", "dan", "ko\u2018p",
    "yordamida", "orqali", "tufayli", "asosida", "natijasida", "oqibatda", "borishida",
}
OBLIQUE_SUFFIXES = ("ning", "dan", "ga", "da", "ni", "dagi")


def term_before(sentence: str, end: int, max_words: int = 3) -> str:
    """The term is the noun phrase right before "deyiladi" / "vazifasini" markers."""
    words = [word.strip(" ,.;:()") for word in sentence[:end].split()]
    picked: list[str] = []
    for word in reversed(words):
        if not word or len(picked) >= max_words:
            break
        low = word.lower()
        if low in BOUNDARY_WORDS or low in TERM_STOP:
            break
        if len(word) > 5 and low.endswith(OBLIQUE_SUFFIXES):
            break
        if low in [p.lower() for p in picked]:
            break
        picked.insert(0, word)
    return trim_term(" ".join(picked), max_words=max_words)


LEAD_ADVERBS = {
    "masalan,", "masalan", "bunda", "bu", "shu", "shunday", "demak", "har", "bir",
    "ayrim", "ba\u2019zi", "endi", "yana", "hozir", "keyin", "shuningdek", "albatta",
}


def subject_start(sentence: str, max_words: int = 3) -> str:
    words = [word.strip(" ,.;:()") for word in sentence.split()]
    while words and words[0].lower() in LEAD_ADVERBS:
        words.pop(0)
    picked: list[str] = []
    for word in words[:max_words]:
        low = word.lower()
        if not word or low in BOUNDARY_WORDS:
            break
        picked.append(word)
    return trim_term(" ".join(picked), max_words=max_words)


def bad_term(term: str, max_words: int = 4) -> bool:
    return (
        not (3 <= len(term) <= 60)
        or len(term.split()) > max_words
        or bool(TERM_BAD.search(term))
        or term.lower() in TERM_STOP
    )


def join_heading(body: str, start: int, first: str) -> str:
    """Section titles are often split over two/three ALL-CAPS lines."""
    title = clean(first)
    lines = body[start:].splitlines()
    blanks = 0
    for line in lines:
        candidate = clean(line)
        if not candidate:
            blanks += 1
            if blanks > 2 and title:
                break
            continue
        if not CAPS_LINE.match(candidate) or candidate.endswith("."):
            break
        title = f"{title} {candidate}".strip()
        if len(title) > 110 or title.count(" ") >= 6:
            break
    return title.strip(" .;:")


def extract_sections(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in SECTION_RE.finditer(body):
            title = join_heading(body, match.end(), match.group("title"))
            if len(title) < 3 or is_junk(title):
                continue
            add(records, "section", page, match.group(0), number=match.group("num"), title=title)


VERB_ENDINGS = ("sa", "di", "gan", "ib", "dilar", "sh")


def phrase_frequencies(pages) -> Counter:
    """How often each word/phrase occurs in the book — real terms repeat, junk does not."""
    counter: Counter = Counter()
    for _page, body in pages:
        for sentence in sentences(body):
            words = [w.lower().strip(".,;:()\u00ab\u00bb\u201c\u201d\"") for w in sentence.split()]
            words = [w for w in words if w]
            for index, word in enumerate(words):
                counter[word] += 1
                if index + 1 < len(words):
                    counter[f"{word} {words[index + 1]}"] += 1
    return counter


def choose_term(sentence: str, marker_start: int, freq: Counter, min_single: int = 4,
                max_words: int = 2) -> str:
    """Prefer a repeated multi-word phrase, fall back to a frequent single noun."""
    for words_count, minimum in ((max_words, 2), (1, min_single)):
        term = term_before(sentence, marker_start, max_words=words_count)
        if not term or bad_term(term, max_words=words_count):
            continue
        words = term.lower().split()
        if words[-1].endswith(VERB_ENDINGS):
            continue
        if words_count == 1 and words[-1].endswith("lar"):
            continue  # bare plural is usually a generic noun, not a term
        if freq[term.lower()] >= minimum:
            return term
    return ""


def extract_definitions(pages, records: list[dict]) -> None:
    freq = phrase_frequencies(pages)
    for page, body in pages:
        if page < 4:  # front matter: author/contributor list, not definitions
            continue
        for sentence in sentences(body):
            if is_junk(sentence) or is_question(sentence):
                continue
            match = DEFINITION_DASH.match(sentence)
            if match:
                term = choose_term(sentence, match.end("term"), freq, max_words=3)
                if term and not re.search(r"\d", match.group("definition")[:20]):
                    add(records, "definition", page, sentence, term=term,
                        definition=clean(match.group("definition")))
                continue
            match = DEFINITION_VERB.search(sentence)
            if match:
                if len(sentence) < 40:
                    continue
                term = choose_term(sentence, match.end("term"), freq)
                if term and len(term) >= 4:
                    add(records, "definition", page, sentence, term=term, definition=sentence)


def extract_functions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = FUNCTION_DASH.search(sentence)
            if match:
                subject = trim_term(match.group("subject"), max_words=3)
                value = clean(match.group("value"))
                if not bad_term(subject, max_words=3) and len(value) >= 15:
                    key = f"{subject.lower()}:{value[:40].lower()}"
                    if key not in seen:
                        seen.add(key)
                        add(records, "function", page, sentence, subject=subject, value=value)
                continue
            match = FUNCTION_VERB.search(sentence)
            if match:
                subject = subject_start(sentence)
                if not bad_term(subject, max_words=3):
                    key = f"{subject.lower()}:{sentence[:40].lower()}"
                    if key not in seen:
                        seen.add(key)
                        add(records, "role", page, sentence, subject=subject, value=sentence)


def extract_diseases(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for match in DISEASE_RE.finditer(sentence):
                name = term_before(sentence, match.end("name"), max_words=3)
                if bad_term(name, max_words=3) or len(name) < 4:
                    continue
                if name.lower() in seen:
                    continue
                seen.add(name.lower())
                add(records, "disease", page, sentence, name=name, statement=sentence)


ENZYME_SUFFIXES = ("aza", "aza", "in", "aza")
HORMONE_NAMES = (
    "insulin", "adrenalin", "tiroksin", "somatotropin", "vazopresin", "oksitotsin",
    "testosteron", "estrogen", "progesteron", "kortizol", "glukagon", "gastrin",
    "sekretin", "melatonin", "noradrenalin", "kortikosteroid", "aldosteron",
)


def named_term_extractor(pattern: re.Pattern, kind: str, stop: set[str]):
    def accept(name: str) -> bool:
        low = name.lower()
        if kind == "hormone":
            return low in HORMONE_NAMES
        return low.endswith(ENZYME_SUFFIXES) or ("-" in name and any(ch.isupper() for ch in name))

    def extract(pages, records) -> None:
        seen: set[str] = set()
        for page, body in pages:
            for sentence in sentences(body):
                if is_junk(sentence):
                    continue
                for match in pattern.finditer(sentence):
                    name = clean(match.group("name")).strip(" .,;:")
                    if len(name) < 4 or name.lower() in stop or name.lower() in seen:
                        continue
                    if name.lower() in TERM_STOP or re.search(r"\d", name) or not accept(name):
                        continue
                    seen.add(name.lower())
                    add(records, kind, page, sentence, name=name, statement=sentence)
    extract.__name__ = f"extract_{kind}"
    return extract


ENZYME_STOP = {
    "barcha", "ayrim", "har", "bu", "lipidlar", "vitaminlari", "kationlari", "faoliyati",
    "tarkibiga", "ta'sirida", "yordamida", "hujayra", "organizm", "oqsil", "modda",
}
HORMONE_STOP = {"kabi", "belgilar", "bezlarning", "steroid", "bu", "har", "ayrim", "organizm"}


def extract_vitamins(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            for pattern in (VITAMIN_AFTER, VITAMIN_BEFORE):
                for match in pattern.finditer(sentence):
                    letter = match.group("letter").upper()
                    if letter.lower() in seen:
                        continue
                    seen.add(letter.lower())
                    add(records, "vitamin", page, sentence, letter=letter, statement=sentence)


def extract_biomolecules(pages, records: list[dict]) -> None:
    """One record per (class, page): which biomolecules a page actually discusses."""
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 35:
                continue
            low = sentence.lower()
            for name in BIOMOLECULES:
                key = f"{name.lower()}:{page}"
                if name.lower() in low and key not in seen:
                    seen.add(key)
                    add(records, "biomolecule", page, sentence, name=name, statement=sentence)
                    break


def extract_classifications(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = CLASSIFICATION_RE.match(sentence)
            if not match:
                continue
            name = trim_term(match.group("name"), max_words=3)
            group = clean(match.group("group"))
            if bad_term(name, max_words=3) or len(group) < 5:
                continue
            key = f"{name.lower()}:{group.lower()}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "classification", page, sentence, name=name, group=group)


def extract_genetics(pages, records: list[dict]) -> None:
    for page, body in pages:
        flat = clean(body)
        if not re.search(r"(?i)chatishtir|genotip|fenotip|duragay|F1|F2", flat):
            continue
        for match in CROSS_RE.finditer(flat):
            left, right = match.group("a"), match.group("b")
            if left == right:
                continue
            if len(left) < 2 and len(right) < 2:
                continue
            add(records, "genetics_problem", page, flat[max(0, match.start() - 60): match.end() + 60],
                number="", statement=flat[max(0, match.start() - 120): match.end() + 120],
                cross=f"{left} x {right}", left=left, right=right)
        for match in PROBLEM_RE.finditer(body):
            tail = body[match.end(): match.end() + 900]
            tail = re.sub(r"<<<PAGE \d+>>>", " ", tail)
            stop = PROBLEM_STOP.search(tail)
            statement = clean(tail[: stop.start()] if stop else tail[:400])
            if len(statement) < 15 or "...." in statement:
                continue
            answer = ANSWER_RE.search(body[match.end(): match.end() + 2000])
            add(records, "genetics_problem", page, statement, number=match.group("num"),
                statement=statement, cross="", left="", right="",
                answer=answer.group("answer") if answer else "")


PARTICIPLE_ENDINGS = ("gan", "kan", "qan", "ib", "dilar", "magan")
LAW_VERB_WORDS = {
    "kashf", "etgan", "qilgan", "bo\u2018lgan", "bo'lgan", "yaratgan", "aniqlagan",
    "isbotlagan", "taklif", "kiritgan", "asoslagan", "o\u2018rgangan", "o'rgangan",
    "paydo", "bo\u2018lishi", "bo'lishi", "mashhur",
}


def trim_law_name(name: str, max_words: int = 3) -> str:
    words = clean(name).split()
    while len(words) > 1 and (
        words[0].lower() in LAW_VERB_WORDS or words[0].lower().endswith(PARTICIPLE_ENDINGS)
    ):
        words.pop(0)
    if len(words) > max_words:
        words = words[-max_words:]
    return clean(" ".join(words))


def extract_laws(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40 or is_question(sentence):
                continue
            for match in LAW_RE.finditer(sentence):
                name = trim_law_name(term_before(sentence, match.end(), max_words=4))
                if bad_term(name, max_words=4) or len(name) < 10:
                    continue
                if "tayanch so" in sentence.lower() or "\u00ab" in name:
                    continue
                first = name.split()[0].lower()
                if first in TERM_STOP or first in SUBJECT_STOP:
                    continue
                if name.lower() in seen:
                    continue
                seen.add(name.lower())
                add(records, "law", page, sentence, name=name, statement=sentence)


def extract_scientists(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 45:
                continue
            low = sentence.lower()
            if "tayanch so" in low:
                continue
            if not any(verb in low for verb in SCIENTIST_VERBS):
                continue
            for scientist in SCIENTISTS:
                if re.search(rf"\b{re.escape(scientist)}\b", sentence):
                    key = f"{scientist}:{sentence[:50].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "scientist", page, sentence, name=scientist, statement=sentence)
                    break


def extract_history(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 5:
            continue  # publication data
        for sentence in sentences(body):
            low = sentence.lower()
            if is_junk(sentence) or "nashr" in low or "isbn" in low:
                continue
            match = YEAR_RE.search(sentence)
            if not match:
                continue
            key = f"{match.group('year')}:{sentence[:50].lower()}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "history", page, sentence, year=match.group("year"), statement=sentence)


def good_caption(caption: str) -> bool:
    text = clean(caption)
    if not 8 <= len(text) <= 90:
        return False
    words = text.split()
    if len(words) < 2 or len(words) > 8:
        return False
    if any(mark in text for mark in (";", ":", "=", "\u00ab", "\u00bb")):
        return False
    if any(ch.isdigit() for ch in text):
        return False
    caps_run = 0
    for word in words:  # jadval sarlavhalari ketma-ket bosh harflar bilan keladi
        caps_run = caps_run + 1 if word[:1].isupper() else 0
        if caps_run >= 3:
            return False
    return True


def collect_caption(lines: list[str], index: int, first: str, limit: int = 6) -> str:
    """Figure captions often continue on the next lines, one or two words each."""
    caption = clean(first)
    if caption.endswith(".") and len(caption) > 8:
        return caption
    for line in lines[index + 1: index + 1 + limit]:
        piece = clean(line)
        if not piece or TABLE_RE.match(piece) or FIGURE_RE.match(piece):
            break
        if len(piece) > 45 or len(piece.split()) > 5:
            break  # body text, not a caption continuation
        if len(caption) + len(piece) > 120:
            break
        caption = f"{caption} {piece}".strip()
        if piece.endswith("."):
            break
    return caption


def extract_figures_tables(pages, records: list[dict]) -> None:
    figures: set[str] = set()
    tables: set[str] = set()
    for page, body in pages:
        lines = [PRIVATE_USE.sub("", line) for line in body.splitlines()]
        for index, line in enumerate(lines):
            if is_junk(line):
                continue
            for match in FIGURE_RE.finditer(line):
                key = match.group("num")
                if key in figures:
                    continue
                figures.add(key)
                caption = collect_caption(lines, index, match.group("caption")).strip(" .;:")
                if not good_caption(caption):
                    continue
                add(records, "figure", page, f"{clean(line)} {caption}".strip(),
                    number=key, caption=caption)
            for match in TABLE_RE.finditer(line):
                key = match.group("num")
                if key in tables:
                    continue
                tables.add(key)
                caption = collect_caption(lines, index, match.group("caption")).strip(" .;:")
                if len(caption) < 6:
                    continue
                add(records, "table", page, f"{clean(line)} {caption}".strip(),
                    number=key, caption=caption)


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


def extract_tasks(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for head in TASK_SECTION_RE.finditer(body):
            pending: list[str] = []
            number = ""

            def flush() -> None:
                text = clean(" ".join(pending))
                if len(text) >= 15 and text.lower() not in seen and not is_junk(text):
                    seen.add(text.lower())
                    add(records, "task", page, text, task=text, number=number)

            for line in body[head.end():].splitlines():
                stripped = line.strip()
                match = re.match(r"^(\d{1,2})\.\s*(.+)$", stripped)
                if match:
                    flush()
                    number, pending = match.group(1), [match.group(2)]
                    continue
                if not stripped:
                    flush()
                    pending, number = [], ""
                    continue
                if pending and TASK_SECTION_RE.match(stripped):
                    flush()
                    pending, number = [], ""
                    continue
                if pending and (not pending[-1].endswith((".", "?", "!")) or stripped[:1].islower()):
                    pending.append(stripped)
                    continue
                flush()
                pending, number = [], ""
            flush()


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


def extract_experiments(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 40 or "tajriba" not in sentence.lower():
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
            low = sentence.lower()
            if is_junk(sentence) or len(sentence) < 40:
                continue
            if not re.search(r"qo['\u2018]llaniladi|ishlatiladi|foydalaniladi", low):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "application", page, sentence, statement=sentence)


def extract_feeding(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = FEEDING_RE.search(sentence)
            if not match:
                continue
            prey = trim_term(match.group("prey"), max_words=3)
            if bad_term(prey, max_words=3):
                continue
            if prey.lower() in seen:
                continue
            seen.add(prey.lower())
            add(records, "feeding", page, sentence, prey=prey, statement=sentence)


def extract_habitats(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = HABITAT_RE.search(sentence)
            if not match:
                continue
            place = trim_term(match.group("place"), max_words=3)
            if bad_term(place, max_words=3):
                continue
            if place.lower() in seen:
                continue
            seen.add(place.lower())
            add(records, "habitat", page, sentence, place=place, statement=sentence)


def extract_key_terms(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in KEY_TERMS_RE.finditer(body):
            terms = [clean(term).strip(" .,;:") for term in re.split(r",\s*", match.group("terms"))]
            terms = [term for term in terms if 3 <= len(term) <= 60]
            if len(terms) < 2:
                continue
            for term in terms:
                add(records, "key_term", page, match.group(0), term=term, topic_terms=terms)


PROCESS_RE = re.compile(
    r"(?P<name>(?:[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,30}\s+)?[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,40})"
    r"\s+jarayoni\b",
    re.IGNORECASE,
)
PROCESS_NAMES = (
    "fotosintez", "xemosintez", "transkripsiya", "translyatsiya", "reduplikatsiya",
    "mitoz", "meyoz", "diffuziya", "osmos", "fagotsitoz", "pinotsitoz", "gemoliz",
    "assimilyatsiya", "dissimilyatsiya", "glikoliz", "dissotsiatsiya", "konjugatsiya",
)
ORGANELLES = (
    "mitoxondriya", "ribosoma", "yadro", "yadrocha", "xloroplast", "plastida", "vakuola",
    "lizosoma", "Golji majmuasi", "endoplazmatik to'r", "sitoplazma", "membrana",
    "hujayra devori", "sentriola", "flagella", "kiprikcha", "sitoplazmatik membrana",
    "nukleoid", "plazmida", "xromoplast", "leykoplast", "apparat",
)


def extract_processes(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            names = [match.group("name") for match in PROCESS_RE.finditer(sentence)]
            low = sentence.lower()
            names += [name for name in PROCESS_NAMES if name in low]
            for name in names:
                name = clean(name).strip(" .,;:")
                last = name.split()[-1].lower() if name.split() else ""
                if last in PROCESS_NAMES:
                    name = last
                if len(name) < 4 or name.lower() in TERM_STOP or name.lower() in seen:
                    continue
                seen.add(name.lower())
                add(records, "process", page, sentence, name=name, statement=sentence)


def extract_organelles(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            low = sentence.lower()
            for name in ORGANELLES:
                if name.lower() in low and name.lower() not in seen:
                    seen.add(name.lower())
                    add(records, "organelle", page, sentence, name=name, statement=sentence)


EXTRACTORS = (
    extract_sections, extract_definitions, extract_functions, extract_processes,
    extract_organelles, extract_diseases,
    extract_laws, extract_scientists, extract_history, extract_figures_tables,
    extract_lab_works, extract_tasks, extract_mcqs, extract_experiments,
    extract_applications, extract_feeding, extract_habitats, extract_key_terms,
    extract_vitamins, extract_biomolecules, extract_classifications, extract_genetics,
    named_term_extractor(ENZYME_RE, "enzyme", ENZYME_STOP),
    named_term_extractor(HORMONE_RE, "hormone", HORMONE_STOP),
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


def grade_of(book: str) -> int:
    match = re.search(r"(\d{1,2})-sinf", book) or re.match(r"(\d{1,2})", book)
    return int(match.group(1)) if match else 0


def default_source(book_dir: Path) -> Path:
    candidates = [p for p in (book_dir / "source").glob("*.txt")]
    named = book_dir / "source" / SOURCE_NAME
    if named.exists():
        return named
    return candidates[0] if candidates else named


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured biology records")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="book folder, e.g. 9-sinf-biologiya")
    parser.add_argument("--in", dest="src", default="", help="textbook text (<<<PAGE n>>> format)")
    parser.add_argument("--out-dir", default="", help="facts directory (default: <book>/facts)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not args.book and not args.src:
        parser.error("either --book or --in is required")

    book_dir = ROOT / args.subject / "books" / args.book if args.book else None
    src = Path(args.src) if args.src else default_source(book_dir)
    if not src.exists():
        print(f"ERROR: text not found -> {src}", file=sys.stderr)
        return 1
    book = args.book or src.parent.parent.name
    out_dir = Path(args.out_dir) if args.out_dir else (book_dir / "facts" if book_dir else src.parent / "facts")

    pages = load_pages(src)
    if not pages:
        print(f"ERROR: no <<<PAGE n>>> markers in {src}", file=sys.stderr)
        return 1

    grouped = build(pages, book, grade_of(book))
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*.json"):  # a kind that disappeared must not linger
        if stale.name != "index.json":
            stale.unlink()
    index = {"book": book, "source": str(src), "pages": len(pages), "kinds": {}}
    for kind in sorted(grouped):
        items = grouped[kind]
        payload = {"book": book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
        index["kinds"][kind] = len(items)
        if not args.quiet:
            print(f"  {kind:18s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    if not args.quiet:
        print(f"{book}: {sum(index['kinds'].values())} records, {len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
