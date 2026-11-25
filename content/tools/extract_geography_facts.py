"""Extract structured geography records from a textbook text and its PDF tables.

Input is the `<<<PAGE n>>>` text produced by

    python content/tools/pdf_to_text.py --pdf <pdf> --subject geografiya \
        --book <book> --drop-watermark

`--drop-watermark` matters here: the site watermark is drawn as large glyphs
that land inside words, so without it the text reads "i//qtisodiyotining".
A few books still carry font artifacts the extractor repairs while loading:

    (cid:3444)  -> i      (8-sinf: 25 000 lost "i" glyphs)
    (cid:39)    -> →      (6-sinf: arrow in "okean → atmosfera")
    soft hyphen -> ""     (5-sinf: "1§" is stored as "1­§")

Tables are read from the PDF (`--pdf`) because xarita/jadval questions need
real values: a text dump merges the columns of a two-block table. Without
`--pdf` the extractor still writes every text-based kind.

Output: `<book>/facts/<kind>.json` for every record kind below.

    section      number, title, chapter     "12-§. Jahonning siyosiy xaritasi"
    definition   term, definition           "Geografik qobiq – ..."
    key_term     term, topic_terms          tayanch tushunchalar ro'yxati
    figure       number, caption            "7-rasm. ..."
    map          number, caption            rasm izohi xarita/atlas haqida
    table        number, caption
    table_row    table, caption, row_label, headers, values
    statistic    subject, value, unit       "194 ta suveren davlat"
    climate      zone, statement            iqlim mintaqasi
    region       name, statement            Yevropa, Osiyo, Markaziy Osiyo...
    process      name, statement            "urbanizatsiya jarayoni"
    history      year, statement
    application  statement                  "qo'llaniladi / foydalaniladi"
    task         task, number               savol va topshiriqlar

Usage (from testcity/):
  python content/tools/extract_geography_facts.py --book 9-sinf-... --pdf <pdf>
  python content/tools/extract_geography_facts.py --in <txt> --out-dir <facts> --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "geografiya"
SOURCE_NAME = "Geografiya.txt"

PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")
SOFT_HYPHEN = "\u00ad"
CID_FIXES = {"3444": "i", "39": "\u2192"}
CID_RE = re.compile(r"\(cid:(\d+)\)")
# The 8-sinf PDF mixes Cyrillic look-alikes into Latin words ("O‘zbеkistоnning").
HOMOGLYPHS = str.maketrans({
    "\u0430": "a", "\u0432": "b", "\u0435": "e", "\u043a": "k", "\u043c": "m",
    "\u043d": "h", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0442": "t",
    "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u0457": "i", "\u0458": "j",
    "\u0455": "s", "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K",
    "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C",
    "\u0422": "T", "\u0423": "Y", "\u0425": "X", "\u0406": "I",
})
CYRILLIC_RANGE = re.compile(r"[\u0400-\u04ff]")
WORD_RE = re.compile(r"[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]+")

SECTION_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2})\s*[-\u2013\u00ad]?\s*[\u00a7]\s*\.?\s*(?P<title>[^\n]{0,140})"
)
CHAPTER_RE = re.compile(
    r"(?m)^[ \t]*(?P<label>[IVX]{1,4}|\d{1,2})\s*[-\u2013]?\s*[Bb][Oo][Bb]\.?\s*(?P<title>[^\n]{0,120})"
)
FIGURE_RE = re.compile(
    r"^[ \t]*(?P<num>\d{1,3})\s*-\s*(?P<kind>rasm|xarita|sxema|diagramma|grafik)\b\.?\s*"
    r"(?P<caption>[^\n]{0,180})",
    re.IGNORECASE | re.MULTILINE,
)
TABLE_RE = re.compile(r"^[ \t]*(?P<num>\d{1,3})\s*-\s*jadval\b\.?\s*(?P<caption>[^\n]{0,180})",
                      re.IGNORECASE | re.MULTILINE)
NUMBERED_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})\.\s*(?P<text>[^\n]{12,400})")
TASK_START = ("qanday", "nima", "qaysi", "necha", "nimaga", "nega", "kim", "izohlang",
              "tushuntiring", "taqqoslang", "aniqlang", "tuzing", "yozing", "ayting",
              "sanang", "toping", "baholang", "tahlil", "misol", "jadval", "xarita",
              "chizing", "belgilang", "keltiring", "tavsiflang", "hisoblang", "o'rganing")

DEFINITION_DASH = re.compile(
    r"^(?P<term>[A-Z\u0400-\u04ff\u2018\u2019][^.;:()\u2013\u2014]{2,48}?)\s+"
    r"[\u2013\u2014-]\s+(?P<definition>[A-Z\u0400-\u04ff\u2018\u201c\u00ab][^.]{20,300}\.)"
)
DEFINITION_VERB = re.compile(
    r"(?P<term>[^,.;:()\u2013\u2014]{3,70}?)\s+(?:deb\s+)?"
    r"(?:ataladi|yuritiladi|nomlanadi|deyiladi)\b"
)
DEFINITION_IS = re.compile(
    r"(?P<term>[^\u2013\u2014.;:(),]{4,60}?)\s+[\u2013\u2014-]\s+bu\s+"
    r"(?P<definition>[^.]{15,300}\.)"
)
DEFINITION_DIR = re.compile(
    r"^(?P<term>[A-Z\u0400-\u04ff\u2018\u2019][^\u2013\u2014.;:(),]{2,55}?)\s+"
    r"(?P<definition>[^.]{20,280}dir)\."
)
DEFINITION_LINKS = (
    "hisoblanadi", "tizim", "majmu", "yig\u2018indi", "yig'indi", "holat",
    "jarayon", "qoida", "qonuniyat", "usul", "tarmoq", "tushuncha", "majmui",
)
YEAR_RE = re.compile(r"(?<!\d)(?P<year>1\d{3}|20[0-2]\d)(?!\d)")
APPLICATION_RE = re.compile(
    r"(?i)(qo\u2018llaniladi|qo'llaniladi|foydalaniladi|ishlatiladi|foydalanilgan)"
)
PROCESS_RE = re.compile(
    r"(?i)(?P<name>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{4,30})\s+jarayoni\b"
)
CLIMATE_ZONES = (
    "subekvatorial", "ekvatorial", "subtropik", "tropik", "subarktik", "arktik",
    "antarktik", "mo\u2018tadil", "yarim cho\u2018l", "cho\u2018l", "musson", "kontinental",
)
CLIMATE_NEAR = re.compile(
    r"(?:subekvatorial|ekvatorial|subtropik|tropik|subarktik|arktik|antarktik|"
    r"mo\u2018tadil|yarim cho\u2018l|cho\u2018l|musson|kontinental)\s+(?:iqlim|mintaqa)|"
    r"iqlim[^\n]{0,20}?(?:subekvatorial|ekvatorial|subtropik|tropik|subarktik|"
    r"arktik|antarktik|mo\u2018tadil|yarim cho\u2018l|cho\u2018l|musson|kontinental)",
    re.IGNORECASE,
)
REGIONS = (
    "Yevropa", "Osiyo", "Afrika", "Amerika", "Avstraliya", "Okeaniya", "Antarktida",
    "Markaziy Osiyo", "Shimoliy Afrika", "Lotin Amerikasi", "Janubiy Osiyo",
    "Sharqiy Osiyo", "G\u2018arbiy Osiyo", "Janubi-Sharqiy Osiyo", "Shimoliy Amerika",
    "Janubiy Amerika", "Sharqiy Yevropa", "G\u2018arbiy Yevropa", "Kavkaz", "Sibir",
    "Sahroi Kabir", "Yaqin Sharq", "Boltiqbo\u2018yi", "Skandinaviya", "Karib dengizi",
)
PROCESS_NAMES = (
    "urbanizatsiya", "migratsiya", "industriallashtirish", "integratsiya",
    "ixtisoslashuv", "ixtisoslashish", "kooperatsiya", "diversifikatsiya",
    "globallashuv", "urbanizatsiyalashuv", "sug\u2018orish", "melioratsiya",
    "rekultivatsiya", "eroziya", "deflyatsiya", "i\u2018qlimlashuv",
)
KEY_TERM_MIN_PARTS = 3
KEY_TERM_MAX_PARTS = 12
KEY_TERM_MIN_CHARS = 3
KEY_TERM_MAX_CHARS = 90
KEY_TERM_STOP_WORDS = {
    "bu", "shu", "bunday", "shunday", "va", "hamda", "yoki", "ya\u2019ni", "masalan",
    "hisoblanadi", "deyiladi", "deb", "bo\u2018lib", "bo'lib", "bor", "mavjud",
}
TERM_STOP = {
    "bunday", "bu", "shu", "shunday", "u", "ular", "hamda", "va", "yoki", "masalan",
    "ya\u2019ni", "demak", "lekin", "ammo", "shuningdek", "agar", "bunda", "unda",
    "uning", "shulardan", "hozirgi", "barcha", "ayrim", "ba\u2019zi", "har", "bir",
    "ikki", "uch", "keyin", "endi", "yana", "chunki", "natijada", "jumladan",
}
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//|\(cid")
TERM_BAD_WORDS = {"atamasi", "atama", "termini", "so\u2018zi", "so'zi", "deb", "ham",
                  "bilan", "yuritiladi", "ataladi", "deyiladi", "esa", "bo\u2018lib",
                  "bo'lib", "bo\u2018lgan", "bo'lgan", "mavjud"}
BOUNDARY_WORDS = {
    "va", "yoki", "hamda", "bilan", "uchun", "deb", "esa", "ham", "kam", "dan",
    "ko\u2018p", "yordamida", "orqali", "tufayli", "asosida", "natijasida",
}
OBLIQUE_SUFFIXES = ("ning", "dan", "ga", "da", "ni", "dagi")

# numeric statistics -------------------------------------------------------- #
SCALE = r"(?:mln|mlrd|ming|million|milliard)"
UNIT = (
    r"(?:kv\.?\s*km|km\u00b2|km2|km|ming\s*km\u00b2|ming\s*km2|mln\s*km\u00b2|"
    r"mln\s*km2|gektar|tonna|mln\s*tonna|mlrd\s*tonna|kishi|mln\s*kishi|"
    r"mlrd\s*kishi|ta|foiz|%|dollar|AQSH\s*dollari|yil|daraja|km/soat)"
)
VALUE = r"\d{1,3}(?:[ \u00a0]\d{3})*(?:[.,]\d+)?|\d+(?:[.,]\d+)?"
STAT_DASH = re.compile(
    rf"^(?P<subject>[A-Z\u0400-\u04ff\u2018\u2019][^\u2013\u2014.;:()]{{2,70}}?)\s+[\u2013\u2014-]\s+"
    rf"(?P<value>{VALUE})\s*(?P<unit>{SCALE}\s+{UNIT}|{UNIT})",
)
STAT_AFTER = re.compile(
    rf"(?P<value>{VALUE})\s*(?P<unit>{SCALE}\s+{UNIT}|{UNIT})\s+"
    rf"(?P<subject>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{{3,40}}(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{{2,20}}){{0,2}})"
)
STAT_BEFORE = re.compile(
    rf"(?P<subject>[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{{3,40}}(?:\s+[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019-]{{2,20}}){{0,2}})"
    rf"[^\d\n]{{0,25}}(?P<value>{VALUE})\s*(?P<unit>{SCALE}\s+{UNIT}|{UNIT})"
)
SUBJECT_STOP = {
    "bunday", "bu", "shu", "uning", "ularning", "barcha", "ayrim", "har", "yana",
    "shuningdek", "jumladan", "masalan", "yil", "yilda", "yillarda", "davrda",
    "bulardan", "bundan", "shundan", "jahondagi", "hozirgi", "umuman", "barchasi",
    "keyinchalik", "shunga", "bunga", "ular", "u", "ana", "mana",
}
SUBJECT_TAIL = {"mavjud", "bo\u2018lgan", "bo'lgan", "bor", "tashkil", "etadi", "etgan",
                "hisoblanadi", "edi", "ekan", "ko\u2018ra", "ko'ra", "dan", "ga", "da"}
CONJUNCTIONS = {"esa", "hamda", "va", "yana", "ham", "ammo", "lekin", "biroq"}
PARTICIPLE_TAIL = re.compile(r"(?:digan|adigan|ydigan|ilgan|olgan|gan|kan|qan)$")
SUBJECT_VERB_TAIL = re.compile(r"(?:ib|adi|ydi|di|dilar|moqda|ish|gan|kan|qan)$")
ROMAN = re.compile(r"^[IVX]{1,5}$")
ACRONYMS = {
    "BMT", "YIM", "YMM", "YAIM", "AQSH", "JAR", "BAA", "OPEK", "MDH", "YUNESKO",
    "YUNISEF", "VOZ", "MHM", "QMQ", "KIP", "MFO", "YIHM",
}


def tidy_subject(subject: str, max_words: int = 3) -> str:
    words = [w.strip(" ,.;:()\u00ab\u00bb\u201c\u201d\"") for w in clean(subject).split()]
    words = [w for w in words if w and w.lower() not in CONJUNCTIONS]
    while words and words[0].lower() in SUBJECT_STOP:
        words.pop(0)
    while words and (words[-1].lower() in SUBJECT_TAIL
                     or words[-1].lower() in CONJUNCTIONS
                     or PARTICIPLE_TAIL.search(words[-1].lower())):
        words.pop()
    if len(words) > max_words:
        words = words[-max_words:]
    if any(SUBJECT_VERB_TAIL.search(word.lower()) for word in words[1:]):
        return ""  # "bosqichdan o‘tib": a clause, not a subject
    term = clean(" ".join(words)).strip(" ,.;:\u2014\u2013-")
    if len(words) == 1 and (len(term) < 4 or SUBJECT_VERB_TAIL.search(term.lower())):
        return ""
    if len(words) == 1 and re.search(r"(?:si|i|ning|dagi|lari)$", term.lower()):
        return ""  # "asari", "maydoni" — a fragment, not a subject
    return term


def definition_term(sentence: str, max_words: int = 4) -> str:
    """Leading noun phrase of "X ... dir." — stop at the first oblique/verb word."""
    picked: list[str] = []
    for word in clean(sentence).split():
        core = word.strip(" ,.;:()\u00ab\u00bb\u201c\u201d\"")
        if not core:
            break
        if picked and (core.lower() in BOUNDARY_WORDS
                       or core.lower().endswith(OBLIQUE_SUFFIXES)
                       or PARTICIPLE_TAIL.search(core.lower())):
            break
        picked.append(core)
        if len(picked) >= max_words:
            break
    return trim_term(" ".join(picked), max_words=max_words)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace(SOFT_HYPHEN, "")).strip()


def latinize_homoglyphs(text: str) -> str:
    """Fix Cyrillic look-alikes only inside words that already contain Latin letters."""

    def fix(match: re.Match) -> str:
        word = match.group(0)
        if not re.search(r"[A-Za-z]", word):
            return word
        return word.translate(HOMOGLYPHS)

    return WORD_RE.sub(fix, text)


def fix_artifacts(text: str) -> str:
    text = PRIVATE_USE.sub("", text)
    text = text.replace(SOFT_HYPHEN, "").replace("\r\n", "\n").replace("\r", "\n")
    text = CID_RE.sub(lambda m: CID_FIXES.get(m.group(1), ""), text)
    text = latinize_homoglyphs(text)
    text = re.sub(r"(?<=[a-z\u2018\u2019'])-[ \t]*\n[ \t]*(?=[a-z\u2018\u2019'])", "", text)
    return text


def load_pages(path: Path) -> list[tuple[int, str]]:
    raw = fix_artifacts(path.read_text(encoding="utf-8"))
    marks = list(re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", raw))
    pages: list[tuple[int, str]] = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
        pages.append((int(mark.group(1)), raw[mark.end():end]))
    return pages


def is_decoration(line: str) -> bool:
    """Ornament copies of a heading are one scrambled token ("ihsinaljovir")."""
    tokens = line.split()
    if len(tokens) != 1:
        return False
    token = tokens[0]
    if len(token) < 2 or len(token) > 18 or token.isdigit():
        return False
    return not token.endswith((".", ":", "?", "!", "\u2026"))


def strip_noise(text: str) -> str:
    lines = []
    for line in text.splitlines():
        stripped = PRIVATE_USE.sub("", line).strip()
        if not stripped or re.fullmatch(r"\d{1,3}", stripped):
            continue
        if is_decoration(stripped):
            continue
        letters = [ch for ch in stripped if ch.isalpha()]
        if len(letters) >= 12 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.9:
            continue  # running header / chapter label
        lines.append(stripped)
    return "\n".join(lines)


NUMBER_TOKEN = re.compile(r"^[\d\u00a0 .,%-]+$")


def looks_like_table_dump(sentence: str) -> bool:
    tokens = sentence.split()
    if len(tokens) < 8:
        return False
    numeric = sum(1 for token in tokens if NUMBER_TOKEN.match(token))
    return numeric >= 5 and numeric / len(tokens) >= 0.35


def sentences(page_text: str) -> list[str]:
    flat = clean(strip_noise(page_text))
    parts = re.split(r"(?<=[.!?])\s+", flat)
    kept = []
    for part in parts:
        if len(part) <= 15 or looks_like_table_dump(part):
            continue
        if part.rstrip().endswith("-"):
            continue  # a word split over a column/page boundary
        kept.append(part)
    return kept


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            record[key] = [clean(str(item)) for item in value if str(item).strip()]
        else:
            record[key] = clean(str(value))
    records.append(record)


def trim_term(term: str, max_words: int = 3) -> str:
    words = clean(term).split()
    while words and words[0].lower().strip(",.;:()\u00ab\u00bb\u201c\u201d\"") in TERM_STOP:
        words.pop(0)
    if len(words) > max_words:
        words = words[-max_words:]
    return clean(" ".join(words)).strip(" ,.;:\u2014\u2013-")


def term_before(sentence: str, end: int, max_words: int = 3) -> str:
    words = [word.strip(" ,.;:()\u00ab\u00bb\u201c\u201d\"") for word in sentence[:end].split()]
    picked: list[str] = []
    for word in reversed(words):
        if not word or len(picked) >= max_words:
            break
        if word.lower() in TERM_STOP:
            break
        picked.insert(0, word)
    return trim_term(" ".join(picked), max_words=max_words)


def bad_term(term: str, max_words: int = 4) -> bool:
    words = term.split()
    return (
        not (3 <= len(term) <= 70)
        or not 1 <= len(words) <= max_words
        or bool(TERM_BAD.search(term))
        or term.lower() in TERM_STOP
        or words[0].lower() in SUBJECT_STOP
        or any(word.lower().strip(",.;:()") in TERM_BAD_WORDS for word in words)
    )


def tidy_title(title: str) -> str:
    """Small-caps styling scrambles case ("GEoGRafiya fani va uninG ...")."""
    title = clean(title).strip(" .;:\u2014\u2013")
    words = title.split()
    odd = [w for w in words if re.search(r"[A-Z]", w[1:]) and re.search(r"[a-z]", w)]
    if len(odd) < 2:
        return title
    tidied = []
    for word in words:
        core = word.strip(".,;:!?()\u00ab\u00bb\"\u201c\u201d")
        if re.fullmatch(r"[A-Z\u0400-\u04ff\u2018\u2019'\u2019-]{2,}", core):
            tidied.append(word)
        elif word:
            tidied.append(word[:1].upper() + word[1:].lower())
    return " ".join(tidied)


def join_heading(body: str, end: int, first: str) -> str:
    title = clean(first)
    lines = body[end:].splitlines()
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    while index < len(lines):
        piece = clean(lines[index])
        index += 1
        if not piece:
            break
        if len(piece) > 70 or piece.endswith(".") or SECTION_RE.match(piece) \
                or FIGURE_RE.match(piece) or TABLE_RE.match(piece):
            break
        if "," in piece or len(piece.split()) > 6:
            break  # body text, not a wrapped title
        title = f"{title} {piece}"
        if len(title.split()) >= 12:
            break
    return tidy_title(title)


def join_chapter(body: str, match: re.Match) -> str:
    """Chapter titles wrap over two/three ALL-CAPS lines, with blank gaps between."""
    title = clean(match.group("title"))
    blanks = 0
    appends = 0
    for line in body[match.end():].splitlines()[:10]:
        piece = clean(line)
        if not piece:
            blanks += 1
            if blanks > 3:
                break
            continue
        if len(piece) > 45 or not piece.isupper() or appends >= 2:
            break
        title = f"{title} {piece}"
        appends += 1
        blanks = 0
    return tidy_title(f"{match.group('label').upper()} BOB. {title}")


def chapter_by_page(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    chapters: list[tuple[int, str]] = []
    for page, body in pages:
        for match in CHAPTER_RE.finditer(body):
            label = join_chapter(body, match)
            if not chapters or chapters[-1][1] != label:
                chapters.append((page, label))
    return chapters


def chapter_for(page: int, chapters: list[tuple[int, str]]) -> str:
    label = ""
    for start, chapter in chapters:
        if start <= page:
            label = chapter
        else:
            break
    return label


def extract_sections(pages, records: list[dict]) -> None:
    chapters = chapter_by_page(pages)
    for page, body in pages:
        for match in SECTION_RE.finditer(body):
            title = join_heading(body, match.end(), match.group("title"))
            if len(title) < 4 or TERM_BAD.search(title):
                continue
            number = match.group("num")
            if title.lower().startswith(number):
                continue
            add(records, "section", page, match.group(0), number=number,
                title=sentence_case(title),
                chapter=chapter_for(page, chapters), marker="\u00a7")


def sentence_case(title: str) -> str:
    """Printed headings are ALL CAPS; keep acronyms, Roman numerals and digits."""
    if not title.isupper():
        return title
    words = []
    for index, word in enumerate(title.split()):
        core = word.strip(".,;:!?()\u00ab\u00bb\"\u201c\u201d")
        if ROMAN.fullmatch(core) or core in ACRONYMS or any(ch.isdigit() for ch in core) \
                or len(core) <= 1:
            words.append(word)
        elif word:
            lowered = word.lower()
            words.append(lowered[:1].upper() + lowered[1:] if index == 0 else lowered)
    return " ".join(words)


UNMARKED_SKIP = ("BOB", "NASHRIYOT", "KOMPANIYA", "TAHRIRIYAT", "MUNDARIJA",
                 "M U N D A R I J A", "ISBN", "M U A L L I F", "MUALLLIF")


def heading_candidate(line: str, allow_single: bool = False) -> bool:
    if not 8 <= len(line) <= 80 or line.endswith((".", "?", "!")) or "...." in line:
        return False
    if len(line.split()) < (1 if allow_single else 2) or "," in line \
            or re.search(r"\d{2,}", line):
        return False
    if allow_single and (not line.isupper() or len(line) < 5):
        return False
    if any(marker in line.upper() for marker in UNMARKED_SKIP):
        return False
    letters = [ch for ch in line if ch.isalpha()]
    return len(letters) >= 8 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.9


def extract_unmarked_sections(pages, records: list[dict]) -> None:
    """Books without "N-§" print (8-sinf) still open a topic with ALL-CAPS headings.

    The ordinal is the position in the book, not a printed number, so the record
    keeps `marker=""` and no "N-§" question is built from it.
    """
    if any(record["kind"] == "section" for record in records):
        return
    for page, body in pages:
        if page < 4:
            continue  # title page, imprint, "how to use the book"
        lines = [clean(line) for line in body.splitlines()]
        lines = [line for line in lines if line][:8]
        for index, line in enumerate(lines):
            if is_decoration(line) or not heading_candidate(line):
                continue
            parts = [line]
            for follow in lines[index + 1:]:
                if len(parts) >= 3 or not heading_candidate(follow, allow_single=True):
                    break
                parts.append(follow)
            title = sentence_case(" ".join(parts).strip(" .;:"))
            number = str(sum(1 for record in records if record["kind"] == "section") + 1)
            add(records, "section", page, f"{title} ({page}-bet)", number=number,
                title=title, chapter="", marker="")
            break


def extract_definitions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue  # publication data
        for sentence in sentences(body):
            if "?" in sentence:
                continue
            match = DEFINITION_VERB.search(sentence)
            if match and len(sentence) >= 40:
                term = term_before(sentence, match.end("term"), max_words=2)
                if not bad_term(term, max_words=2) and not re.search(
                        r"(?:lanishi|ish|rivojlanishi|lanish)$", term.lower()):
                    if term.lower() not in seen and not (
                            YEAR_RE.search(sentence) and "nomlanadi" in sentence.lower()):
                        seen.add(term.lower())
                        add(records, "definition", page, sentence, term=term,
                            definition=clean(sentence))
                continue
            match = DEFINITION_IS.match(sentence) or DEFINITION_DASH.match(sentence)
            if match:
                term = trim_term(match.group("term"), max_words=3)
                definition = clean(match.group("definition"))
                if bad_term(term) or not 25 <= len(definition) <= 300:
                    continue
                if re.search(r"\d", term) or len(definition.split()) < 4:
                    continue
                if term.lower() in seen:
                    continue
                seen.add(term.lower())
                add(records, "definition", page, sentence, term=term, definition=definition)
                continue
            match = DEFINITION_DIR.match(sentence)
            if match:
                term = definition_term(sentence)
                if bad_term(term) or term.lower() in seen or len(term) < 4:
                    continue
                if not any(link in sentence.lower() for link in DEFINITION_LINKS):
                    continue
                seen.add(term.lower())
                add(records, "definition", page, sentence, term=term,
                    definition=clean(sentence))


def extract_key_terms(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in SECTION_RE.finditer(body):
            tail = body[match.end():].splitlines()
            block = ""
            for line in tail:
                piece = clean(line)
                if not piece:
                    if block:
                        break
                    continue
                if block and piece.endswith((".", "?", "!")):
                    block = f"{block} {piece}".strip()
                    break
                block = f"{block} {piece}".strip()
                if len(block) > 600:
                    break
            if block.count(",") < KEY_TERM_MIN_PARTS - 1:
                continue
            parts = [clean(part) for part in block.split(",")]
            terms = []
            for part in parts:
                part = re.sub(r"^[\u2013\u2014-]\s*", "", part).strip(" .;:")
                words = part.split()
                if not (KEY_TERM_MIN_CHARS <= len(part) <= KEY_TERM_MAX_CHARS) or not words:
                    continue
                if len(words) > 5 or part.lower() in KEY_TERM_STOP_WORDS:
                    continue
                if APPLICATION_RE.search(part) or re.search(r"(?:adi|gan|ib|dilar)\b", part) \
                        and len(words) > 2:
                    continue
                terms.append(part)
            if not (KEY_TERM_MIN_PARTS <= len(terms) <= KEY_TERM_MAX_PARTS):
                continue
            for term in terms:
                add(records, "key_term", page, block, term=term, topic_terms=terms)


def next_lines(body: str, end: int, limit: int = 4) -> list[str]:
    """Following non-empty lines after a caption/heading marker."""
    lines = body[end:].splitlines()
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    return [clean(line) for line in lines[index:index + limit]]


def collect_caption(body: str, end: int, first: str, limit: int = 4) -> str:
    """Figure captions are inline in these books; only a tiny tail is worth appending.

    The body column can interleave with the caption column, so appending anything
    longer than a couple of words splices unrelated text into the caption.
    """
    caption = clean(first).strip(" .;:").rstrip(" \u2013\u2014-")
    if len(caption.split()) >= 3:
        return tidy_title(caption)
    for piece in next_lines(body, end, limit):
        if not piece:
            break
        if FIGURE_RE.match(piece) or TABLE_RE.match(piece) or SECTION_RE.match(piece):
            break
        if piece.count(",") or len(piece.split()) > 4:
            continue
        caption = f"{caption} {piece}".strip(" .;:")
        break
    return tidy_title(caption)


def table_caption(body: str, end: int, first: str) -> str:
    """A table caption sits on the line below the "N-jadval" marker."""
    caption = clean(first).strip(" .;:")
    if caption:
        return tidy_title(caption)
    candidates = next_lines(body, end, 3)
    if not candidates:
        return ""
    caption = candidates[0].strip(" .;:")
    if len(caption.split()) < 4 and len(candidates) > 1:
        follow = candidates[1]
        if follow and len(follow) < 90 and not follow.endswith("."):
            caption = f"{caption} {follow}".strip(" .;:")
    return tidy_title(caption)


SENTENCE_CAPTION_START = ("bu ", "shu ", "agar ", "uning ", "bunday ", "demak", "ammo ")
CAPTION_TAIL_BAD = {"uchun", "bilan", "va", "hamda", "dan", "ga", "da", "ning", "esa",
                    "ham", "yoki", "kabi", "sifatida"}


def good_caption(caption: str) -> bool:
    caption = caption.strip()
    if not 8 <= len(caption) <= 110:
        return False
    words = caption.split()
    if len(words) < 2 or len(words) > 10:
        return False
    if any(mark in caption for mark in ("=", "/", "(cid")):
        return False
    if caption.endswith(".") or caption.lower().startswith(SENTENCE_CAPTION_START):
        return False
    if "," in caption and len(words) > 7:
        return False
    last = words[-1].strip(".,;:()").lower()
    if last in CAPTION_TAIL_BAD or PARTICIPLE_TAIL.search(last):
        return False  # a wrapped caption whose rest landed in the body column
    return True


def strip_caption_noise(caption: str) -> str:
    caption = tidy_title(caption.strip(" .;:"))
    return re.sub(r"\s+\d{1,3}$", "", caption).strip(" .;:")


def extract_figures_tables(pages, records: list[dict]) -> None:
    figures: set[str] = set()
    tables: set[str] = set()
    for page, body in pages:
        for match in FIGURE_RE.finditer(body):
            key = match.group("num")
            if key in figures:
                continue
            figures.add(key)
            caption = strip_caption_noise(collect_caption(body, match.end(), match.group("caption")))
            if not good_caption(caption):
                continue
            kind = "map" if re.search(r"(?i)xarita|atlas", caption) else "figure"
            add(records, kind, page, f"{key}-rasm. {caption}", number=key, caption=caption)
        for match in TABLE_RE.finditer(body):
            key = match.group("num")
            if key in tables:
                continue
            tables.add(key)
            caption = strip_caption_noise(table_caption(body, match.end(), match.group("caption")))
            if not good_caption(caption):
                continue
            add(records, "table", page, f"{key}-jadval. {caption}", number=key,
                caption=caption)


def normalize_stat_unit(unit: str) -> str:
    unit = clean(unit).lower()
    unit = unit.replace("kv. km", "km\u00b2").replace("kv.km", "km\u00b2")
    unit = unit.replace("km2", "km\u00b2")
    unit = re.sub(r"\bariza\b.*$", "", unit)
    return unit


def extract_statistics(pages, records: list[dict]) -> None:
    seen: set[tuple[int, str, str]] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if len(sentence) < 30:
                continue
            for pattern in (STAT_DASH, STAT_AFTER, STAT_BEFORE):
                for match in pattern.finditer(sentence):
                    subject = tidy_subject(match.group("subject"), max_words=3)
                    if bad_term(subject, max_words=3):
                        continue
                    value = clean(match.group("value"))
                    unit = normalize_stat_unit(match.group("unit"))
                    if not unit or len(value) > 12:
                        continue
                    key = (page, value, unit)
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "statistic", page, sentence, subject=subject, value=value,
                        unit=unit)
                    break


def extract_climate(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            if "iqlim" not in low or not CLIMATE_NEAR.search(sentence):
                continue
            zone = next((name for name in CLIMATE_ZONES if name in low), "")
            if not zone or zone in seen:
                continue
            seen.add(zone)
            add(records, "climate", page, sentence, zone=zone, statement=sentence)


def extract_regions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue
        for sentence in sentences(body):
            for name in REGIONS:
                if name.lower() not in sentence.lower() or name.lower() in seen:
                    continue
                seen.add(name.lower())
                add(records, "region", page, sentence, name=name, statement=sentence)


def extract_processes(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            low = sentence.lower()
            names = [clean(m.group("name")).strip(" ,.;:") for m in PROCESS_RE.finditer(sentence)]
            names += [name for name in PROCESS_NAMES
                      if re.search(rf"\b{re.escape(name)}\b", low)]
            for name in names:
                last = name.split()[-1].lower() if name.split() else ""
                if last in PROCESS_NAMES:
                    name = last
                if len(name) < 5 or name.lower() in seen or bad_term(name, max_words=2):
                    continue
                seen.add(name.lower())
                add(records, "process", page, sentence, name=name, statement=sentence)


DATA_YEAR_MARKERS = (
    "holatiga ko\u2018ra", "holatiga ko'ra", "ma\u2019lumotlariga ko\u2018ra",
    "ma'lumotlariga ko'ra", "hisobida", "bo\u2018yicha", "bo'yicha", "statistik",
)


def extract_history(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue
        for sentence in sentences(body):
            low = sentence.lower()
            if "yil" not in low or "nashr" in low or "isbn" in low:
                continue
            if any(marker in low for marker in DATA_YEAR_MARKERS):
                continue
            match = YEAR_RE.search(sentence)
            if not match:
                continue
            key = f"{match.group('year')}:{sentence[:60].lower()}"
            if key in seen:
                continue
            seen.add(key)
            add(records, "history", page, sentence, year=match.group("year"),
                statement=sentence)


def extract_applications(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if len(sentence) < 40 or "?" in sentence or not APPLICATION_RE.search(sentence):
                continue
            key = sentence[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "application", page, sentence, statement=sentence)


def looks_like_task(text: str) -> bool:
    low = text.lower().strip()
    return low.endswith("?") or low.startswith(TASK_START) or "?" in text


def extract_tasks(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for match in NUMBERED_RE.finditer(body):
            text = clean(match.group("text"))
            if not looks_like_task(text) or "...." in text:
                continue
            key = text[:60].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "task", page, text, task=text, number=match.group("num"))


# --------------------------------------------------------------------------- #
# PDF tables (--pdf)
# --------------------------------------------------------------------------- #
def cell_text(value: str | None) -> str:
    if not value:
        return ""
    text = fix_artifacts(str(value))
    text = re.sub(r"^[\s\w.,:;/\-]{0,4}\n(?=[A-Z\u0400-\u04ff\u2018])", "", text)
    return clean(text)


def numeric_value(text: str) -> str:
    match = re.fullmatch(r"\d{1,3}(?:[ \u00a0]\d{3})*(?:[.,]\d+)?|\d+(?:[.,]\d+)?",
                         text.strip())
    return clean(text) if match else ""


def extract_table_rows(pdf_path: Path, pages: list[tuple[int, str]],
                       records: list[dict]) -> None:
    captions: dict[int, list[str]] = {}
    for page, body in pages:
        found = []
        for match in TABLE_RE.finditer(body):
            caption = table_caption(body, match.end(), match.group("caption"))
            found.append((match.group("num"), caption))
        captions[page] = found

    with pdfplumber.open(str(pdf_path)) as pdf:
        total = len(pdf.pages)
        for page, _body in pages:
            if not 1 <= page <= total:
                continue
            try:
                pdf_page = pdf.pages[page - 1].filter(
                    lambda obj: not (obj.get("object_type") == "char"
                                     and (obj.get("size") or 0) >= 20))
                tables = pdf_page.extract_tables() or []
            except Exception as exc:  # a broken page must not abort the book
                print(f"page {page}: {exc}", file=sys.stderr)
                continue
            markers = captions.get(page, [])
            for index, table_rows in enumerate(tables):
                number, caption = markers[index] if index < len(markers) else ("", "")
                if not number and not caption:
                    continue  # no printed "N-jadval" marker: the table cannot be cited
                clean_rows = [[cell_text(cell) for cell in row] for row in table_rows]
                clean_rows = [row for row in clean_rows if any(row)]
                if len(clean_rows) < 3:
                    continue
                header = clean_rows[0]
                if not any(numeric_value(cell) for cell in header[1:]):
                    header = [cell for cell in clean_rows[0]]
                for row in clean_rows[1:]:
                    if not any(numeric_value(cell) for cell in row):
                        continue
                    label = next((cell for cell in row
                                  if cell and not numeric_value(cell)), row[0])
                    values = [numeric_value(cell) or cell for cell in row]
                    headers = [header[i] if i < len(header) else "" for i in range(len(row))]
                    title = f"{number}-jadval. {caption}".strip(". ")
                    add(records, "table_row", page,
                        f"{title} | {label}: " + ", ".join(v for v in values if v),
                        table=number, caption=caption, row_label=label,
                        headers=headers, values=values)


TEXT_EXTRACTORS = (
    extract_sections, extract_unmarked_sections, extract_definitions, extract_key_terms,
    extract_figures_tables, extract_statistics, extract_climate, extract_regions,
    extract_processes, extract_history, extract_applications, extract_tasks,
)


def build(pages, book: str, grade: int, pdf: Path | None = None) -> dict[str, list[dict]]:
    records: list[dict] = []
    for extractor in TEXT_EXTRACTORS:
        extractor(pages, records)
    if pdf is not None:
        extract_table_rows(pdf, pages, records)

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
    named = book_dir / "source" / SOURCE_NAME
    if named.exists():
        return named
    candidates = sorted((book_dir / "source").glob("*.txt"))
    return candidates[0] if candidates else named


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured geography records")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="book folder, e.g. 9-sinf-...")
    parser.add_argument("--in", dest="src", default="", help="textbook text (<<<PAGE n>>>)")
    parser.add_argument("--out-dir", default="", help="facts directory (default: <book>/facts)")
    parser.add_argument("--pdf", default="", help="source PDF for table rows (jadval savollari)")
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
    out_dir = Path(args.out_dir) if args.out_dir else (
        book_dir / "facts" if book_dir else src.parent.parent / "facts")

    pages = load_pages(src)
    if not pages:
        print(f"ERROR: no <<<PAGE n>>> markers in {src}", file=sys.stderr)
        return 1
    pdf = Path(args.pdf) if args.pdf else None
    if pdf is not None and not pdf.exists():
        print(f"ERROR: PDF not found -> {pdf}", file=sys.stderr)
        return 1

    grouped = build(pages, book, grade_of(book), pdf)
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*.json"):  # a kind that disappeared must not linger
        if stale.name != "index.json":
            stale.unlink()
    index = {"book": book, "source": str(src), "pages": len(pages),
             "pdf_tables": bool(pdf), "kinds": {}}
    for kind in sorted(grouped):
        items = grouped[kind]
        payload = {"book": book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
        index["kinds"][kind] = len(items)
        if not args.quiet:
            print(f"  {kind:14s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    if not args.quiet:
        print(f"{book}: {sum(index['kinds'].values())} records, "
              f"{len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
