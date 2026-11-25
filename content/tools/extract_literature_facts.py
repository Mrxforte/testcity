"""Extract structured literature records from a textbook text.

Input is the `<<<PAGE n>>>` text produced by `pdf_to_text.py --engine pymupdf`
or by `ocr_pdf_book.py` for scanned books.

Output: `<book>/facts/<kind>.json` for every record kind below.

    section        title                     "CHIMYON ESDALIKLARI" (bo'lim/asar sarlavhasi)
    mavzu          number, title             "12-mavzu. ..."
    author         name, born, died          "ABDULLA QODIRIY (1894-1938)"
    work           title, mentions           «O'tkan kunlar»
    work_genre     title, genre              "QOPLON (hikoya)"
    genre          name, statement           doston / qissa / g'azal ...
    prosody        name, statement           vazn / bahr / turoq / qofiya / radif
    movement       name, statement           jadidizm / ma'rifatparvarlik / realizm
    definition     term, definition          "X deb ataladi"
    exercise       number, task              "Savol va topshiriqlar" ro'yxati
    memorize       task                      "she'rni yod oling"
    translation    name, statement           "X tarjima qilgan"
    poem           lines[], text             she'riy band
    hero           name, statement           bosh qahramon
    scholar        name, statement           adabiyotshunos izohi
    history        year, statement
    figure         number, caption
    table          number, caption
    key_term       term, topic_terms         "Tayanch so'zlar: ..."

Usage (from testcity/):
  python content/tools/extract_literature_facts.py --book 9-sinf-adabiyot
  python content/tools/extract_literature_facts.py --in <txt> --out-dir <facts dir> --quiet
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "adabiyot"
SOURCE_NAME = "Adabiyot.txt"

SOFT_HYPHEN = "\u00ad"
PRIVATE_USE = re.compile(r"[\ue000-\uf8ff]")

MAVZU_RE = re.compile(
    r"(?m)^[ \t]*(?P<num>\d{1,2})\s*[-\u2013]\s*(?:mavzu|MAVZU)\s*[.:]?\s*(?P<title>[^\n]{0,120})"
)
CAPS_HEADING = re.compile(
    r"(?m)^[ \t]*(?P<title>[A-Z\u0400-\u04ff\u2018\u2019\u2019][A-Z\u0400-\u04ff\u2018\u2019\u2019\s.\u2013-]{6,88})[ \t]*$"
)
AUTHOR_RE = re.compile(
    r"(?P<name>[A-Z\u0400-\u04ff\u2018][\w\u2018\u2019'.-]+(?:\s+[A-Z\u0400-\u04ff\u2018][\w\u2018\u2019'.-]+){0,3})\s*"
    r"\((?P<born>1[6-9]\d{2})\s*[\u2013\u2014-]\s*(?P<died>1[6-9]\d{2}|20\d{2})\)"
)
WORK_RE = re.compile(
    r"[\u00ab\u201c](?P<title>[^\u00bb\u201d\n]{2,80})[\u00bb\u201d]"
    r"|<(?P<title2>[^<>\n]{2,80})>"  # OCR skanlarida « » o'rniga < > chiqadi
)
WORK_GENRE_RE = re.compile(
    r"(?m)^[ \t]*(?P<title>[A-Z\u0400-\u04ff\u2018\u2019][A-Z\u0400-\u04ff\u2018\u2019\s'-]{2,70})"
    r"\s*\((?P<genre>doston|hikoya|qissa|roman|she'r|g'azal|ruboiy|masnaviy|qasida|hikmat|"
    r"drama|komediya|tragediya|dramma|povest|ocherk|maqola|ertak|afsona|rivoyat|latifa|"
    r"ballada|sonet|epos|sarguzasht)\)"
)
GENRES = (
    "doston", "ertak", "qissa", "hikoya", "roman", "she'r", "g'azal", "ruboiy", "masnaviy",
    "qasida", "hikmat", "drama", "komediya", "tragediya", "dramma", "povest", "ocherk",
    "maqola", "bayt", "epos", "afsona", "rivoyat", "latifa", "topishmoq", "qo'shiq",
    "ballada", "sonet", "sarguzasht", "marsiya", "majmuasi",
)
PROSODY = (
    "vazn", "bahr", "turoq", "qofiya", "radif", "bayt", "misra", "ritm", "ohang",
    "bo'g'in", "aruz", "barmoq", "tajnis", "tavze", "sheriy", "band",
)
MOVEMENTS = (
    "jadid", "jadidizm", "ma'rifatparvarlik", "realizm", "romantizm", "klassitsizm",
    "sentimentalizm", "modernizm", "postmodernizm", "so'fiylik", "tasavvuf", "mifologiya",
)
DEFINITION_VERB = re.compile(
    r"(?P<term>[^,.;:()\u2013\u2014]{3,70}?)\s+(?:deb\s+ataladi|deb\s+aytiladi|deyiladi|ataladi)"
)
EXERCISE_HEAD = re.compile(
    r"(?im)^[ \t]*(?:savol\s+va\s+topshiriqlar|savollar\s+va\s+topshiriqlar|topshiriqlar|"
    r"mustaqil\s+ish\s+uchun\s+topshiriqlar|nazorat\s+savollari)\s*:?[ \t]*$"
)
MEMORIZE_RE = re.compile(r"(?i)yod\s+ol|yodlang|yodda\s+tuting|yod\s+ayt")
TRANSLATION_RE = re.compile(r"(?i)tarjima\s+(?:qilgan|qilgani|qilingan)|tarjimasi\b")
HERO_RE = re.compile(
    r"(?i)(?:bosh|asosiy)\s+qahramon(?:i)?\s*[\u2013\u2014:\-]\s*"
    r"(?P<name>[A-Z\u0400-\u04ff\u2018][\w\u2018\u2019'\u2019.-]+(?:\s+[A-Z\u0400-\u04ff\u2018][\w\u2018\u2019'\u2019.-]+){0,2})"
)
SCHOLAR_VERBS = (
    "ta'kidlaydi", "ta'kidlagan", "yozadi", "yozgan", "aytadi", "aytgan", "fikricha",
    "so'zlariga ko'ra", "e'tirof etadi", "izohlaydi", "qayd etadi", "hisoblaydi",
)
SCHOLARS = (
    "To\u2018xliyev", "Karimov", "Olimov", "Sharafiddinov", "Qayumov", "Sultonov",
    "Jo\u2018rayev", "Nazarov", "Rasulov", "Valixo\u2018jayev", "Oybek", "G'afurov",
    "Homidiy", "Mallayev", "Nazarov", "Abdug'afurov",
)
YEAR_RE = re.compile(r"(?<!\d)(?P<year>1[7-9]\d{2}|20[0-2]\d)\s*(?:-\s*)?(?:yil|yili|yilda|yillar)")
FIGURE_RE = re.compile(r"^[ \t]*(?P<num>\d{1,3})\s*-\s*rasm\b\.?\s*(?P<caption>[^\n]{0,160})")
TABLE_RE = re.compile(r"^[ \t]*(?P<num>\d{1,3})\s*-\s*jadval\b\.?\s*(?P<caption>[^\n]{0,160})")
KEY_TERMS_RE = re.compile(r"(?im)^[ \t]*Tayanch\s+so['\u2018]zlar\s*:?\s*(?P<terms>[^\n]{3,300})")

SECTION_JUNK = (
    "ADABIYOT", "QISM", "MUNDARIJA", "KIRISH", "XULOSA", "TEST", "SAVOL", "IZOH",
    "ISBN", "UO'K", "KBK", "NASHRIYOT", "MUQOVA", "JADVAL", "RASM", "BOB", "BO'LIM",
)
WORK_BLOCKLIST = {
    "o'zbekiston milliy ensiklopediyasi", "ma'naviyat", "sharq", "yoshlar nashriyoti",
    "o'qituvchi", "fan", "adabiyot", "darslik", "kitob", "g'afur g'ulom nomidagi nashriyot",
}
JUNK_MARKERS = ("....", "testmakon", "bepul darsliklar", "http", "\u00a9", "//", "eduportal", "isbn")
TERM_BAD = re.compile(r"[0-9/\\|_=+<>]|//")
TERM_STOP = {
    "bunday", "bu", "shu", "shunday", "u", "ular", "hamda", "va", "yoki", "masalan",
    "ya\u2019ni", "demak", "lekin", "ammo", "shuningdek", "agar", "bunda", "unda",
    "uning", "shular", "shulardan", "mening", "hozirgi", "barcha", "ayrim", "har",
    "bir", "ikki", "uch", "keyin", "endi", "yana", "chunki", "shu bilan", "lekin",
}
BOUNDARY_WORDS = {
    "va", "yoki", "hamda", "bilan", "uchun", "deb", "esa", "ham", "kam", "dan",
    "yordamida", "orqali", "tufayli", "asosida", "natijasida", "bag'ishlangan",
}
OBLIQUE_SUFFIXES = ("ning", "dan", "ga", "da", "ni", "dagi")
QUESTION_START = ("qanday", "nima", "qaysi", "nechta", "nimaga", "nega", "kim")

RUNNING_HEADER = re.compile(r"(?im)^[ \t]*(?:\d{1,3}|MUNDARIJA)[ \t]*$")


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
        if len(letters) >= 10 and sum(ch.isupper() for ch in letters) / len(letters) >= 0.9:
            continue  # section heading in caps, not a sentence
        if stripped:
            lines.append(PRIVATE_USE.sub("", line))
    return "\n".join(lines)


def sentences(page_text: str) -> list[str]:
    flat = clean(strip_noise(page_text))
    return [part for part in re.split(r"(?<=[.!?])\s+", flat) if len(part) > 20]


def is_junk(text: str) -> bool:
    low = text.lower()
    return any(marker in low for marker in JUNK_MARKERS)


def is_question(sentence: str) -> bool:
    low = sentence.lower()
    return "?" in sentence or low.startswith(QUESTION_START)


def add(records: list[dict], kind: str, page: int, evidence: str, **fields) -> None:
    record = {"kind": kind, "page": page, "evidence": clean(evidence)}
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            record[key] = [clean(str(item)) for item in value if str(item).strip()]
        elif isinstance(value, bool):
            record[key] = value
        elif isinstance(value, int):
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
    return clean(" ".join(words)).strip(" ,.;:\u2014\u2013-\u00ab\u00bb")


def bad_term(term: str, max_words: int = 4) -> bool:
    return (
        not (3 <= len(term) <= 60)
        or len(term.split()) > max_words
        or bool(TERM_BAD.search(term))
        or term.lower() in TERM_STOP
    )


def term_before(sentence: str, end: int, max_words: int = 3) -> str:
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


def extract_sections(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in CAPS_HEADING.finditer(body):
            title = clean(match.group("title")).strip(" .;:")
            words = title.split()
            if len(words) > 8 or len(title) < 6:
                continue
            if any(junk in title.upper() for junk in SECTION_JUNK):
                continue
            if not words or words[0].isdigit():
                continue
            add(records, "section", page, title, title=title)


def extract_mavzu(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in MAVZU_RE.finditer(body):
            title = clean(match.group("title")).strip(" .;:")
            if len(title) < 3:
                continue
            add(records, "mavzu", page, match.group(0), number=match.group("num"), title=title)


LOOKALIKES = str.maketrans({
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M",
    "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T",
    "\u0423": "Y", "\u0425": "X", "\u0430": "a", "\u0435": "e", "\u043e": "o",
    "\u0440": "p", "\u0441": "c", "\u0443": "y", "\u0445": "x",
})


def clean_person_name(name: str) -> str:
    """Drop fragments the PDF leaves around a heading ("Mil ABDULLA QODIRIY")."""
    words = []
    for raw in clean(name).translate(LOOKALIKES).split():
        token = raw.strip(".,;:")
        if len(token) < 2 or not token[:1].isalpha():
            continue
        if not re.fullmatch(r"[A-Za-z\u0400-\u04ff\u2018\u2019'\u2019\u0451-]+", token):
            continue
        words.append(token)
    if len(words) >= 3 and len(words[0]) <= 3:
        words.pop(0)  # "Mil ABDULLA QODIRIY" -> "ABDULLA QODIRIY"
    return " ".join(words)


def extract_authors(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for match in AUTHOR_RE.finditer(clean(body)):
            name = clean_person_name(match.group("name"))
            if len(name.split()) < 2 or len(name) > 45:
                continue
            if name.lower() in seen or any(junk in name.upper() for junk in SECTION_JUNK):
                continue
            seen.add(name.lower())
            add(records, "author", page, match.group(0), name=name,
                born=match.group("born"), died=match.group("died"))


def extract_works(pages, records: list[dict]) -> None:
    """One record per distinct “title”, kept when the book mentions it more than once."""
    counts: Counter = Counter()
    display: dict[str, str] = {}
    first_page: dict[str, int] = {}
    evidence: dict[str, str] = {}
    for page, body in pages:
        flat = clean(body)
        for match in WORK_RE.finditer(flat):
            title = clean(match.group("title") or match.group("title2") or "").strip(" .,;:")
            low = title.lower()
            if not 3 <= len(title) <= 55 or len(title.split()) > 6:
                continue
            if any(mark in title for mark in ",?!;"):
                continue
            if low in WORK_BLOCKLIST or "ensiklopediya" in low or "nashriyot" in low:
                continue
            if not title[:1].isupper():
                continue
            counts[low] += 1
            display.setdefault(low, title)
            first_page.setdefault(low, page)
            context = clean(flat[max(0, match.start() - 80): match.end() + 80])
            if len(context) > len(evidence.get(low, "")):
                evidence[low] = context
    for low, count in counts.items():
        if count < 2:
            continue
        add(records, "work", first_page[low], evidence[low] or display[low],
            title=display[low], mentions=count)


def extract_work_genres(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for match in WORK_GENRE_RE.finditer(body):
            title = clean(match.group("title")).strip(" .;:")
            genre = clean(match.group("genre")).lower()
            if len(title) < 3 or title.lower() in seen:
                continue
            seen.add(title.lower())
            add(records, "work_genre", page, match.group(0), title=title, genre=genre)


def _concept_extractor(words: tuple[str, ...], kind: str, require: tuple[str, ...] = ()):
    def extract(pages, records) -> None:
        seen: set[str] = set()
        for page, body in pages:
            for sentence in sentences(body):
                low = sentence.lower()
                if is_junk(sentence) or "?" in sentence:
                    continue
                if require and not any(marker in low for marker in require):
                    continue
                for word in words:
                    if word in low and word not in seen:
                        seen.add(word)
                        add(records, kind, page, sentence, name=word, statement=sentence)
    return extract


LIT_TERM_REJECT = {
    "birinchisi", "ikkinchisi", "uchinchisi", "oxirgisi", "keyingisi", "boshqasi",
    "boqiy", "shulardan", "mening", "onam", "otam", "baxtim", "kamoli", "ekani",
    "sifatida", "ko\u2018rinishidagi", "ko'rinishidagi", "degan", "deyilgan",
    "keyin", "shundan", "bu", "shu", "eng", "oxirgi", "bilan", "uchun",
}


VERB_ENDINGS = ("sa", "di", "gan", "ib", "dilar", "sh", "ng", "dim", "ding", "miz", "ngiz")
OBLIQUE_ENDINGS = ("ga", "da", "ni", "ning", "dan", "dagi")


def looks_like_verb(term: str) -> bool:
    words = term.lower().split()
    return bool(words) and words[-1].endswith(VERB_ENDINGS)


def lit_term_ok(term: str, max_words: int) -> bool:
    if bad_term(term, max_words=max_words) or looks_like_verb(term):
        return False
    low = term.lower()
    if "ning" in low or "\u00ab" in term:
        return False
    words = low.split()
    if any(len(word) <= 2 for word in words):
        return False
    if words[-1].endswith(OBLIQUE_ENDINGS):
        return False
    return not any(word in LIT_TERM_REJECT for word in words)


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


def choose_term(sentence: str, marker_start: int, freq: Counter, min_single: int = 3) -> str:
    """Prefer a repeated two-word phrase, fall back to a frequent single noun."""
    for max_words, minimum in ((2, 2), (1, min_single)):
        term = term_before(sentence, marker_start, max_words=max_words)
        if not term or bad_term(term, max_words=max_words):
            continue
        words = term.lower().split()
        if words[-1].endswith(VERB_ENDINGS) or words[-1].endswith("lar"):
            continue
        if freq[term.lower()] >= minimum:
            return term
    return ""


def section_words(records: list[dict]) -> set[str]:
    stems: set[str] = set()
    for record in records:
        if record.get("kind") in ("section", "mavzu"):
            for word in str(record.get("title", "")).lower().split():
                clean_word = word.strip(".,;:()\u2018\u2019'")
                if len(clean_word) >= 4:
                    stems.add(clean_word[:5])
    return stems


def extract_definitions(pages, records: list[dict]) -> None:
    freq = phrase_frequencies(pages)
    headings = section_words(records)

    for page, body in pages:
        if page < 4:
            continue
        for sentence in sentences(body):
            if is_junk(sentence) or is_question(sentence):
                continue
            match = DEFINITION_VERB.search(sentence)
            if not match or len(sentence) < 45:
                continue
            term = choose_term(sentence, match.end("term"), freq)
            if not term or len(term) < 4 or not lit_term_ok(term, len(term.split())):
                continue
            if not any(word[:5] in headings for word in term.lower().split()):
                continue  # adabiy atama sarlavhalarda uchraydi
            add(records, "definition", page, sentence, term=term, definition=sentence)


def extract_exercises(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for head in EXERCISE_HEAD.finditer(body):
            pending: list[str] = []
            number = ""

            def flush() -> None:
                text = clean(" ".join(pending))
                if len(text) < 12 or text.lower() in seen or is_junk(text):
                    return
                seen.add(text.lower())
                add(records, "exercise", page, text, task=text, number=number)
                if MEMORIZE_RE.search(text):
                    add(records, "memorize", page, text, task=text)

            for line in body[head.end():].splitlines():
                stripped = line.strip()
                match = re.match(r"^(\d{1,2})\.\s*(.+)$", stripped)
                if match:
                    flush()
                    number, pending = match.group(1), [match.group(2)]
                    continue
                if not stripped or EXERCISE_HEAD.match(stripped):
                    flush()
                    pending, number = [], ""
                    continue
                if pending and (not pending[-1].endswith((".", "?", "!")) or stripped[:1].islower()):
                    pending.append(stripped)
                    continue
                flush()
                pending, number = [], ""
            flush()


def extract_translations(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in re.split(r"(?<=[.!?])\s+", clean(body)):
            if is_junk(sentence) or "tarjima" not in sentence.lower():
                continue
            match = TRANSLATION_RE.search(sentence)
            if not match:
                continue
            key = sentence[:60].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "translation", page, sentence, statement=sentence)


def is_verse_line(line: str) -> bool:
    """Verse lines start with a capital and never close a sentence; prose wraps lowercase."""
    text = line.strip()
    if not (8 <= len(text) <= 90):
        return False
    if re.search(r"\d", text) or is_junk(text):
        return False
    if any(mark in text for mark in ("\u00ab", "\u00bb", "\u201c", "\u201d", '"')):
        return False  # a quoted prose fragment, not a verse line
    if not text[:1].isupper():
        return False
    if text.endswith((".", ":", ";", "!")) or text.startswith(("-", "\u2013", "\u2014", "*")):
        return False
    if len([ch for ch in text if ch.isalpha()]) < 4:
        return False
    letters = [ch for ch in text if ch.isalpha()]
    return sum(ch.isupper() for ch in letters) / max(1, len(letters)) < 0.8


def verse_bands(body: str) -> list[list[str]]:
    bands: list[list[str]] = []
    band: list[str] = []
    for line in body.splitlines():
        if is_verse_line(line):
            band.append(line.strip())
        else:
            if len(band) >= 2:
                bands.append(band)
            band = []
    if len(band) >= 2:
        bands.append(band)
    return bands


def longest_consistent_run(band: list[str]) -> list[str]:
    """A heading or a prose line may sit next to real verse; keep the tightest run."""
    lengths = sorted(len(line) for line in band)
    median = lengths[len(lengths) // 2]
    keep = [0.5 * median <= len(line) <= 2.0 * median for line in band]
    best: list[str] = []
    current: list[str] = []
    for line, is_kept in zip(band, keep):
        if is_kept:
            current.append(line)
            if len(current) > len(best):
                best = list(current)
        else:
            current = []
    return best


def extract_poems(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue
        for band in verse_bands(body):
            run = longest_consistent_run(band)
            if len(run) < 3:
                continue
            lengths = [len(line) for line in run]
            if min(lengths) < 10 or max(lengths) / min(lengths) > 3.5:
                continue
            if sum(lengths) / len(lengths) < 18:
                continue
            text = "\n".join(run)
            key = text[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            add(records, "poem", page, run[0], lines=run, text=text, line_count=len(run))


def extract_heroes(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence):
                continue
            match = HERO_RE.search(sentence)
            if not match:
                continue
            name = clean(match.group("name")).strip(" .,;:")
            if name.lower() in seen or len(name) < 3:
                continue
            seen.add(name.lower())
            add(records, "hero", page, sentence, name=name, statement=sentence)


def extract_scholars(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        for sentence in sentences(body):
            if is_junk(sentence) or len(sentence) < 50:
                continue
            low = sentence.lower()
            if not any(verb in low for verb in SCHOLAR_VERBS):
                continue
            for scholar in SCHOLARS:
                if re.search(rf"\b{re.escape(scholar)}", sentence):
                    key = f"{scholar}:{sentence[:50].lower()}"
                    if key in seen:
                        continue
                    seen.add(key)
                    add(records, "scholar", page, sentence, name=scholar, statement=sentence)
                    break


def extract_history(pages, records: list[dict]) -> None:
    seen: set[str] = set()
    for page, body in pages:
        if page < 4:
            continue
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


def extract_figures_tables(pages, records: list[dict]) -> None:
    figures: set[str] = set()
    tables: set[str] = set()
    for page, body in pages:
        for line in body.splitlines():
            line = PRIVATE_USE.sub("", clean(line))
            if is_junk(line):
                continue
            for match in FIGURE_RE.finditer(line):
                key = match.group("num")
                if key in figures:
                    continue
                figures.add(key)
                add(records, "figure", page, line, number=key,
                    caption=match.group("caption").strip(" .;:"))
            for match in TABLE_RE.finditer(line):
                key = match.group("num")
                if key in tables:
                    continue
                tables.add(key)
                add(records, "table", page, line, number=key,
                    caption=match.group("caption").strip(" .;:"))


def extract_key_terms(pages, records: list[dict]) -> None:
    for page, body in pages:
        for match in KEY_TERMS_RE.finditer(body):
            terms = [clean(term).strip(" .,;:") for term in re.split(r",\s*", match.group("terms"))]
            terms = [term for term in terms if 3 <= len(term) <= 60]
            if len(terms) < 2:
                continue
            for term in terms:
                add(records, "key_term", page, match.group(0), term=term, topic_terms=terms)


EXTRACTORS = (
    extract_sections, extract_mavzu, extract_authors, extract_works, extract_work_genres,
    _concept_extractor(GENRES, "genre", require=("janr", "deb ataladi", "deyiladi")),
    _concept_extractor(PROSODY, "prosody", require=("she'r", "misra", "bayt", "vazn", "janr")),
    _concept_extractor(MOVEMENTS, "movement"),
    extract_definitions, extract_exercises, extract_translations, extract_poems,
    extract_heroes, extract_scholars, extract_history, extract_figures_tables,
    extract_key_terms,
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
    named = book_dir / "source" / SOURCE_NAME
    if named.exists():
        return named
    candidates = sorted((book_dir / "source").glob("*.txt"))
    return candidates[0] if candidates else named


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract structured literature records")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="book folder, e.g. 9-sinf-adabiyot")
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
            print(f"  {kind:15s} {len(items):5d}")

    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    if not args.quiet:
        print(f"{book}: {sum(index['kinds'].values())} records, {len(index['kinds'])} kinds -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
