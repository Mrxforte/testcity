"""Extract structured Uzbek-language records from an "Ona tili" textbook.

Input is the `<<<PAGE n>>>` text produced by

    python content/tools/pdf_to_text.py --pdf <pdf> --subject ona-tili \
        --book <book> --drop-watermark --repair-glyphs

`--repair-glyphs` matters here: these books draw false-bold headings twice
("2200--mmaasshhqq") and carry phantom spaces inside "fi"/"fl" ligatures
("grafi ka"), so the extractor expects the repaired text.

Output: `<book>/facts/<kind>.json` for every record kind below.

    section      number, title, chapter     "FONETIKA, GRAFIKA" / "7-dars. ..."
    definition   term, definition           "Orfoepiya – to'g'ri talaffuz qoidalari ..."
    rule         statement, box             "BILIB OLING." / "ESDA SAQLANG." qoidalari
    exercise     number, task               "103-mashq. Matnni o'qing ..."
    task         number, task               "1-topshiriq. Berilgan ..."
    question     number, question           "1.O'timli fe'llar deb nimaga aytiladi?"
    example      marker, text               "Namuna: ish+chi+lar+imiz"
    history      year, statement            til tarixiga oid yil

Usage (from testcity/):
  python content/tools/extract_ona_tili_facts.py --book 5-sinf-ona-tili
  python content/tools/extract_ona_tili_facts.py --in <txt> --out-dir <facts> --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "ona-tili"
SOURCE_NAME = "Ona_tili.txt"

SOFT_HYPHEN = "\u00ad"
CID_RE = re.compile(r"\(cid:\d+\)")
PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")

HEADER_RE = re.compile(r"(?i)^ona\s+tili\s+\d{1,2}\s*-\s*sinf$")
JUNK_RE = re.compile(
    r"(?i)isbn|uo[\u2018\u2019']?k\b|\u00a9|barcode|shtrix|nashriyot|toshkent\s*[-\u2013\u2014]?\s*\d{4}"
    r"|darslik|respublikasi|vazirligi|maktablarining|shartli belgilar"
)
# These four books came from a font whose ToUnicode table maps Latin glyphs to
# Latin-1 code points, so the body reads "qo‘shimñhalari", "gaðlar", "NISBAÒI".
FONT_FIXES = str.maketrans({
    "\u00c0": "A", "\u00c5": "H", "\u00cc": "M", "\u00cd": "H", "\u00ce": "O",
    "\u00d1": "C", "\u00d2": "T", "\u00d5": "X",
    "\u00e0": "a", "\u00e5": "e", "\u00ea": "k", "\u00ee": "o", "\u00f0": "p",
    "\u00f1": "c", "\u0131": "i",
})
# 11-sinf marks stress with an acute accent ("diréktor"); Uzbek writes it plain.
ACCENT_FIXES = str.maketrans("\u00e1\u00e9\u00ed\u00f3\u00fa", "aeiou")
BROKEN_GLYPHS = set("\u00a4\u00a5\u00a9\u00b3\u00b4\u00b5\u00b8\u00b9\u00bd\u00c1\u00c4\u00c8"
                    "\u00d0\u00d4\u00d8\u00e1\u00e2\u00e3\u00e4\u00e6\u00e7\u00e8\u00e9"
                    "\u00eb\u00ec\u00ed\u00ef\u00f2\u00f3\u00f4\u00f7\u00f8\u00ff")
CHAPTER_RE = re.compile(
    r"(?m)^[ \t]*(?P<label>[IVX]{1,4})\s*[-\u2013]?\s*(?i:fasl)\b\.?\s*(?P<title>[^\n]{0,140})"
)
DARS_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2})\s*[-\u2013]\s*(?i:dars)\b\.?\s*(?P<title>[^\n]{0,140})"
)
MAVZU_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2})\s*[-\u2013]\s*(?i:mavzu)\b\.?\s*(?P<title>[^\n]{0,140})"
)
EXERCISE_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2}(?:\.\d{1,2})?)\s*[-\u2013]\s*(?i:mashq)\b\.?\s*(?P<text>[^\n]*)$"
)
TASK_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2}(?:\.\d{1,2})?)\s*[-\u2013]\s*(?i:topshiriq)\b\.?\s*(?P<text>[^\n]*)$"
)
NOTE_RE = re.compile(r"(?m)^[ \t]*(?P<box>bilib oling|esda saqlang)\b\.?\s*")
NOTE_PREFIX_RE = re.compile(r"(?i)^(bilib oling|esda saqlang)\b\.?\s*")
EXAMPLE_RE = re.compile(r"(?m)^[ \t]*(?P<marker>namuna|misol)\s*:\s*(?P<text>[^\n]*)$", re.IGNORECASE)
REVIEW_RE = re.compile(
    r"(?m)^[ \t]*(?:mustahkamlash uchun\s+)?(?i:savol\s+va\s+topshiriqlar)\s*:?\s*$"
)
NUMBERED_RE = re.compile(r"(?m)^[ \t]*(?P<num>\d{1,2})[.)]\s+(?P<text>\S[^\n]{8,400})$")
BLOCK_BREAK_RE = re.compile(
    r"(?i)^(?:\d{1,2}(?:\.\d{1,2})?\s*[-\u2013]\s*(?:mashq|topshiriq|masala|dars|mavzu)\b"
    r"|(?:bilib oling|esda saqlang)\b"
    r"|(?:mustahkamlash uchun\s+)?savol\s+va\s+topshiriqlar\b"
    r"|namuna\s*:?)"
)

DEFINITION_DASH = re.compile(
    r"^(?P<term>[A-Z\u0400-\u04ff\u2018\u2019][^.;:()\u2013\u2014]{2,60}?)\s+"
    r"(?:[\u2013\u2014]|-(?=\s))\s+(?P<definition>[^?]{25,320}\.)\s*$"
)
DEFINITION_VERB = re.compile(
    r"(?P<term>[^,.;:()\u2013\u2014]{3,90}?)\s+(?:deb\s+)?"
    r"(?P<verb>ataladi|deyiladi|sanaladi|sanlanadi|nomlanadi|yuritiladi|hisoblanadi)\b"
)
DEFINITION_DIR = re.compile(
    r"^(?P<body>.{20,240}?)\s+(?P<term>[A-Za-z\u0400-\u04ff\u2018\u2019']{3,40}dir)\.\s*$"
)
RULE_MARKERS = (
    "yoziladi", "yozilmaydi", "qo\u2018llanadi", "qo'llanadi", "qo\u2018llanmaydi",
    "qo'llanmaydi", "talaffuz qilinadi", "ifodalanadi", "belgilanadi", "ajratiladi",
    "qo\u2018shiladi", "qo'shiladi", "qo\u2018shilmaydi", "qo'shilmaydi", "tushiriladi",
    "ko\u2018chiriladi", "ko'chiriladi", "qo\u2018yiladi", "qo'yiladi", "ishlatiladi",
    "bo\u2018linadi", "bo'linadi", "bo\u2018linmaydi", "bo'linmaydi", "yasaladi",
    "hosil qilinadi", "talab etiladi", "rioya qilinadi",
)
TERM_STOP = {
    "bunday", "bu", "shu", "shunday", "u", "ular", "ularning", "uning", "hamda", "va",
    "yoki", "masalan", "ya\u2019ni", "demak", "lekin", "ammo", "shuningdek", "agar",
    "bunda", "unda", "hozirgi", "barcha", "ayrim", "ba\u2019zi", "har", "bir", "ikki",
    "uch", "keyin", "endi", "yana", "chunki", "natijada", "jumladan", "quyidagi",
    "yuqoridagi", "berilgan", "ushbu", "ana", "mana", "shuning", "bilan",
    "shunchalik", "qanchalik", "nisbatan", "asosiy", "pirovard", "aynan", "faqat",
    "juda", "eng", "har", "boshqa", "bo\u2018lim", "bo'lim",
}
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//|\(cid")
TERM_TAIL_BAD = re.compile(
    r"(?:digan|adigan|ydigan|ilgan|olgan|gan|kan|qan|ishi|ish|sh|dir|mi|si)$"
)
BOUNDARY_WORDS = {
    "va", "yoki", "hamda", "bilan", "uchun", "deb", "esa", "ham", "kam", "dan",
    "ko\u2018p", "ko'p", "yordamida", "orqali", "tufayli", "asosida", "natijasida",
    "bo\u2018lgan", "bo'lgan", "bo\u2018lib", "bo'lib", "ega", "qaratilgan",
}
OBLIQUE_SUFFIXES = ("ning", "dan", "ga", "da", "ni", "dagi")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace(SOFT_HYPHEN, "")).strip()


def fix_artifacts(text: str) -> str:
    text = text.replace(SOFT_HYPHEN, "").replace("\r\n", "\n").replace("\r", "\n")
    text = CID_RE.sub("", text)
    # a word split over a line keeps the word together ("farzand-\nlik")
    text = re.sub(r"(?<=[a-z\u2018\u2019'])-[ \t]*\n[ \t]*(?=[a-z\u2018\u2019'])", "", text)
    text = text.replace("\u2666", "").translate(FONT_FIXES).translate(ACCENT_FIXES)
    lines = []
    for line in text.split("\n"):
        if sum(ch in BROKEN_GLYPHS for ch in line) >= 3:
            continue  # mangled Cyrillic bibliography/imprint block
        lines.append(line)
    return "\n".join(lines)


def load_pages(path: Path) -> list[tuple[int, str]]:
    raw = fix_artifacts(path.read_text(encoding="utf-8"))
    marks = list(re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", raw))
    pages: list[tuple[int, str]] = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
        pages.append((int(mark.group(1)), raw[mark.end():end]))
    return pages


# --------------------------------------------------------------------------- #
# page text -> headings / paragraphs
# --------------------------------------------------------------------------- #
def is_noise(line: str) -> bool:
    stripped = PRIVATE_USE.sub("", line).strip()
    if not stripped or re.fullmatch(r"\d{1,3}", stripped):
        return True
    if HEADER_RE.match(stripped):
        return True
    if JUNK_RE.search(stripped) and len(stripped) < 140:
        return True
    if re.fullmatch(r"[_~.\-\s]{4,}", stripped):
        return True
    if stripped.count("<<<") or stripped.startswith("PAGE "):
        return True
    return False


def is_upper_line(text: str) -> bool:
    letters = [ch for ch in text if ch.isalpha()]
    return bool(letters) and sum(ch.isupper() for ch in letters) / len(letters) >= 0.9


def is_heading(text: str) -> bool:
    stripped = clean(text)
    if not 4 <= len(stripped) <= 90:
        return False
    letters = [ch for ch in stripped if ch.isalpha()]
    if len(letters) < 4:
        return False
    if sum(ch.isupper() for ch in letters) / len(letters) < 0.9:
        return False
    words = stripped.split()
    if len(words) > 10:
        return False
    if len(words) < 2 and len(stripped) < 14:
        return False
    if any(mark in stripped for mark in ("=", "/", "|", "<", ">", "(", ")")):
        return False
    if JUNK_RE.search(stripped):
        return False
    if re.fullmatch(r"[IVX]{1,4}", stripped):
        return False
    return True


def tidy_heading(text: str) -> str:
    title = clean(text).strip(" .;:\u2014\u2013-")
    return title[:1].upper() + title[1:]


def page_blocks(body: str) -> list[tuple[str, str]]:
    """Split a page into ("heading" | "paragraph", text) items."""
    lines = [line for line in body.splitlines()]
    blocks: list[tuple[str, str]] = []
    paragraph: list[str] = []
    heading: list[str] = []
    gap = 0

    def flush_paragraph() -> None:
        if paragraph:
            blocks.append(("paragraph", clean(" ".join(paragraph))))
            paragraph.clear()

    def flush_heading() -> None:
        if heading:
            blocks.append(("heading", tidy_heading(" ".join(heading))))
            heading.clear()

    for line in lines:
        if is_noise(line):
            if not line.strip():
                gap += 1
                if gap >= 2:
                    flush_paragraph()
                continue
            gap = 0
            continue
        gap = 0
        stripped = line.strip()
        if is_heading(stripped):
            flush_paragraph()
            if heading and (len(" ".join(heading)) + len(stripped) > 80
                            or len(heading) >= 4 or re.search(r"[.!?:]$", heading[-1])):
                flush_heading()
            heading.append(stripped)
            continue
        flush_heading()
        if BLOCK_BREAK_RE.match(stripped):
            flush_paragraph()
            if re.match(r"(?i)^\d{1,2}(?:\.\d{1,2})?\s*[-\u2013]\s*"
                        r"(?:mashq|topshiriq|masala|dars|mavzu)\b", stripped):
                continue  # heading of an exercise/task; its own extractor reads it
        if paragraph:
            tail = paragraph[-1]
            if tail.endswith("-") and stripped[:1].islower():
                paragraph[-1] = tail[:-1] + stripped
                continue
        paragraph.append(stripped)
    flush_paragraph()
    flush_heading()
    return blocks


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\u0400-\u04ff\u2018\u201c\u00ab\d])(?<!\d[.!?])"
                     r"|(?<=[.!?])(?=\d{1,2}[.)]\s)"
                     r"|(?<=\))\s+(?=[A-Z\u0400-\u04ff\u2018\u201c\u00ab])",
                     clean(text))
    return [part.strip() for part in parts if len(part.strip()) >= 20]


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        record[key] = clean(str(value))
    records.append(record)


def trim_term(term: str, max_words: int = 3) -> str:
    words = clean(term).split()
    if len(words) > max_words:
        words = words[-max_words:]
    while words and words[0].lower().strip(",.;:()\u00ab\u00bb\u201c\u201d\"") in TERM_STOP:
        words.pop(0)
    while len(words) > 1 and TERM_TAIL_BAD.search(words[0].lower()):
        words.pop(0)
    return clean(" ".join(words)).strip(" ,.;:\u2014\u2013-")


def term_before(sentence: str, end: int, max_words: int = 3) -> str:
    words = [word.strip(" ,.;:()\u00ab\u00bb\u201c\u201d\"") for word in sentence[:end].split()]
    picked: list[str] = []
    for word in reversed(words):
        if not word or len(picked) >= max_words:
            break
        if word.lower() in TERM_STOP:
            break
        if picked and (word.lower() in BOUNDARY_WORDS or word.lower().endswith(OBLIQUE_SUFFIXES)
                       or TERM_TAIL_BAD.search(word.lower())):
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
        or words[0].lower() in TERM_STOP
    )


def strip_leading_number(text: str) -> str:
    return re.sub(r"^[ \t]*\d{1,2}[.)]\s*", "", text).strip()


def clean_definition_text(text: str) -> str:
    text = re.sub(r"\s*//.*$", "", text)
    text = re.split(r"\s+\([^()]{1,45}\)", text)[0]  # drop "(Muallif)" citations
    text = re.sub(r"\s+\d{1,2}[.)]\s*$", "", text)
    text = re.sub(r"\s+\([^()]{0,3}$", "", text)
    text = clean(text).strip(" ,;:\u2014\u2013-").rstrip(".")
    return text + "."


INSTRUCTION_WORDS = ("tuzing", "o\u2018qing", "o'qing", "yozing", "ayting", "ko\u2018chiring",
                     "ko'chiring", "ajrating", "aniqlang", "izohlang", "bering", "toping",
                     "tushuntiring", "taqqoslang", "baholang", "davom ettiring")
LANGUAGE_MARKER_RE = re.compile(
    r"(?i)\b(?:so[\u2018']z|tovush|harf|bo[\u2018']g[\u2018']?in|gap|qo[\u2018']shimcha|"
    r"turkum|kelishik|nisbat|zamon|mayl|kesim|bo[\u2018']lak|bog[\u2018']lovchi|yuklama|"
    r"undov|taqlid|modal|uslub|matn|mavzu|morfema|fonetika|grafika|orfografiya|orfoepiya|"
    r"punktuatsiya|imlo|talaffuz|urg[\u2018']u|unli|undosh|ma[\u2018\u2019']no|sinonim|"
    r"antonim|omonim|frazeologizm|atama|sheva|nutq|morfologiya|sintaksis|leksik\w*|"
    r"alifbo|yozuv|til\w*)\b"
)


# --------------------------------------------------------------------------- #
# text extractors
# --------------------------------------------------------------------------- #
def extract_sections(pages, records: list[dict]) -> None:
    chapters: list[tuple[int, str]] = []
    seen: set[str] = set()
    skip_pages = table_of_contents_pages(pages)

    def chapter_for(page: int) -> str:
        label = ""
        for start, name in chapters:
            if start <= page:
                label = name
            else:
                break
        return label

    def add_section(page: int, title: str, number: str, marker: str, evidence: str) -> None:
        title = tidy_heading(title)
        if len(title) < 4 or TERM_BAD.search(title) or "...." in title:
            return
        if title.lower().startswith(("bo\u2018yicha", "bo'yicha", "va ", "bilan ", "uning ",
                                    "haqida ")):
            return  # tail of a heading wrapped around a page/column break
        key = title.lower()
        if key in seen:
            return
        seen.add(key)
        add(records, "section", page, evidence, number=number, title=title,
            chapter=chapter_for(page), marker=marker)

    for page, body in pages:
        if page in skip_pages:
            continue
        for match in CHAPTER_RE.finditer(body):
            title = clean(match.group("title")) or ""
            label = f"{match.group('label').upper()} FASL"
            if title:
                label = f"{label}. {tidy_heading(title)}"
            if not chapters or chapters[-1][1] != label:
                chapters.append((page, label))

        for pattern, marker in ((DARS_RE, "dars"), (MAVZU_RE, "mavzu")):
            for match in pattern.finditer(body):
                title = expand_heading(body, match.end(), match.group("title"))
                if title.lower().startswith(("haqida", "bo\u2018yicha", "bo'yicha")) \
                        or len(title.split()) < 2:
                    previous = previous_heading(body, match.start())
                    if previous:
                        title = f"{previous} {title}"
                add_section(page, title, match.group("num"), marker, match.group(0))

        page_number = int(page)
        for kind, text in page_blocks(body):
            if kind != "heading":
                continue
            if page_number < 6:  # cover and imprint page
                continue
            number = str(sum(1 for r in records if r["kind"] == "section") + 1)
            add_section(page, text, number, "caps", text)


TOC_RE = re.compile(r"(?i)\bM\s*U\s*N\s*D\s*A\s*R\s*I\s*J\s*A\b")


def table_of_contents_pages(pages) -> set[int]:
    """Pages holding the table of contents — their dotted lines mirror headings."""
    total = pages[-1][0] if pages else 0
    found = [page for page, body in pages if TOC_RE.search(body)]
    if not found:
        return set()
    first = min(found)
    if first > total * 0.6:
        return {page for page, _body in pages if page >= first}
    return {page for page in range(first, first + 4)}


def previous_heading(body: str, start: int) -> str:
    """The all-caps topic a "N-dars  HAQIDA MA'LUMOT" line continues."""
    for line in reversed(body[:start].splitlines()[-8:]):
        piece = clean(line)
        if not piece:
            continue
        return piece if is_upper_line(piece) and len(piece) >= 4 else ""
    return ""


def expand_heading(body: str, end: int, first: str) -> str:
    title = clean(first)
    blanks = 0
    for line in body[end:].splitlines()[:8]:
        piece = clean(line)
        if not piece:
            blanks += 1
            if blanks > 3:
                break
            continue
        if len(piece) > 80 or piece.endswith((".", "?", "!")) or not is_upper_line(piece):
            break
        title = f"{title} {piece}"
        blanks = 0
        if len(title.split()) >= 10:
            break
    return tidy_heading(title)


def extract_definitions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:  # publication data / table of contents
            continue
        for kind, text in page_blocks(body):
            if kind != "paragraph":
                continue
            text = NOTE_PREFIX_RE.sub("", text)
            for sentence in sentences(text):
                plain = strip_leading_number(sentence)
                if "?" in plain or "...." in plain or "\u2026" in plain \
                        or "\u00ab" in plain or "\u00bb" in plain:
                    continue
                low = plain.lower()
                if "mashq" in low or "topshiriq" in low:
                    continue
                if any(word in low for word in INSTRUCTION_WORDS):
                    continue
                match = DEFINITION_DASH.match(plain)
                if match and "," not in match.group("term"):
                    term = trim_term(match.group("term"), max_words=4)
                    definition = clean_definition_text(match.group("definition"))
                    if bad_term(term, max_words=4) or len(definition.split()) < 4:
                        continue
                    if not 25 <= len(definition) <= 220 or re.search(r"\d", term):
                        continue
                    if ".." in definition or "\u2026" in definition:
                        continue
                    if re.search(r"(?i)\bddedi\b|\bdedilar\b", definition):
                        continue
                    if not LANGUAGE_MARKER_RE.search(f"{term} {definition}"):
                        continue
                    key = term.lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "definition", page, plain, term=term, definition=definition)
                    continue
                match = DEFINITION_VERB.search(plain)
                if not match or len(plain) < 45:
                    match_dir = DEFINITION_DIR.match(plain)
                    if match_dir:
                        body_words = match_dir.group("body").split()[-2:]
                        root = match_dir.group("term")[:-3]
                        term = trim_term(" ".join(body_words + [root]), max_words=2)
                        if not bad_term(term) and len(term) >= 4 \
                                and term.lower() not in seen \
                                and LANGUAGE_MARKER_RE.search(plain) \
                                and not re.search(r"\d", term):
                            seen.add(term.lower())
                            add(records, "definition", page, plain, term=term,
                                definition=clean_definition_text(plain))
                    continue
                term = term_before(plain, match.start("term") + len(match.group("term")),
                                   max_words=3)
                if bad_term(term) or len(term) < 4 or term.lower() in seen:
                    continue
                if not LANGUAGE_MARKER_RE.search(plain):
                    continue
                seen.add(term.lower())
                add(records, "definition", page, plain, term=term,
                    definition=clean_definition_text(plain))


def extract_rules(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue
        for kind, text in page_blocks(body):
            if kind != "paragraph":
                continue
            note = NOTE_PREFIX_RE.match(text)
            if note:
                statement = clean(text[note.end():]).strip(" .;:")
                box = note.group(1).upper()
                for sentence in sentences(statement):
                    if "?" in sentence or len(sentence) < 35:
                        continue
                    if not sentence.rstrip().endswith((".", "!")):
                        continue
                    if re.search(r":\s*\d{1,2}\.\s*$", sentence):
                        continue
                    if sentence.lower().startswith(("masalan", "eslatma", "namuna")):
                        continue
                    if DEFINITION_VERB.search(sentence):
                        continue  # definition, already recorded as such
                    key = sentence[:80].lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "rule", page, sentence, statement=sentence, box=box)
                continue
            if len(text) < 60:
                continue
            for sentence in sentences(text):
                low = sentence.lower()
                if "?" in sentence or not 60 <= len(sentence) <= 360:
                    continue
                if "mashq" in low or "topshiriq" in low:
                    continue
                if re.search(r":\s*\d{1,2}\.\s*$", sentence):
                    continue
                if not any(marker in low for marker in RULE_MARKERS):
                    continue
                if DEFINITION_VERB.search(sentence):
                    continue
                key = sentence[:80].lower()
                if key in seen:
                    continue
                seen.add(key)
                add(records, "rule", page, sentence, statement=sentence, box="")


def join_from(body: str, end: int, first: str, limit: int = 6) -> str:
    parts = [clean(first)] if clean(first) else []
    consumed = 0
    for line in body[end:].splitlines():
        piece = clean(line)
        if not piece:
            if parts and not parts[-1].endswith("-"):
                break
            continue
        if consumed >= limit:
            break
        if EXERCISE_RE.match(line) or TASK_RE.match(line) or NOTE_RE.match(line) \
                or EXAMPLE_RE.match(line) or REVIEW_RE.match(line) or is_heading(line):
            break
        if parts and NUMBERED_RE.match(line):
            break
        if parts and parts[-1].endswith("-") and piece[:1].islower():
            parts[-1] = parts[-1][:-1] + piece  # word split at the line break
        else:
            parts.append(piece)
        consumed += 1
    return clean(" ".join(parts))


def extract_practice(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for pattern, kind in ((EXERCISE_RE, "exercise"), (TASK_RE, "task")):
            for match in pattern.finditer(body):
                task = join_from(body, match.end(), match.group("text"))
                if len(task) < 12:
                    continue
                key = f"{kind}:{task[:70].lower()}"
                if key in seen:
                    continue
                seen.add(key)
                add(records, kind, page, task, task=task, number=match.group("num"))


def finish_sentence(body: str, end: int, text: str) -> str:
    """Join wrapped continuation lines only while the sentence is unfinished."""
    text = clean(text)
    if text.endswith(("?", ".", "!")):
        return text
    for line in body[end:].splitlines():
        piece = clean(line)
        if not piece:
            break
        if EXERCISE_RE.match(line) or TASK_RE.match(line) or NOTE_RE.match(line) \
                or EXAMPLE_RE.match(line) or REVIEW_RE.match(line) or is_heading(line):
            break
        if text.endswith("-") and piece[:1].islower():
            text = text[:-1] + piece
        else:
            text = f"{text} {piece}"
        if text.endswith(("?", ".", "!")) or len(text) > 320:
            break
    return clean(text)


def extract_questions(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for match in NUMBERED_RE.finditer(body):
            text = finish_sentence(body, match.end(), match.group("text"))
            if "...." in text or len(text) < 12:
                continue
            if not text.rstrip().endswith("?"):
                continue
            key = text[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "question", page, text, question=text, number=match.group("num"))


def extract_examples(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for match in EXAMPLE_RE.finditer(body):
            text = join_from(body, match.end(), match.group("text"))
            if len(text) < 8:
                continue
            key = text[:60].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "example", page, f"{match.group('marker')}. {text}",
                marker=match.group("marker").lower(), text=text)


TEXT_EXTRACTORS = (
    extract_sections, extract_definitions, extract_rules, extract_practice,
    extract_questions, extract_examples,
)


def build(pages) -> dict[str, list[dict]]:
    records: list[dict] = []
    for extractor in TEXT_EXTRACTORS:
        extractor(pages, records)

    text = "\n".join(body for _page, body in pages).lower()
    # A grammar term is used more than once in the book (Uzbek suffixes change
    # the tail, so the first word is matched as a prefix); a proverb or a
    # character name inside an exercise is not a definition.
    records = [
        record for record in records
        if record["kind"] != "definition"
        or len(re.findall(rf"\b{re.escape(record['term'].split()[0].lower())}",
                          text)) >= 2
    ]
    sections = [record for record in records if record["kind"] == "section"]
    numbered = [record for record in sections if record["marker"] in ("dars", "mavzu")]

    def redundant_caps(record: dict) -> bool:
        if record["marker"] != "caps":
            return False
        title = record["title"].lower()
        if len(re.findall(rf"\b{re.escape(title)}\b", text)) >= 3:
            return True  # running header repeated on every page spread
        return any(title in other["title"].lower() or other["title"].lower() in title
                   for other in numbered)

    records = [
        record for record in records
        if record["kind"] != "section"
        or (not redundant_caps(record)
            and not any(other is not record and other["title"].startswith(record["title"])
                        and len(other["title"]) > len(record["title"]) for other in sections))
    ]

    grouped: dict[str, list[dict]] = {}
    seen: Counter = Counter()
    for record in records:
        key = json.dumps({k: v for k, v in record.items() if k not in ("evidence", "page")},
                         sort_keys=True, ensure_ascii=False)
        dedupe = (record["kind"], key)
        if seen[dedupe]:
            continue
        seen[dedupe] += 1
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
    parser = argparse.ArgumentParser(description="Extract structured Ona tili records")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="book folder, e.g. 9-sinf-ona-tili")
    parser.add_argument("--in", dest="src", default="", help="textbook text (<<<PAGE n>>>)")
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
    out_dir = Path(args.out_dir) if args.out_dir else (
        book_dir / "facts" if book_dir else src.parent.parent / "facts")

    pages = load_pages(src)
    if not pages:
        print(f"ERROR: no <<<PAGE n>>> markers in {src}", file=sys.stderr)
        return 1

    grouped = build(pages)
    grade = grade_of(book)
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*.json"):  # a kind that disappeared must not linger
        if stale.name != "index.json":
            stale.unlink()

    index = {"book": book, "source": str(src), "pages": len(pages),
             "grade": grade, "kinds": {}}
    for kind in sorted(grouped):
        items = grouped[kind]
        for item in items:
            item["book"] = book
            item["grade"] = grade
        payload = {"book": book, "kind": kind, "count": len(items), "items": items}
        (out_dir / f"{kind}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
        index["kinds"][kind] = len(items)
        if not args.quiet:
            print(f"  {kind:12s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    if not args.quiet:
        print(f"{book}: {sum(index['kinds'].values())} records, "
              f"{len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
