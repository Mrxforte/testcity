"""Turn the flat physics facts into a knowledge graph + ready question seeds.

Input:  <book>/facts/*.json (from extract_physics_facts.py) and <book>/source/topics.json
Output: <book>/knowledge/entities.jsonl   canonical objects with stable ids
        <book>/knowledge/relations.jsonl  typed links between those objects
        <book>/knowledge/quiz_items.jsonl the book's own questions/tasks/problems
        <book>/knowledge/seeds.jsonl      4-option questions ready to render
        <book>/knowledge/stats.json       coverage numbers

Subject level (content/<subject>/knowledge/) merges every book, so the backend
can serve one consistent graph across grades.

Why a graph: test generation asks "what is X", "which unit measures X",
"who discovered law Y" — those are entity lookups and typed edges, not text
search. Each node keeps `page`/`evidence`/`topic`, so every generated question
can cite the textbook.

Usage (from testcity/):
  python content/tools/build_knowledge_graph.py                # all books
  python content/tools/build_knowledge_graph.py --book 10-sinf_Fizika
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBJECT = "fizika"
DEFAULT_CHEM_SUBJECT = "kimyo"
DEFAULT_BIO_SUBJECT = "biologiya"
DEFAULT_LIT_SUBJECT = "adabiyot"
DEFAULT_GEO_SUBJECT = "geografiya"
DEFAULT_ONA_SUBJECT = "ona-tili"
DEFAULT_MATH_SUBJECT = "matematika"
DEFAULT_INFO_SUBJECT = "informatika"
DEFAULT_ENG_SUBJECT = "ingliz-tili"
DEFAULT_RUS_SUBJECT = "rus-tili"
# Subjects whose books are split into `section` facts by extract_structural_facts.py.
PROBLEM_SUBJECTS = (DEFAULT_MATH_SUBJECT, DEFAULT_INFO_SUBJECT)
LANGUAGE_SUBJECTS = (DEFAULT_ENG_SUBJECT, DEFAULT_RUS_SUBJECT,
                     "fransuz-tili", "nemis-tili", "ozbek-tili")
# Families that share one generic entity/seed builder (RULES.md 3.5).
FAMILY_SUBJECTS = {
    "astronomiya": "science",
    "tabiatshunoslik": "science",
    "tabiiy-fanlar": "science",
    "dunyo-dinlari-tarixi": "humanities",
    "huquq": "humanities",
    "manaviyat-asoslari": "humanities",
    "milliy-istiqlol-goyasi": "humanities",
    "odobnoma": "humanities",
    "tarbiya": "humanities",
    "vatan-tuygusi": "humanities",
    "musiqa": "arts",
    "tasviriy-sanat": "arts",
    "chizmachilik": "arts",
    "texnologiya": "arts",
    "jismoniy-tarbiya": "arts",
    "chaqiruv-tayyorgarligi": "arts",
    "iqtisod": "economics",
}
SECTION_SUBJECTS = (DEFAULT_BIO_SUBJECT, DEFAULT_LIT_SUBJECT, DEFAULT_GEO_SUBJECT,
                    DEFAULT_ONA_SUBJECT) + PROBLEM_SUBJECTS + LANGUAGE_SUBJECTS \
    + tuple(FAMILY_SUBJECTS)
# A source where >2% of characters are control codes comes from a font without a
# ToUnicode map (glyph indexes, not letters). OCR is required first (RULES.md G1).
GLYPH_CONTROL_RATIO = 0.02
OCR_BOOKS = (
    "8-sinf_Fizika", "9-sinf_Fizika", "10-sinf_Kimyo", "11-sinf_Kimyo",
    "8-sinf-adabiyot", "6-sinf-botanika", "8-sinf-odam-va-uning-salomatligi",
)
SOURCE_NAMES = {
    "fizika": "Fizika.txt",
    "kimyo": "Kimyo.txt",
    "biologiya": "Biologiya.txt",
    "adabiyot": "Adabiyot.txt",
    "geografiya": "Geografiya.txt",
    "ona-tili": "Ona_tili.txt",
    "matematika": "Matematika.txt",
    "informatika": "Informatika.txt",
    "ingliz-tili": "Ingliz-tili.txt",
    "rus-tili": "Rus-tili.txt",
    "fransuz-tili": "Fransuz-tili.txt",
    "nemis-tili": "Nemis-tili.txt",
    "ozbek-tili": "Ozbek-tili.txt",
    "astronomiya": "Astronomiya.txt",
    "tabiatshunoslik": "Tabiatshunoslik.txt",
    "tabiiy-fanlar": "Tabiiy-fanlar.txt",
    "dunyo-dinlari-tarixi": "Dunyo-dinlari-tarixi.txt",
    "huquq": "Huquq.txt",
    "manaviyat-asoslari": "Manaviyat-asoslari.txt",
    "milliy-istiqlol-goyasi": "Milliy-istiqlol-goyasi.txt",
    "odobnoma": "Odobnoma.txt",
    "tarbiya": "Tarbiya.txt",
    "vatan-tuygusi": "Vatan-tuygusi.txt",
    "musiqa": "Musiqa.txt",
    "tasviriy-sanat": "Tasviriy-sanat.txt",
    "chizmachilik": "Chizmachilik.txt",
    "texnologiya": "Texnologiya.txt",
    "jismoniy-tarbiya": "Jismoniy-tarbiya.txt",
    "chaqiruv-tayyorgarligi": "Chaqiruv-tayyorgarligi.txt",
    "iqtisod": "Iqtisod.txt",
}
INCLUDE_OCR_SEEDS = False
# OCR corrupts formulas and symbols, so formula subjects never build questions
# from scanned books; prose subjects (biology, literature) keep them (RULES.md R2).
OCR_SEED_BLOCKED_SUBJECTS = ("fizika", "kimyo")

# Physical symbol -> quantity name. Only unambiguous symbols take part in
# formula relations; `N`/`T`/`E` are kept for display but flagged ambiguous.
SYMBOLS: dict[str, tuple[str, str]] = {
    "v": ("tezlik", "m/s"),
    "s": ("yo\u2018l", "m"),
    "t": ("vaqt", "s"),
    "a": ("tezlanish", "m/s\u00b2"),
    "F": ("kuch", "N"),
    "P": ("og\u2018irlik kuchi", "N"),
    "m": ("massa", "kg"),
    "\u03c1": ("zichlik", "kg/m\u00b3"),
    "p": ("bosim", "Pa"),
    "A": ("ish", "J"),
    "Q": ("issiqlik miqdori", "J"),
    "c": ("solishtirma issiqlik sig\u2018imi", "J/(kg\u00b7\u00b0C)"),
    "q": ("zaryad", "C"),
    "U": ("kuchlanish", "V"),
    "I": ("tok kuchi", "A"),
    "R": ("qarshilik", "\u03a9"),
    "C": ("sig\u2018im", "F"),
    "L": ("induktivlik", "H"),
    "B": ("magnit induksiya", "T"),
    "\u03bb": ("to\u2018lqin uzunligi", "m"),
    "\u03bd": ("chastota", "Hz"),
    "\u03c9": ("burchak tezlik", "rad/s"),
    "\u03b5": ("burchak tezlanish", "rad/s\u00b2"),
    "\u03c6": ("burchak", "rad"),
    "\u03b7": ("foydali ish koeffitsiyenti", ""),
    "\u00b5": ("ishqalanish koeffitsiyenti", ""),
    "g": ("erkin tushish tezlanishi", "m/s\u00b2"),
    "h": ("balandlik", "m"),
    "l": ("uzunlik", "m"),
    "M": ("molyar massa", "kg/mol"),
    "k": ("Bolsman doimiysi", "J/K"),
}
AMBIGUOUS_SYMBOLS = {"N", "T", "E", "S", "V", "W", "D", "K"}

# unit -> (SI unit, multiplier)
UNIT_SI: dict[str, tuple[str, float]] = {
    "km": ("m", 1e3), "cm": ("m", 1e-2), "mm": ("m", 1e-3),
    "km/soat": ("m/s", 1 / 3.6), "m/s": ("m/s", 1.0), "km/h": ("m/s", 1 / 3.6),
    "g": ("kg", 1e-3), "mg": ("kg", 1e-6), "t": ("kg", 1e3),
    "kN": ("N", 1e3), "mN": ("N", 1e-3),
    "kJ": ("J", 1e3), "MJ": ("J", 1e6),
    "kW": ("W", 1e3), "MW": ("W", 1e6),
    "mV": ("V", 1e-3), "kV": ("V", 1e3),
    "mA": ("A", 1e-3), "kA": ("A", 1e3),
    "ms": ("s", 1e-3), "min": ("s", 60.0), "h": ("s", 3600.0), "soat": ("s", 3600.0),
    "l": ("m\u00b3", 1e-3), "L": ("m\u00b3", 1e-3),
    "cm\u00b3": ("m\u00b3", 1e-6), "mm\u00b3": ("m\u00b3", 1e-9),
    "g/cm\u00b3": ("kg/m\u00b3", 1e3), "kPa": ("Pa", 1e3), "MPa": ("Pa", 1e6),
    "N/kg": ("m/s\u00b2", 1.0), "m/s\u00b2": ("m/s\u00b2", 1.0), "m/s2": ("m/s\u00b2", 1.0),
    "rad/s\u00b2": ("rad/s\u00b2", 1.0), "rad/s": ("rad/s", 1.0),
    "Hz": ("Hz", 1.0), "kHz": ("Hz", 1e3),
    "MJ/kg": ("J/kg", 1e6), "kJ/kg": ("J/kg", 1e3),
}

SUPERSCRIPT = str.maketrans("\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b", "0123456789-")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


class BrokenSource(RuntimeError):
    """The book's text layer is glyph indexes; OCR must run before any graph build."""


def glyph_control_ratio(text: str) -> float:
    if not text:
        return 0.0
    control = sum(1 for char in text if ord(char) < 32 and char not in "\n\r\t")
    return control / len(text)


def slug(text: str, limit: int = 48) -> str:
    text = unicodedata.normalize("NFKD", clean(text).lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9\u0400-\u04ff]+", "-", text.replace("\u2018", "").replace("\u2019", ""))
    return text.strip("-")[:limit] or "x"


def parse_number(text: str) -> dict:
    """Parse "6,022\u00b710\u00b2\u00b3", "3,1 10-26", "9,8" into a float plus a method tag."""
    raw = clean(text).replace("\u2212", "-").replace(",", ".")
    raw = raw.translate(SUPERSCRIPT)
    plain = re.fullmatch(r"-?\d+(?:\.\d+)?", raw)
    if plain:
        return {"value": float(raw), "method": "plain", "raw": clean(text)}
    match = re.fullmatch(r"(?P<mant>-?\d+(?:\.\d+)?)\s*[\u00b7x\u00d7*]?\s*10\s*(?P<exp>-?\d+)?", raw)
    if not match:
        return {"value": None, "method": "unparsed", "raw": clean(text)}
    exponent = int(match.group("exp") or 0)
    return {
        "value": float(match.group("mant")) * 10 ** exponent,
        "method": "times-ten",
        "raw": clean(text),
        "confidence": "high" if "\u00b7" in raw else "medium",
    }


def to_si(value: float | None, unit: str) -> dict:
    if value is None or not unit:
        return {}
    key = clean(unit)
    if key in UNIT_SI:
        si_unit, factor = UNIT_SI[key]
        return {"si_unit": si_unit, "si_value": round(value * factor, 12)}
    return {}


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_book(book_dir: Path) -> tuple[list[dict], dict[str, list[dict]]]:
    topics = load_json(book_dir / "source" / "topics.json", [])
    facts: dict[str, list[dict]] = {}
    facts_dir = book_dir / "facts"
    if facts_dir.exists():
        for path in sorted(facts_dir.glob("*.json")):
            if path.name == "index.json":
                continue
            payload = load_json(path, {})
            facts[payload.get("kind", path.stem)] = payload.get("items", [])
    return topics, facts


CHAPTER_END_RE = re.compile(
    r"(?m)^[ \t]*(?P<label>[IVX]{1,4}|\d{1,2})\s*[-\u2013]?\s*[Bb][Oo][Bb]\s*(?:ni)?\s+yakunlash"
)
CHAPTER_JUNK = ("YAKUNLASH", "MASHQLAR", "KIRISH", "TEST SAVOLLARI")


def derive_chapters(source_text: str) -> list[tuple[str, int]]:
    """[(chapter label, last page)] from "I bobni yakunlash ..." markers.

    Body chapter headings are often lost in scans, but every chapter ends with a
    test section, which gives a reliable boundary.
    """
    marks = list(re.finditer(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$", source_text))
    chapters: list[tuple[str, int]] = []
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(source_text)
        for match in CHAPTER_END_RE.finditer(source_text, mark.end(), end):
            label = match.group("label").upper()
            if not chapters or chapters[-1][0] != label:
                chapters.append((label, int(mark.group(1))))
    return chapters


def chapter_label_for_page(page: int, chapters: list[tuple[str, int]]) -> str:
    if not chapters:
        return ""
    for label, end_page in chapters:
        if page <= end_page:
            return label
    return chapters[-1][0]


def chapter_titles(topics: list[dict]) -> dict[str, str]:
    """label -> best known title ("I BOB. KINEMATIKA"), skipping section headers."""
    titles: dict[str, str] = {}
    for topic in topics:
        chapter = clean(topic.get("chapter", ""))
        match = re.match(r"(?i)([IVX]{1,4}|\d{1,2})\s*[Bb][Oo][Bb]\.?\s*(?P<title>.+)$", chapter)
        if not match:
            continue
        title = match.group("title").strip()
        if len(title) < 5 or title.split()[0].upper() in {"GA", "NI", "DA", "BU"}:
            continue
        if any(junk in title.upper() for junk in CHAPTER_JUNK[1:]):
            continue
        label = match.group(1).upper()
        candidate = f"{label} BOB. {title}"
        if label not in titles or len(candidate) > len(titles[label]):
            titles[label] = candidate
    return titles


def sanitize_chapter(chapter: str) -> str:
    chapter = clean(chapter)
    if not chapter:
        return ""
    upper = chapter.upper()
    if any(junk in upper for junk in CHAPTER_JUNK[1:]):  # section header, not a chapter title
        label = upper.split()[0]
        return f"{label} BOB" if re.fullmatch(r"[IVX]{1,4}|\d{1,2}", label) else ""
    return chapter


def apply_chapters(topics: list[dict], source_text: str) -> None:
    chapters = derive_chapters(source_text)
    titles = chapter_titles(topics)
    for topic in topics:
        if chapters:
            label = chapter_label_for_page(int(topic["book_page"]), chapters)
            if label:
                topic["chapter"] = titles.get(label, f"{label} BOB")
                continue
        topic["chapter"] = sanitize_chapter(topic.get("chapter", ""))


def prepare_topics(topics: list[dict], source_text: str) -> tuple[list[dict], str]:
    """Use headings when the segmentation is trustworthy, else fall back to page bands.

    Scanned books occasionally lose their body headings (8-sinf), which leaves
    topics.json with almost no text; page bands still give the graph a context.
    """
    distinct = {t["book_page"] for t in topics}
    coverage = sum(len(t.get("text", "")) for t in topics) / max(1, len(source_text))
    if topics and len(distinct) >= 5 and coverage >= 0.5:
        return topics, "headings"

    total_pages = max(source_text.count("<<<PAGE "), 1)
    band = 8
    bands: list[dict] = []
    for start in range(1, total_pages + 1, band):
        stop = min(start + band - 1, total_pages)
        bands.append({
            "number": len(bands) + 1,
            "title": f"{start}\u2013{stop}-betlar",
            "book_page": start,
            "chapter": "",
            "text": "",
        })
    return bands, "pages"


def topics_from_facts(facts: dict[str, list[dict]], book: str) -> list[dict]:
    """Section headings are the topical spine of biology/literature books."""
    sections = facts.get("section") or facts.get("mavzu") or []
    seen: set[tuple[int, str]] = set()
    topics: list[dict] = []
    for item in sorted(sections, key=lambda i: (i["page"], i.get("number", ""))):
        title = clean(item.get("title", ""))
        if len(title) < 3:
            continue
        key = (int(item["page"]), title.lower())
        if key in seen:
            continue
        seen.add(key)
        topics.append({
            "number": len(topics) + 1,
            "title": title,
            "book_page": int(item["page"]),
            "chapter": clean(item.get("chapter", "")),
            "text": "",
            "heading_number": clean(item.get("number", "")),
        })
    return topics


def build_page_map(topics: list[dict]) -> list[tuple[int, dict]]:
    """[(first page, topic)] sorted, so any page resolves to the topic covering it."""
    ordered = sorted(topics, key=lambda t: t["book_page"])
    return [(int(t["book_page"]), t) for t in ordered]


def topic_for(page: int, page_map: list[tuple[int, dict]]) -> dict | None:
    found = None
    for start, topic in page_map:
        if start <= page:
            found = topic
        else:
            break
    return found


class Graph:
    def __init__(self, book: str, grade: int, quality: str):
        self.book = book
        self.grade = grade
        self.quality = quality
        self.entities: dict[str, dict] = {}
        self.relations: list[dict] = []
        self._relation_keys: set[tuple] = set()

    def entity_id(self, kind: str, name: str) -> str:
        return f"{slug(self.book, 24)}:{kind}:{slug(name)}"

    def add_entity(self, kind: str, name: str, page: int, evidence: str, topic: dict | None, **data) -> str:
        node_id = self.entity_id(kind, name)
        node = self.entities.get(node_id)
        if node is None:
            node = {
                "id": node_id,
                "kind": kind,
                "name": clean(name),
                "book": self.book,
                "grade": self.grade,
                "quality": self.quality,
                "page": page,
                "topic": topic["number"] if topic else None,
                "topic_title": (topic["title"] if topic else ""),
                "chapter": (topic["chapter"] if topic else ""),
                "evidence": [clean(evidence)][:1],
                "data": {k: v for k, v in data.items() if v not in ("", None, [], {})},
                "mentions": 1,
            }
            self.entities[node_id] = node
        else:
            node["mentions"] += 1
            if len(node["evidence"]) < 3 and clean(evidence) not in node["evidence"]:
                node["evidence"].append(clean(evidence))
            node["page"] = min(node["page"], page)
            for key, value in data.items():
                if value not in ("", None, [], {}) and key not in node["data"]:
                    node["data"][key] = value
        return node_id

    def relate(self, kind: str, source: str, target: str, **extra) -> None:
        if source == target or source not in self.entities or target not in self.entities:
            return
        key = (kind, source, target)
        if key in self._relation_keys:
            return
        self._relation_keys.add(key)
        relation = {"type": kind, "from": source, "to": target, "book": self.book}
        relation.update({k: v for k, v in extra.items() if v not in ("", None)})
        self.relations.append(relation)


def build_entities(graph: Graph, facts: dict[str, list[dict]], page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    """Create one node per canonical object; return kind -> node ids."""
    ids: dict[str, list[str]] = defaultdict(list)

    for item in facts.get("definition", []):
        topic = topic_for(item["page"], page_map)
        ids["term"].append(graph.add_entity(
            "term", item["term"], item["page"], item["evidence"], topic,
            definition=item.get("definition", ""),
        ))

    for item in facts.get("quantity", []):
        topic = topic_for(item["page"], page_map)
        ids["quantity"].append(graph.add_entity(
            "quantity", item["name"], item["page"], item["evidence"], topic,
            description=item.get("description", ""), unit=item.get("unit", ""),
        ))

    for item in facts.get("law", []):
        topic = topic_for(item["page"], page_map)
        ids["law"].append(graph.add_entity(
            "law", item["name"], item["page"], item["evidence"], topic,
            statement=item.get("statement", ""),
        ))

    for item in facts.get("scientist", []):
        topic = topic_for(item["page"], page_map)
        ids["scientist"].append(graph.add_entity(
            "scientist", item["name"], item["page"], item["evidence"], topic,
            statement=item.get("statement", ""),
        ))

    for item in facts.get("device", []):
        topic = topic_for(item["page"], page_map)
        ids["device"].append(graph.add_entity(
            "device", item["name"], item["page"], item["evidence"], topic,
            usage=item.get("usage", ""),
        ))

    for item in facts.get("phenomenon", []):
        topic = topic_for(item["page"], page_map)
        ids["phenomenon"].append(graph.add_entity(
            "phenomenon", item["name"], item["page"], item["evidence"], topic,
            description=item.get("description", ""),
        ))

    for item in facts.get("unit", []):
        topic = topic_for(item["page"], page_map)
        ids["unit"].append(graph.add_entity(
            "unit", item["name"], item["page"], item["evidence"], topic,
            symbol=item.get("symbol", ""), equivalence=item.get("equivalence", ""),
        ))

    for item in facts.get("classification", []):
        topic = topic_for(item["page"], page_map)
        ids["concept"].append(graph.add_entity(
            "concept", item["concept"], item["page"], item["evidence"], topic,
            items=item.get("items", ""),
        ))

    for item in facts.get("constant", []):
        topic = topic_for(item["page"], page_map)
        number = parse_number(item.get("value", ""))
        si = to_si(number.get("value"), item.get("unit", ""))
        ids["constant"].append(graph.add_entity(
            "constant", f"{item['symbol']} = {item['value']}", item["page"], item["evidence"], topic,
            symbol=item.get("symbol", ""), value=number.get("value"), raw_value=item.get("value", ""),
            unit=item.get("unit", ""), parsed=number.get("method", ""), **si,
        ))

    for item in facts.get("formula", []):
        topic = topic_for(item["page"], page_map)
        ids["formula"].append(graph.add_entity(
            "formula", item["expression"], item["page"], item["evidence"], topic,
            lhs=item.get("lhs", ""), rhs=item.get("rhs", ""),
        ))

    return ids


def link_quantities(graph: Graph, facts: dict) -> None:
    """Attach a unit to a quantity and merge quantity descriptions into terms."""
    units_by_symbol = {}
    for item in facts.get("unit", []):
        symbol = item.get("symbol", "").strip()
        if symbol:
            units_by_symbol.setdefault(slug(symbol), item)

    for node_id, node in graph.entities.items():
        if node["kind"] != "quantity":
            continue
        unit_text = node["data"].get("unit", "")
        symbol = ""
        match = re.search(r"\(([^)]{1,8})\)", unit_text)
        if match:
            symbol = match.group(1)
        elif unit_text:
            symbol = unit_text
        unit_item = units_by_symbol.get(slug(symbol)) if symbol else None
        if unit_item:
            unit_id = graph.entity_id("unit", unit_item["name"])
            graph.relate("quantity_unit", node_id, unit_id, symbol=symbol)


def build_relations(graph: Graph, facts: dict[str, list[dict]], ids: dict[str, list[str]],
                    page_map: list[tuple[int, dict]]) -> None:
    # topic edges
    for node_id, node in list(graph.entities.items()):
        if node["topic"] is not None:
            topic_id = graph.add_entity(
                "topic", f"{node['topic']}-mavzu", node["page"], node["evidence"][0], None,
                number=node["topic"], title=node["topic_title"], chapter=node["chapter"],
            )
            graph.relate("in_topic", node_id, topic_id)

    # formula -> quantity through known symbols
    for item in facts.get("formula", []):
        formula_id = graph.entity_id("formula", item["expression"])
        operators = set(re.findall(r"[A-Za-z\u0391-\u03c9\u0394]", item["expression"]))
        for symbol in sorted(operators):
            entry = SYMBOLS.get(symbol)
            if not entry:
                continue
            name, unit = entry
            quantity_id = graph.add_entity(
                "quantity", name, item["page"], item["evidence"], topic_for(item["page"], page_map),
                unit=unit, derived_from="formula",
            )
            graph.relate("formula_quantity", formula_id, quantity_id, symbol=symbol)

    # law -> scientist (statement mentions the scientist)
    scientists = {node["name"].lower(): node_id for node_id, node in graph.entities.items() if node["kind"] == "scientist"}
    for item in facts.get("law", []):
        law_id = graph.entity_id("law", item["name"])
        statement = item.get("statement", "").lower()
        for name, scientist_id in scientists.items():
            if name in statement:
                graph.relate("law_scientist", law_id, scientist_id)

    # device -> quantity (usage names a known quantity)
    grade_quantities = [
        (node["name"].lower(), node_id)
        for node_id, node in graph.entities.items()
        if node["kind"] == "quantity"
    ]
    for item in facts.get("device", []):
        device_id = graph.entity_id("device", item["name"])
        usage = item.get("usage", "").lower()
        for quantity_name, quantity_id in grade_quantities:
            if len(quantity_name) > 4 and quantity_name in usage:
                graph.relate("device_measures", device_id, quantity_id)

    # term -> phenomenon when a definition names a phenomenon
    for item in facts.get("phenomenon", []):
        phenomenon_id = graph.entity_id("phenomenon", item["name"])
        name = item["name"].lower()
        for node_id, node in graph.entities.items():
            if node["kind"] == "term" and name and name in node["name"].lower():
                graph.relate("term_phenomenon", node_id, phenomenon_id)

    # application -> device/phenomenon mentioned in the sentence
    for item in facts.get("application", []):
        application_id = graph.entity_id("application", item["statement"][:60])
        sentence = item["statement"].lower()
        for node_id, node in graph.entities.items():
            if node["kind"] in ("device", "phenomenon") and node["name"].lower() in sentence:
                graph.relate("application_of", application_id, node_id)


def add_application_nodes(graph: Graph, facts: dict[str, list[dict]], page_map) -> None:
    for item in facts.get("application", []):
        graph.add_entity("application", item["statement"][:60], item["page"], item["evidence"],
                         topic_for(item["page"], page_map), statement=item["statement"])


def build_seeds(graph: Graph, facts: dict[str, list[dict]], quiz_items: list[dict]) -> list[dict]:
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def distractors(kind: str, answer: str, topic: int | None, count: int = 3) -> list[str]:
        same_topic = [n["name"] for n in pool(kind) if n["topic"] == topic and n["name"] != answer]
        other = [n["name"] for n in pool(kind) if n["name"] != answer and n["topic"] != topic]
        picked: list[str] = []
        for candidate in same_topic + other:
            if candidate not in picked and candidate != answer:
                picked.append(candidate)
            if len(picked) == count:
                break
        return picked

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             explanation: str, difficulty: str) -> None:
        if len(options) < 4:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": [clean(o) for o in options],
            "answer": clean(answer),
            "answer_index": [clean(o) for o in options].index(clean(answer)),
            "explanation": clean(explanation),
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    # 1) term -> definition
    for node in pool("term"):
        definition = node["data"].get("definition", "")
        if not clear_definition(definition) or not good_name(node["name"]):
            continue
        others = [
            n["data"].get("definition", "") for n in pool("term")
            if n["name"] != node["name"] and clear_definition(n["data"].get("definition", ""))
        ]
        same_topic = [
            n["data"]["definition"] for n in pool("term")
            if n["topic"] == node["topic"] and n["name"] != node["name"]
            and clear_definition(n["data"].get("definition", ""))
        ]
        options = [definition] + (same_topic + [o for o in others if o not in same_topic])[:3]
        emit("term_definition", f"«{node['name']}» nima?", definition, options, node,
             f"Manba: {node['book']}, {node['page']}-bet.", "MEDIUM")

    # 2) quantity -> unit
    for node in pool("quantity"):
        unit = node["data"].get("unit", "")
        if not accepted_unit(unit):
            continue
        others = [n["data"].get("unit", "") for n in pool("quantity") if accepted_unit(n["data"].get("unit", ""))]
        options = [unit] + [u for u in dict.fromkeys(others) if u.lower() != unit.lower()][:3]
        emit("quantity_unit", f"«{node['name']}» qanday birlikda o\u2018lchanadi?", unit, options, node,
             f"Manba: {node['book']}, {node['page']}-bet.", "EASY")

    # 3) constant -> value
    for node in pool("constant"):
        value = node["data"].get("value")
        if value is None:
            continue
        unit = node["data"].get("unit", "")
        variants = [value, value * 2, value / 2, value * 10]
        options = [f"{v:g} {unit}".strip() for v in variants]
        answer = options[0]
        emit("constant_value", f"{node['data'].get('symbol', '')} doimiysining qiymati qancha?",
             answer, options, node,
             f"Manba: {node['book']}, {node['page']}-bet.", "HARD")

    # 4) law -> scientist
    scientist_links = defaultdict(list)
    for relation in graph.relations:
        if relation["type"] == "law_scientist":
            scientist_links[relation["from"]].append(relation["to"])
    for law_id, scientist_ids in scientist_links.items():
        law = graph.entities.get(law_id)
        scientist = graph.entities.get(scientist_ids[0])
        if not law or not scientist:
            continue
        others = distractors("scientist", scientist["name"], law["topic"])
        options = [scientist["name"]] + others
        emit("law_scientist", f"«{law['name']}» kimning nomi bilan bog\u2018liq?",
             scientist["name"], options, law,
             f"Manba: {law['book']}, {law['page']}-bet.", "MEDIUM")

    # 5) the book's own questions, passed through untouched
    for item in quiz_items:
        if item["kind"] != "mcq":
            continue
        seeds.append({
            "id": f"mcq:{slug(item['book'], 20)}:{item['page']}:{item['number']}",
            "template": "book_mcq",
            "question": clean(item["question"]),
            "options": [clean(o) for o in item["options"]],
            "answer": "",
            "answer_index": None,
            "explanation": "Darslikning o\u2018z test savoli (javob kitobda berilmagan).",
            "evidence": item["evidence"],
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "ocr" if item["book"] in OCR_BOOKS else "text",
            "difficulty": "MEDIUM",
            "entity": "",
        })
    return seeds


QUIZ_ITEM_KINDS = (
    "mcq", "problem", "task", "lab_work", "table", "figure",
    "genetics_problem", "exercise", "memorize",
)


def build_quiz_items(facts: dict[str, list[dict]], book: str, grade: int) -> list[dict]:
    items: list[dict] = []
    for kind in QUIZ_ITEM_KINDS:
        for item in facts.get(kind, []):
            record = dict(item)
            record["book"] = book
            record["grade"] = grade
            record["answer"] = record.get("answer", "")
            items.append(record)
    return items


CHEM_SOURCE = "Kimyo.txt"
PHYS_SOURCE = "Fizika.txt"

CHEM_ENTITY_SPECS = (
    # (fact kind, entity kind, name field, data fields)
    ("definition", "term", "term", ("definition",)),
    ("substance", "substance", "name", ("formula",)),
    ("equation", "reaction", "equation", ("reactants", "products")),
    ("element", "element", "name", ("symbol", "z")),
    ("property", "property", "property", ("substance",)),
    ("compound_class", "concept", "concept", ("items",)),
    ("key_term", "key_term", "term", ("topic_terms",)),
    ("law", "law", "name", ("statement",)),
    ("scientist", "scientist", "name", ("statement",)),
    ("apparatus", "device", "name", ("usage",)),
    ("quantity", "quantity", "name", ("description", "unit")),
    ("unit", "unit", "name", ("symbol", "equivalence")),
    ("integration", "application", "statement", ("statement",)),
)

REFERENCE_PATH = ROOT / DEFAULT_CHEM_SUBJECT / "reference" / "periodic_table.json"


def load_periodic_table() -> list[dict]:
    if not REFERENCE_PATH.exists():
        return []
    return json.loads(REFERENCE_PATH.read_text(encoding="utf-8")).get("elements", [])


def build_reference_entities(page_map: list[tuple[int, dict]] | None = None) -> list[dict]:
    """All 118 elements as standalone nodes marked `source: reference`."""
    nodes = []
    for entry in load_periodic_table():
        nodes.append({
            "id": f"reference:element:{slug(entry['name_uz'])}",
            "kind": "element",
            "name": entry["name_uz"],
            "book": "reference",
            "grade": 0,
            "quality": "reference",
            "page": 0,
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "evidence": ["Mendeleyev davriy jadvali (ma'lumotnoma)"],
            "data": {
                "symbol": entry["symbol"],
                "z": entry["z"],
                "period": entry["period"],
                "group": entry["group"],
                "category": entry["category"],
                "name_en": entry["name_en"],
                "source": "reference",
            },
            "mentions": 0,
        })
    return nodes


def build_reference_seeds(nodes: list[dict], allowed_symbols: set[str] | None = None) -> list[dict]:
    """symbol -> name, name -> symbol and atomic number questions.

    Only elements the textbooks actually mention are allowed by default: the
    reference table describes all 118 elements, but questions about elements
    that never appear in a book are excluded (see content/RULES.md).
    Distractors still come from the full table, so four options stay available.
    """
    all_nodes = nodes
    targets = [node for node in all_nodes
               if allowed_symbols is None or node["data"]["symbol"] in allowed_symbols]
    seeds: list[dict] = []
    names = [node["name"] for node in all_nodes]
    symbols = [node["data"]["symbol"] for node in all_nodes]
    numbers = [node["data"]["z"] for node in all_nodes]
    positions = {node["id"]: index for index, node in enumerate(all_nodes)}
    names = [node["name"] for node in nodes]
    symbols = [node["data"]["symbol"] for node in nodes]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict, difficulty: str) -> None:
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": question,
            "options": options,
            "answer": answer,
            "answer_index": options.index(answer),
            "explanation": "Mendeleyev davriy jadvali bo\u2018yicha.",
            "evidence": node["evidence"][0],
            "page": 0,
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": "reference",
            "grade": 0,
            "quality": "reference",
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def neighbours(values: list[str], index: int, count: int = 3) -> list[str]:
        picks: list[str] = []
        step = 1
        while len(picks) < count and step < len(values):
            for candidate in (values[(index + step) % len(values)], values[(index - step) % len(values)]):
                if candidate not in picks and candidate != values[index]:
                    picks.append(candidate)
                if len(picks) == count:
                    break
            step += 1
        return picks

    for node in targets:
        index = positions[node["id"]]
        symbol = node["data"]["symbol"]
        name = node["name"]
        emit("element_name", f"{symbol} \u2014 qaysi kimyoviy element?", name,
             [name] + neighbours(names, index), node, "EASY")
        emit("element_symbol", f"\u00ab{name}\u00bb elementining belgisi qaysi?", symbol,
             [symbol] + neighbours(symbols, index), node, "EASY")
        emit("element_number", f"{symbol} elementining tartib raqami nechchi?",
             str(node["data"]["z"]),
             [str(node["data"]["z"])] + [str(x) for x in neighbours(numbers, index)],
             node, "MEDIUM")
    return seeds


def build_chem_entities(graph: Graph, facts: dict[str, list[dict]],
                        page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fact_kind, entity_kind, name_field, data_fields in CHEM_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = item.get(name_field, "")
            if not name:
                continue
            topic = topic_for(item["page"], page_map)
            data = {field: item.get(field, "") for field in data_fields}
            ids[entity_kind].append(graph.add_entity(
                entity_kind, name, item["page"], item["evidence"], topic,
                source_kind=fact_kind, **data,
            ))
    for item in facts.get("apparatus", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("device", item["name"], item["page"], item["evidence"], topic,
                         usage=item.get("usage", ""), source_kind="apparatus")
    for item in facts.get("application", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("application", item["statement"][:60], item["page"], item["evidence"],
                         topic, statement=item.get("statement", ""), source_kind="application")
    return ids


def build_chem_relations(graph: Graph, facts: dict[str, list[dict]]) -> None:
    """Link reactions to substances, properties to substances, laws to scientists."""
    formulas: dict[str, str] = {}
    for node_id, node in graph.entities.items():
        if node["kind"] == "substance":
            formula = node["data"].get("formula", "")
            if formula:
                formulas.setdefault(formula, node_id)

    for node_id, node in graph.entities.items():
        if node["kind"] == "reaction":
            species = list(node["data"].get("reactants", [])) + list(node["data"].get("products", []))
            for formula in species:
                target = formulas.get(formula)
                if target:
                    graph.relate("reaction_substance", node_id, target, formula=formula)
        elif node["kind"] == "property":
            formula = node["data"].get("substance", "")
            target = formulas.get(formula)
            if target:
                graph.relate("substance_property", target, node_id)

    scientists = {node["name"].lower(): node_id for node_id, node in graph.entities.items()
                  if node["kind"] == "scientist"}
    for node_id, node in graph.entities.items():
        if node["kind"] == "law":
            statement = node["data"].get("statement", "").lower()
            for name, scientist_id in scientists.items():
                if name in statement:
                    graph.relate("law_scientist", node_id, scientist_id)
        elif node["kind"] == "application":
            statement = node["data"].get("statement", "").lower()
            for other_id, other in graph.entities.items():
                if other["kind"] in ("substance", "device") and other["name"].lower() in statement:
                    graph.relate("application_of", node_id, other_id)


def build_chem_seeds(graph: Graph, quiz_items: list[dict]) -> list[dict]:
    """Chemistry question seeds: term, substance<->formula, element, reaction, unit, book mcq."""
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str = "MEDIUM") -> None:
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": [clean(o) for o in options],
            "answer": clean(answer),
            "answer_index": [clean(o) for o in options].index(clean(answer)),
            "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def distract(pool_items: list[dict], answer: str, topic: int | None, field: str = "name") -> list[str]:
        same = [n.get(field) or n["name"] for n in pool_items
                if n["topic"] == topic and (n.get(field) or n["name"]) != answer]
        other = [n.get(field) or n["name"] for n in pool_items if (n.get(field) or n["name"]) != answer]
        picked: list[str] = []
        for candidate in same + other:
            if candidate and candidate not in picked and candidate != answer:
                picked.append(candidate)
            if len(picked) == 3:
                break
        return picked

    # 1) term -> definition
    for node in pool("term"):
        definition = node["data"].get("definition", "")
        if not clear_definition(definition) or not good_name(node["name"]):
            continue
        others = [n["data"].get("definition", "") for n in pool("term")
                  if n["name"] != node["name"] and clear_definition(n["data"].get("definition", ""))]
        same = [n["data"]["definition"] for n in pool("term")
                if n["topic"] == node["topic"] and n["name"] != node["name"]
                and clear_definition(n["data"].get("definition", ""))]
        options = [definition] + (same + [o for o in others if o not in same])[:3]
        emit("term_definition", f"\u00ab{node['name']}\u00bb nima?", definition, options, node)

    # 2) formula -> substance name ("H2SO4 qanday modda?")
    for node in pool("substance"):
        formula = node["data"].get("formula", "")
        if not formula or (len(formula) <= 2 and formula.isalpha()):
            continue  # bare "H" is an element, not a substance
        options = [node["name"]] + distract(pool("substance"), node["name"], node["topic"])
        emit("substance_formula", f"{formula} \u2014 qanday modda?", node["name"], options, node, "EASY")

    # 3) substance name -> formula
    for node in pool("substance"):
        formula = node["data"].get("formula", "")
        if not formula or (len(formula) <= 2 and formula.isalpha()):
            continue
        others = [n["data"].get("formula", "") for n in pool("substance") if n["data"].get("formula") != formula]
        options = [formula] + [f for f in dict.fromkeys(others)][:3]
        emit("substance_from_name", f"\u00ab{node['name']}\u00bb moddasining formulasi qanday?",
             formula, options, node, "EASY")

    # 4) element symbol -> name
    for node in pool("element"):
        symbol = node["data"].get("symbol", "")
        if not symbol:
            continue
        options = [node["name"]] + distract(pool("element"), node["name"], node["topic"])
        emit("element_name", f"{symbol} \u2014 qaysi kimyoviy element?", node["name"], options, node, "EASY")

    # 5) reaction products (skip equations whose right side was cut by the text layer)
    product_sets = []
    for node in pool("reaction"):
        if node["data"].get("partial") in (True, "True", "true"):
            continue
        products = node["data"].get("products", [])
        if products:
            product_sets.append(" + ".join(products))
    for node in pool("reaction"):
        if node["data"].get("partial") in (True, "True", "true"):
            continue
        reactants = node["data"].get("reactants", [])
        products = node["data"].get("products", [])
        if not reactants or not products:
            continue
        if len(reactants) < 2 and len(products) < 2:
            continue  # "B -> C" style fragments say nothing on their own
        answer = " + ".join(products)
        options = [answer] + [p for p in dict.fromkeys(product_sets) if p != answer][:3]
        emit("reaction_products", f"{' + '.join(reactants)} \u2192 ? Reaksiya mahsulotini toping.",
             answer, options, node, "HARD")

    # 6) quantity -> unit
    for node in pool("quantity"):
        unit = node["data"].get("unit", "")
        if not accepted_unit(unit):
            continue
        options = [unit] + [n["data"].get("unit", "") for n in pool("quantity")
                            if accepted_unit(n["data"].get("unit", "")) and n["data"].get("unit") != unit][:3]
        emit("quantity_unit", f"\u00ab{node['name']}\u00bb qanday birlikda o\u2018lchanadi?",
             unit, options, node, "EASY")

    # 7) the book's own questions
    for item in quiz_items:
        if item["kind"] != "mcq":
            continue
        seeds.append({
            "id": f"mcq:{slug(item['book'], 20)}:{item['page']}:{item['number']}",
            "template": "book_mcq",
            "question": clean(item["question"]),
            "options": [clean(o) for o in item["options"]],
            "answer": "",
            "answer_index": None,
            "explanation": "Darslikning o\u2018z test savoli.",
            "evidence": item["evidence"],
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "ocr" if item["book"] in OCR_BOOKS else "text",
            "difficulty": "MEDIUM",
            "entity": "",
        })
    return seeds


# ---------------------------------------------------------------------------
# Biologiya
# ---------------------------------------------------------------------------

BIO_ENTITY_SPECS = (
    # (fact kind, entity kind, name field, data fields)
    ("definition", "term", "term", ("definition",)),
    ("disease", "disease", "name", ("statement",)),
    ("enzyme", "enzyme", "name", ("statement",)),
    ("hormone", "hormone", "name", ("statement",)),
    ("biomolecule", "biomolecule", "name", ("statement",)),
    ("process", "process", "name", ("statement",)),
    ("organelle", "organelle", "name", ("statement",)),
    ("law", "law", "name", ("statement",)),
    ("scientist", "scientist", "name", ("statement",)),
    ("classification", "taxon", "name", ("group",)),
    ("function", "function", "subject", ("value",)),
    ("role", "role", "subject", ("value",)),
    ("feeding", "feeding", "prey", ("statement",)),
    ("habitat", "habitat", "place", ("statement",)),
    ("key_term", "key_term", "term", ("topic_terms",)),
    ("figure", "figure", "caption", ("number",)),
    ("table", "table", "caption", ("number",)),
    ("lab_work", "lab_work", "title", ()),
)

BIO_VITAMINS = ROOT / DEFAULT_BIO_SUBJECT / "reference" / "vitamins.json"


def build_biology_entities(graph: Graph, facts: dict[str, list[dict]],
                           page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fact_kind, entity_kind, name_field, data_fields in BIO_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = item.get(name_field, "")
            if not name:
                continue
            topic = topic_for(item["page"], page_map)
            data = {field: item.get(field, "") for field in data_fields}
            ids[entity_kind].append(graph.add_entity(
                entity_kind, name, item["page"], item["evidence"], topic,
                source_kind=fact_kind, **data,
            ))

    for item in facts.get("vitamin", []):
        letter = item.get("letter", "")
        if not letter:
            continue
        topic = topic_for(item["page"], page_map)
        ids["vitamin"].append(graph.add_entity(
            "vitamin", f"{letter} vitamini", item["page"], item["evidence"], topic,
            letter=letter, statement=item.get("statement", ""), source_kind="vitamin",
        ))

    for item in facts.get("experiment", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("experiment", item["description"][:60], item["page"], item["evidence"],
                         topic, description=item.get("description", ""))
    for item in facts.get("application", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("application", item["statement"][:60], item["page"], item["evidence"],
                         topic, statement=item.get("statement", ""))
    for item in facts.get("history", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("event", item["statement"][:60], item["page"], item["evidence"], topic,
                         year=item.get("year", ""), statement=item.get("statement", ""))
    return ids


def _name_index(graph: Graph) -> dict[str, list[str]]:
    index: dict[str, list[str]] = defaultdict(list)
    for node_id, node in graph.entities.items():
        index[node["name"].lower()].append(node_id)
    return index


def build_biology_relations(graph: Graph, facts: dict[str, list[dict]]) -> None:
    index = _name_index(graph)

    # "X vazifasi - Y": link the function to the entity X when the book defines X
    for node_id, node in graph.entities.items():
        if node["kind"] not in ("function", "role"):
            continue
        subject = (node["data"].get("subject") or "").lower()
        for target in index.get(subject, []):
            if target != node_id and graph.entities[target]["kind"] in (
                "term", "organelle", "process", "biomolecule", "taxon", "disease",
            ):
                graph.relate("performs", target, node_id)

    # classification -> group node
    for node_id, node in graph.entities.items():
        if node["kind"] == "taxon":
            group = node["data"].get("group", "")
            if not group:
                continue
            group_id = graph.add_entity("taxon_group", group, node["page"],
                                        node["evidence"][0], None)
            graph.relate("is_a", node_id, group_id)

    processes = [(n["name"].lower(), i) for i, n in graph.entities.items()
                 if n["kind"] == "process"]
    for node_id, node in graph.entities.items():
        statement = (node["data"].get("statement") or node["data"].get("value") or "").lower()
        if node["kind"] in ("enzyme", "hormone", "biomolecule", "organelle") and statement:
            for name, process_id in processes:
                if name in statement and process_id != node_id:
                    graph.relate("used_in", node_id, process_id)
        elif node["kind"] == "application":
            for other_id, other in graph.entities.items():
                if other["kind"] in ("process", "organelle", "enzyme") and \
                        other["name"].lower() in statement:
                    graph.relate("application_of", node_id, other_id)

    # law -> scientist named in the same statement
    scientists = [(n["name"].lower(), i) for i, n in graph.entities.items()
                  if n["kind"] == "scientist"]
    for node_id, node in graph.entities.items():
        if node["kind"] != "law":
            continue
        statement = node["data"].get("statement", "")
        for name, scientist_id in scientists:
            if name and re.search(rf"\b{re.escape(name)}\b", statement, re.IGNORECASE):
                graph.relate("proved_by", node_id, scientist_id)

    # key_term -> term with the same name
    for node_id, node in graph.entities.items():
        if node["kind"] != "key_term":
            continue
        for target in index.get(node["name"].lower(), []):
            if graph.entities[target]["kind"] == "term" and target != node_id:
                graph.relate("defined_in", target, node_id)


def build_biology_seeds(graph: Graph, facts: dict[str, list[dict]],
                        quiz_items: list[dict]) -> list[dict]:
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str = "MEDIUM") -> None:
        options = [clean(o) for o in options]
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": options,
            "answer": clean(answer),
            "answer_index": options.index(clean(answer)),
            "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def distract(others: list[str], answer: str, topic: int | None) -> list[str]:
        same = [o for o in others if o and o != answer]
        picked: list[str] = []
        for candidate in same:
            if candidate not in picked:
                picked.append(candidate)
            if len(picked) == 3:
                break
        return picked

    # 1) atama -> ta'rif
    for node in pool("term"):
        definition = node["data"].get("definition", "")
        if not clear_definition(definition) or not good_name(node["name"]):
            continue
        others = [n["data"].get("definition", "") for n in pool("term")
                  if n["name"] != node["name"] and clear_definition(n["data"].get("definition", ""))]
        emit("term_definition", f"\u00ab{node['name']}\u00bb nima?", definition,
             [definition] + distract(others, definition, node["topic"]), node)

    # 2) "X vazifasi - Y" — only when the book actually defines X
    for relation in graph.relations:
        if relation["type"] != "performs":
            continue
        node = graph.entities.get(relation["to"])
        subject = graph.entities.get(relation["from"])
        if not node or not subject:
            continue
        value = node["data"].get("value", "")
        if not clear_definition(value):
            continue
        others = [n["data"].get("value", "") for n in pool("function")
                  if n["id"] != node["id"] and clear_definition(n["data"].get("value", ""))]
        emit("function_value", f"\u00ab{subject['name']}\u00bb ning vazifasi nima?", value,
             [value] + distract(others, value, node["topic"]), node)

    # 3) N-§ -> mavzu nomi (bo'limlar topic tugunlari, savol faktlardan quriladi)
    sections = [item for item in facts.get("section", []) if item.get("number") and item.get("title")]
    for item in sections:
        number, title = item["number"], item["title"]
        others = [other["title"] for other in sections if other["title"] != title]
        node = {
            "id": f"section:{slug(item['book'], 20)}:{number}",
            "kind": "section",
            "name": title,
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "ocr" if item["book"] in OCR_BOOKS else "text",
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "evidence": [item["evidence"]],
        }
        emit("section_title", f"{number}-§ qanday mavzuga bag\u2018ishlangan?", title,
             [title] + distract(others, title, None), node, "EASY")

    # 4) N-rasm -> izoh
    for node in pool("figure"):
        number = node["data"].get("number", "")
        caption = node["name"]
        if not number or len(caption) < 8:
            continue
        others = [n["name"] for n in pool("figure")
                  if n["id"] != node["id"] and len(n["name"]) >= 8]
        emit("figure_caption", f"{number}-rasmda nima tasvirlangan?", caption,
             [caption] + distract(others, caption, node["topic"]), node, "EASY")

    # 5) sistematik guruh
    for node in pool("taxon"):
        group = node["data"].get("group", "")
        if not group:
            continue
        others = [n["data"].get("group", "") for n in pool("taxon")
                  if n["data"].get("group") and n["data"].get("group") != group]
        emit("taxon_group", f"\u00ab{node['name']}\u00bb qaysi guruhga kiradi?", group,
             [group] + distract(others, group, node["topic"]), node, "HARD")

    # 6) qonun -> olim
    for relation in graph.relations:
        if relation["type"] != "proved_by":
            continue
        law = graph.entities.get(relation["from"])
        scientist = graph.entities.get(relation["to"])
        if not law or not scientist:
            continue
        others = [n["name"] for n in pool("scientist") if n["name"] != scientist["name"]]
        emit("law_scientist", f"\u00ab{law['name']}\u00bb kimning nomi bilan bog\u2018liq?",
             scientist["name"], [scientist["name"]] + distract(others, scientist["name"], None),
             law)

    # 7) darslikning o'z test savollari (javob kaliti bo'lmagan masalalar quiz_items da qoladi)
    for item in quiz_items:
        if item["kind"] != "mcq":
            continue
        seeds.append({
            "id": f"{item['kind']}:{slug(item['book'], 20)}:{item['page']}:{item.get('number') or slug(item['evidence'], 12)}",
            "template": "book_" + item["kind"],
            "question": clean(item.get("question") or item.get("statement", "")),
            "options": [clean(o) for o in item.get("options", [])],
            "answer": clean(item.get("answer", "")),
            "answer_index": None,
            "explanation": "Darslikning o\u2018z test savoli.",
            "evidence": item["evidence"],
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "ocr" if item["book"] in OCR_BOOKS else "text",
            "difficulty": "MEDIUM",
            "entity": "",
        })
    return seeds


# ---------------------------------------------------------------------------
# Adabiyot
# ---------------------------------------------------------------------------

LIT_ENTITY_SPECS = (
    ("definition", "term", "term", ("definition",)),
    ("author", "author", "name", ("born", "died")),
    ("work", "work", "title", ("mentions",)),
    ("work_genre", "work_ref", "title", ("genre",)),
    ("genre", "genre", "name", ("statement",)),
    ("prosody", "prosody_term", "name", ("statement",)),
    ("movement", "movement", "name", ("statement",)),
    ("hero", "hero", "name", ("statement",)),
    ("scholar", "scholar", "name", ("statement",)),
    ("history", "event", "statement", ("year",)),
)

LIT_GENRES = ROOT / DEFAULT_LIT_SUBJECT / "reference" / "genres.json"
LIT_PROSODY = ROOT / DEFAULT_LIT_SUBJECT / "reference" / "prosody.json"


def build_literature_entities(graph: Graph, facts: dict[str, list[dict]],
                              page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fact_kind, entity_kind, name_field, data_fields in LIT_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = item.get(name_field, "")
            if not name:
                continue
            topic = topic_for(item["page"], page_map)
            data = {field: item.get(field, "") for field in data_fields}
            ids[entity_kind].append(graph.add_entity(
                entity_kind, name, item["page"], item["evidence"], topic,
                source_kind=fact_kind, **data,
            ))

    for item in facts.get("section", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("section", item["title"], item["page"], item["evidence"], topic,
                         source_kind="section")
    for item in facts.get("poem", []):
        first_line = item.get("lines", [""])[0][:60]
        if len(first_line) < 8:
            continue
        topic = topic_for(item["page"], page_map)
        graph.add_entity("poem", first_line, item["page"], item["evidence"], topic,
                         line_count=item.get("line_count", 0), text=item.get("text", ""))
    for item in facts.get("exercise", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("exercise", item["task"][:60], item["page"], item["evidence"], topic,
                         task=item.get("task", ""), number=item.get("number", ""))
    for item in facts.get("memorize", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("memorize", item["task"][:60], item["page"], item["evidence"], topic,
                         task=item.get("task", ""))
    for item in facts.get("translation", []):
        topic = topic_for(item["page"], page_map)
        graph.add_entity("translation", item["statement"][:60], item["page"], item["evidence"],
                         topic, statement=item.get("statement", ""))
    return ids


def build_literature_relations(graph: Graph, facts: dict[str, list[dict]]) -> None:
    index = _name_index(graph)
    authors = [(i, n) for i, n in graph.entities.items() if n["kind"] == "author"]
    works = [(i, n) for i, n in graph.entities.items() if n["kind"] == "work"]
    movements = [(i, n) for i, n in graph.entities.items() if n["kind"] == "movement"]

    # muallif -> asar: eng yaqin muallif (bir bo'lim yoki bir sahifa)
    for work_id, work in works:
        candidates = [
            (abs(work["page"] - author["page"]), author["page"] > work["page"], author_id)
            for author_id, author in authors
            if (work["topic"] is not None and work["topic"] == author["topic"])
            or work["page"] == author["page"]
        ]
        if not candidates:
            continue
        candidates.sort()
        best = candidates[0][0]
        for distance, _after, author_id in candidates:
            if distance == best:
                graph.relate("wrote", author_id, work_id)

    # she'r -> shoir (eng yaqin muallif, bir bo'limda)
    poems = [(i, n) for i, n in graph.entities.items() if n["kind"] == "poem"]
    for poem_id, poem in poems:
        candidates = [
            (abs(poem["page"] - author["page"]), author["page"] > poem["page"], author_id)
            for author_id, author in authors
            if (poem["topic"] is not None and poem["topic"] == author["topic"])
            or poem["page"] == author["page"]
        ]
        if not candidates:
            continue
        candidates.sort()
        best = candidates[0][0]
        for distance, _after, author_id in candidates:
            if distance == best:
                graph.relate("authored_poem", author_id, poem_id)

    # asar -> janr (work_genre)
    for node_id, node in list(graph.entities.items()):
        if node["kind"] != "work_ref":
            continue
        genre = node["data"].get("genre", "")
        if not genre:
            continue
        genre_id = graph.add_entity("genre", genre, node["page"], node["evidence"][0], None)
        graph.relate("in_genre", node_id, genre_id)

    # muallif -> adabiy oqim
    for movement_id, movement in movements:
        for author_id, author in authors:
            if movement["topic"] is not None and movement["topic"] == author["topic"]:
                graph.relate("in_movement", author_id, movement_id)

    # atama -> ta'rif bog'lanishi (keyingi savollar uchun)
    for node_id, node in graph.entities.items():
        if node["kind"] == "hero":
            statement = node["data"].get("statement", "")
            for work_id, work in works:
                if work["name"].lower() in statement.lower():
                    graph.relate("appears_in", node_id, work_id)


def build_literature_seeds(graph: Graph, quiz_items: list[dict]) -> list[dict]:
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str = "MEDIUM") -> None:
        options = [clean(o) for o in options]
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": options,
            "answer": clean(answer),
            "answer_index": options.index(clean(answer)),
            "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def others(values: list[str], answer: str) -> list[str]:
        picked: list[str] = []
        for value in values:
            if value and value != answer and value not in picked:
                picked.append(value)
            if len(picked) == 3:
                break
        return picked

    # 1) atama -> ta'rif
    for node in pool("term"):
        definition = node["data"].get("definition", "")
        if not clear_definition(definition) or not good_name(node["name"]):
            continue
        values = [n["data"].get("definition", "") for n in pool("term")
                  if n["name"] != node["name"] and clear_definition(n["data"].get("definition", ""))]
        emit("term_definition", f"\u00ab{node['name']}\u00bb nima?", definition,
             [definition] + others(values, definition), node)

    # 2) muallif -> tug'ilgan yili
    for node in pool("author"):
        born = node["data"].get("born", "")
        if not born.isdigit():
            continue
        years = [n["data"].get("born", "") for n in pool("author") if n["id"] != node["id"]]
        emit("author_born", f"{node['name']} qachon tug\u2018ilgan?", born,
             [born] + others(years, born), node, "HARD")

    # 3) asar -> muallif
    for relation in graph.relations:
        if relation["type"] != "wrote":
            continue
        author = graph.entities.get(relation["from"])
        work = graph.entities.get(relation["to"])
        if not author or not work:
            continue
        names = [n["name"] for n in pool("author") if n["name"] != author["name"]]
        emit("work_author", f"\u00ab{work['name']}\u00bb asari qaysi muallif qalamiga mansub?",
             author["name"], [author["name"]] + others(names, author["name"]), work)

    # 4) she'r -> shoir
    for relation in graph.relations:
        if relation["type"] != "authored_poem":
            continue
        author = graph.entities.get(relation["from"])
        poem = graph.entities.get(relation["to"])
        if not author or not poem:
            continue
        first_line = poem["name"]
        if len(first_line) < 12:
            continue
        names = [n["name"] for n in pool("author") if n["name"] != author["name"]]
        emit("poem_author",
             f"\u00ab{first_line}\u00bb misralari qaysi ijodkor qalamiga mansub?",
             author["name"], [author["name"]] + others(names, author["name"]), poem, "HARD")

    # 4) asar -> janr
    for node in pool("work_ref"):
        genre = node["data"].get("genre", "")
        if not genre:
            continue
        genres = [n["name"] for n in pool("genre") if n["name"] != genre]
        emit("work_genre", f"\u00ab{node['name']}\u00bb qaysi janrda yozilgan?", genre,
             [genre] + others(genres, genre), node)

    # 5) she'riy atama bo'yicha savollar ma'lumotnoma faylidan olinadi
    #    (build_definition_seeds), shu yerda faqat darslik savollari qoladi.

    # 5) darslikning o'z savollari
    for item in quiz_items:
        if item["kind"] != "mcq":
            continue
        seeds.append({
            "id": f"mcq:{slug(item['book'], 20)}:{item['page']}:{item['number']}",
            "template": "book_mcq",
            "question": clean(item["question"]),
            "options": [clean(o) for o in item["options"]],
            "answer": "",
            "answer_index": None,
            "explanation": "Darslikning o\u2018z test savoli.",
            "evidence": item["evidence"],
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "ocr" if item["book"] in OCR_BOOKS else "text",
            "difficulty": "MEDIUM",
            "entity": "",
        })
    return seeds


# ---------------------------------------------------------------------------
# Ma'lumotnoma (reference) fayllar
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Geografiya (data_interpretation: xarita / jadval / statistika)
# ---------------------------------------------------------------------------

GEO_ENTITY_SPECS = (
    ("definition", "term", "term", ("definition",)),
    ("figure", "figure", "caption", ("number",)),
    ("map", "map", "caption", ("number",)),
    ("table", "table", "caption", ("number",)),
    ("statistic", "statistic", "subject", ("value", "unit")),
    ("climate", "climate", "zone", ("statement",)),
    ("region", "region", "name", ("statement",)),
    ("process", "process", "name", ("statement",)),
    ("history", "event", "statement", ("year",)),
    ("application", "application", "statement", ()),
    ("key_term", "key_term", "term", ("topic_terms",)),
    ("task", "task", "task", ("number",)),
)

GEO_NUMBER = re.compile(r"^\d{1,3}(?:[ \u00a0]\d{3})*(?:[.,]\d+)?$|^\d+(?:[.,]\d+)?$")
GEO_LABEL_HEADER = re.compile(r"(?i)davlat|mamlakat|hudud|mintaqa|orol|tuman|viloyat")
GEO_CLIMATE_ZONES = (
    "subekvatorial", "ekvatorial", "subtropik", "tropik", "subarktik", "arktik",
    "antarktik", "mo\u2018tadil", "yarim cho\u2018l", "cho\u2018l", "musson", "kontinental",
)
# Only nominalised process names make a usable "which process is this?" question;
# "borish", "chiqarish", "tarqalish" are verb fragments, not geography terms.
GEO_PROCESS_OK = re.compile(r"(?:lanish|lashish|lashuv|lashtirish|siya|tsiya|atsiya)$")
GEO_PROCESS_EXTRA = {"sug\u2018orish", "eroziya"}


def blank_words(text: str, words) -> str:
    for word in sorted(words, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(word)}\b", "____", text, flags=re.IGNORECASE)
    return text


def geo_numeric(text: str) -> bool:
    return bool(GEO_NUMBER.match(clean(str(text))))


def build_geography_entities(graph: Graph, facts: dict[str, list[dict]],
                             page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fact_kind, entity_kind, name_field, data_fields in GEO_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            if len(name) < 3:
                continue
            topic = topic_for(item["page"], page_map)
            data = {field: item.get(field, "") for field in data_fields}
            ids[entity_kind].append(graph.add_entity(
                entity_kind, name, item["page"], item["evidence"], topic,
                source_kind=fact_kind, **data,
            ))

    for item in facts.get("table_row", []):
        label = clean(item.get("row_label", ""))
        if len(label) < 2:
            continue
        number = clean(item.get("table", ""))
        name = f"{number}-jadval: {label}" if number else label
        graph.add_entity(
            "table_row", name, item["page"], item["evidence"],
            topic_for(item["page"], page_map),
            source_kind="table_row", table=number, caption=clean(item.get("caption", "")),
            row_label=label, headers=item.get("headers", []), values=item.get("values", []),
        )

    for item in facts.get("section", []):
        title = clean(item.get("title", ""))
        if len(title) < 3:
            continue
        graph.add_entity("section", title, item["page"], item["evidence"],
                         topic_for(item["page"], page_map), source_kind="section",
                         number=clean(item.get("number", "")),
                         chapter=clean(item.get("chapter", "")))
    return ids


def build_geography_relations(graph: Graph, facts: dict[str, list[dict]]) -> None:
    regions = [n for n in graph.entities.values() if n["kind"] == "region"]
    processes = [n for n in graph.entities.values() if n["kind"] == "process"]
    tables = {n["data"].get("number"): n["id"]
              for n in graph.entities.values() if n["kind"] == "table"}

    for node in graph.entities.values():
        text = (node["evidence"][0] if node["evidence"] else node["name"]).lower()
        if node["kind"] == "table_row":
            table_id = tables.get(node["data"].get("table"))
            if table_id:
                graph.relate("row_of", node["id"], table_id)
        elif node["kind"] in ("climate", "statistic", "map"):
            for region in regions:
                if region["name"].lower() in text:
                    graph.relate("about_region", node["id"], region["id"])
        elif node["kind"] == "application":
            for process in processes:
                if process["name"].lower() in text:
                    graph.relate("application_of", node["id"], process["id"])


def build_geography_seeds(graph: Graph, facts: dict[str, list[dict]],
                          quiz_items: list[dict]) -> list[dict]:
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str = "MEDIUM") -> None:
        if not node["evidence"] or len(clean(node["evidence"][0])) < 12:
            return  # R1: a question without a citable source is not emitted
        answer = clean(answer)
        cleaned: list[str] = []
        for option in options:
            option = clean(option)
            if option and option not in cleaned:
                cleaned.append(option)
        if answer not in cleaned or len(cleaned) < 4:
            return
        cleaned.remove(answer)
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": [answer] + cleaned[:3],
            "answer": answer,
            "answer_index": 0,
            "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def others(values: list[str], answer: str, limit: int = 3) -> list[str]:
        picked: list[str] = []
        for value in values:
            value = clean(value)
            if value and value != answer and value not in picked:
                picked.append(value)
            if len(picked) == limit:
                break
        return picked

    def nearby(nodes: list[dict], node: dict, limit: int = 3) -> list[dict]:
        """Same book first, closest pages first, so options differ per question."""
        same_book = [n for n in nodes
                     if n["id"] != node["id"] and n["book"] == node["book"]]
        return sorted(same_book, key=lambda n: (abs(n["page"] - node["page"]), n["id"]))[:limit]

    # 1) atama -> ta'rif
    for node in pool("term"):
        definition = node["data"].get("definition", "")
        if not clear_definition(definition) or not good_name(node["name"]):
            continue
        related = nearby(pool("term"), node, 6)
        pool_defs = [n["data"].get("definition", "") for n in related
                     if clear_definition(n["data"].get("definition", ""))]
        emit("term_definition", f"\u00ab{node['name']}\u00bb nima?", definition,
             [definition] + others(pool_defs, definition), node)

    # 2) N-§ -> mavzu nomi
    sections = [item for item in facts.get("section", [])
                if item.get("number") and item.get("title") and item.get("marker", "\u00a7") == "\u00a7"]
    for item in sections:
        number, title = item["number"], item["title"]
        node = {
            "id": f"section:{slug(item['book'], 20)}:{number}",
            "kind": "section",
            "name": title,
            "book": item["book"],
            "grade": item.get("grade", 0),
            "quality": "text",
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": item.get("chapter", ""),
            "evidence": [item["evidence"]],
        }
        titles = [other["title"] for other in sections if other["title"] != title]
        emit("section_title", f"{number}-§ qanday mavzuga bag\u2018ishlangan?", title,
             [title] + others(titles, title), node, "EASY")

    # 3) rasm / xarita izohi
    for kind, template, prompt in (
        ("figure", "figure_caption", "{number}-rasmda nima tasvirlangan?"),
        ("map", "map_caption", "{number}-rasmda qaysi xarita ko\u2018rsatilgan?"),
    ):
        nodes = pool(kind)
        for node in nodes:
            number = node["data"].get("number", "")
            caption = node["name"]
            if not number or len(caption) < 8:
                continue
            captions = [n["name"] for n in nearby(nodes, node, 6) if len(n["name"]) >= 8]
            emit(template, prompt.format(number=number), caption,
                 [caption] + others(captions, caption), node, "EASY")

    # 4) N-jadval -> izoh
    tables = pool("table")
    for node in tables:
        number = node["data"].get("number", "")
        caption = node["name"]
        if not number or len(caption) < 8:
            continue
        captions = [n["name"] for n in nearby(tables, node, 6) if len(n["name"]) >= 8]
        emit("table_caption", f"{number}-jadvalda nima berilgan?", caption,
             [caption] + others(captions, caption), node, "EASY")

    # 5) darslik statistikasi: bir xil birlikdagi qiymatlar chalg'ituvchi bo'ladi
    by_unit: dict[str, list[dict]] = defaultdict(list)
    for node in pool("statistic"):
        by_unit[node["data"].get("unit", "")].append(node)
    for node in pool("statistic"):
        unit = node["data"].get("unit", "")
        answer = node["data"].get("value", "")
        if not unit or not answer:
            continue
        values = [n["data"].get("value", "") for n in by_unit[unit] if n["id"] != node["id"]]
        options = [answer] + others(values, answer)
        if len(options) < 4:
            continue
        prompt = f"Darslikka ko\u2018ra, \u00ab{node['name']}\u00bb bo\u2018yicha ko\u2018rsatkich qancha ({unit})?"
        emit("statistic_value", prompt, answer, options, node)

    # 6) jadval qatori: ustun sarlavhasi bo'yicha qiymat
    rows = pool("table_row")
    by_table: dict[tuple, list[dict]] = defaultdict(list)
    for node in rows:
        key = (node["book"], node["page"], node["data"].get("table", ""),
               node["data"].get("caption", ""))
        by_table[key].append(node)
    for node in rows:
        headers = node["data"].get("headers") or []
        values = node["data"].get("values") or []
        table = node["data"].get("table", "")
        caption = node["data"].get("caption", "")
        row_label = node["data"].get("row_label", "")
        if not headers or len(headers) != len(values) or not row_label:
            continue
        if not table and not caption:
            continue  # unnamed table: the question could not point at it
        key = (node["book"], node["page"], table, caption)
        if len(by_table[key]) < 4:
            continue  # too few rows to build three comparable distractors
        table_label = f"{table}-jadval" if table else "Jadval"
        label_cols = [i for i, header in enumerate(headers) if GEO_LABEL_HEADER.search(header)]
        for index, value in enumerate(values):
            if index in label_cols or not geo_numeric(value):
                continue
            header = clean(headers[index])
            if len(header) < 3 or header in ("\u2116", "-"):
                continue
            label_index = max((i for i in label_cols if i < index), default=None)
            label = clean(values[label_index]) if label_index is not None else row_label
            if len(label) < 2 or geo_numeric(label):
                continue
            column = [row["data"]["values"][index] for row in by_table[key]
                      if row["id"] != node["id"] and len(row["data"].get("values") or []) > index]
            options = [value] + others([v for v in column if geo_numeric(v)], value)
            if len(options) < 4:
                continue
            prompt = (f"{table_label}ga ko\u2018ra, \u00ab{label}\u00bb uchun "
                      f"\u00ab{header}\u00bb qancha?")
            emit("table_row_value", prompt, value, options, node, "HARD")

    # 7) voqea -> yil
    events = pool("event")
    years = [n["data"].get("year", "") for n in events]
    for node in events:
        year = node["data"].get("year", "")
        statement = node["data"].get("statement", "") or node["name"]
        if not year or len(statement) < 40:
            continue
        distinct_years = set(re.findall(r"(?<!\d)(?:1\d{3}|20[0-2]\d)(?!\d)", statement))
        if len(distinct_years) > 1:
            continue  # a range or two events in one sentence: ambiguous question
        prompt = re.sub(r"(?<!\d)(?:1\d{3}|20[0-2]\d)(?!\d)", "____", statement)
        if len(prompt) > 150:
            prompt = prompt[:150].rsplit(" ", 1)[0] + "\u2026"
        if "____" not in prompt:
            continue  # the year fell outside the visible part of the sentence
        emit("history_year",
             f"Darslikka ko\u2018ra, quyidagi voqea qaysi yilda sodir bo\u2018lgan? \u00ab{prompt.strip()}\u00bb",
             year, [year] + others(years, year), node, "HARD")

    # 8) iqlim mintaqasi: gapdagi mintaqa nomi yashiriladi
    climate_nodes = pool("climate")
    zones = [n["name"].lower() for n in climate_nodes]
    for node in climate_nodes:
        zone = node["name"].lower()
        statement = node["data"].get("statement", "") or node["name"]
        mentioned = [name for name in GEO_CLIMATE_ZONES
                     if re.search(rf"\b{re.escape(name)}\b", statement, re.IGNORECASE)]
        if mentioned != [zone]:
            continue  # none or several zones — the answer would be ambiguous
        prompt = blank_words(statement, GEO_CLIMATE_ZONES)
        if len(prompt) > 150:
            prompt = prompt[:150].rsplit(" ", 1)[0] + "\u2026"
        if len(prompt) < 60 or len(prompt.split()) < 8 or "____" not in prompt:
            continue
        answer = zone[:1].upper() + zone[1:]
        pool_zones = [name[:1].upper() + name[1:] for name in zones if name != zone]
        emit("climate_zone",
             f"Darslikka ko\u2018ra, quyidagi ma\u2019lumot qaysi iqlim mintaqasiga tegishli? "
             f"\u00ab{prompt.strip()}\u00bb",
             answer, [answer] + others(pool_zones, answer), node, "MEDIUM")

    # 9) jarayon: ta'rifdagi jarayon nomi yashiriladi
    process_nodes = pool("process")
    process_names = [n["name"] for n in process_nodes]
    for node in process_nodes:
        name = node["name"]
        statement = node["data"].get("statement", "") or node["name"]
        if not GEO_PROCESS_OK.search(name.lower()) and name.lower() not in GEO_PROCESS_EXTRA:
            continue
        if not re.search(rf"\b{re.escape(name)}\w*", statement, re.IGNORECASE):
            continue
        prompt = re.sub(rf"\b{re.escape(name)}\w*", "____", statement, flags=re.IGNORECASE)
        if len(prompt) > 150:
            prompt = prompt[:150].rsplit(" ", 1)[0] + "\u2026"
        if len(prompt) < 60 or len(prompt.split()) < 8 \
                or prompt.count("____") != 1:
            continue
        answer = name[:1].upper() + name[1:]
        distractors = [other[:1].upper() + other[1:] for other in process_names
                       if other.lower() != name.lower()]
        emit("process_name",
             f"Darslikka ko\u2018ra, quyidagi ta\u2019rif qaysi jarayonga tegishli? "
             f"\u00ab{prompt.strip()}\u00bb",
             answer, [answer] + others(distractors, answer), node, "HARD")

    # 10) darslikning o'z test savollari (agar kitobda bo'lsa)
    for item in quiz_items:
        if item["kind"] != "mcq":
            continue
        seeds.append({
            "id": f"book_{item['kind']}:{slug(item['book'], 20)}:{item['page']}:"
                  f"{item.get('number') or slug(item['evidence'], 12)}",
            "template": "book_mcq",
            "question": clean(item.get("question") or item.get("statement", "")),
            "options": [clean(o) for o in item.get("options", [])],
            "answer": clean(item.get("answer", "")),
            "answer_index": None,
            "explanation": f"Manba: {item.get('book', '')}, {item['page']}-bet.",
            "evidence": item["evidence"],
            "page": item["page"],
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": item.get("book", ""),
            "grade": item.get("grade", 0),
            "quality": "text",
            "difficulty": "MEDIUM",
            "entity": "",
        })
    return seeds


# ---------------------------------------------------------------------------
# Ona tili
# ---------------------------------------------------------------------------

ONA_ENTITY_SPECS = (
    ("definition", "term", "term", ("definition",)),
    ("rule", "rule", "statement", ("statement", "box")),
)


def build_ona_tili_entities(graph: Graph, facts: dict[str, list[dict]],
                            page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    for fact_kind, entity_kind, name_field, data_fields in ONA_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            if len(name) < 4:
                continue
            topic = topic_for(item["page"], page_map)
            data = {field: item.get(field, "") for field in data_fields}
            ids[entity_kind].append(graph.add_entity(
                entity_kind, name, item["page"], item["evidence"], topic,
                source_kind=fact_kind, **data,
            ))

    for item in facts.get("section", []):
        title = clean(item.get("title", ""))
        if len(title) < 3:
            continue
        graph.add_entity("section", title, item["page"], item["evidence"],
                         topic_for(item["page"], page_map), source_kind="section",
                         number=clean(item.get("number", "")),
                         marker=clean(item.get("marker", "")),
                         chapter=clean(item.get("chapter", "")))

    for fact_kind, entity_kind, name_field in (
        ("exercise", "exercise", "task"),
        ("task", "task", "task"),
        ("question", "question", "question"),
        ("example", "example", "text"),
    ):
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            if len(name) < 8:
                continue
            graph.add_entity(entity_kind, name[:90], item["page"], item["evidence"],
                             topic_for(item["page"], page_map), source_kind=fact_kind,
                             number=clean(item.get("number", "")))
    return ids


def build_ona_tili_relations(graph: Graph, facts: dict[str, list[dict]]) -> None:
    """A rule explains the section it sits in; a term is defined in its section."""
    sections = [n for n in graph.entities.values() if n["kind"] == "section"]
    for node in graph.entities.values():
        if node["kind"] not in ("rule", "term") or node["topic"] is None:
            continue
        for section in sections:
            if section["topic"] == node["topic"] and section["page"] <= node["page"]:
                graph.relate("explains" if node["kind"] == "rule" else "defined_in",
                             node["id"], section["id"])
                break


def build_ona_tili_seeds(graph: Graph, facts: dict[str, list[dict]]) -> list[dict]:
    seeds: list[dict] = []

    def pool(kind: str) -> list[dict]:
        return [n for n in graph.entities.values() if n["kind"] == kind]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str = "MEDIUM") -> None:
        if not node["evidence"] or len(clean(node["evidence"][0])) < 12:
            return  # R1: a question without a citable source is not emitted
        answer = clean(answer)
        cleaned: list[str] = []
        for option in options:
            option = clean(option)
            if option and option not in cleaned:
                cleaned.append(option)
        if answer not in cleaned or len(cleaned) < 4:
            return
        cleaned.remove(answer)
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": clean(question),
            "options": [answer] + cleaned[:3],
            "answer": answer,
            "answer_index": 0,
            "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
            "evidence": node["evidence"][0],
            "page": node["page"],
            "topic": node["topic"],
            "topic_title": node["topic_title"],
            "chapter": node["chapter"],
            "book": node["book"],
            "grade": node["grade"],
            "quality": node["quality"],
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def others(values: list[str], answer: str, limit: int = 3) -> list[str]:
        picked: list[str] = []
        for value in values:
            value = clean(value)
            if value and value != answer and value not in picked:
                picked.append(value)
            if len(picked) == limit:
                break
        return picked

    def nearby(nodes: list[dict], node: dict, limit: int = 8) -> list[dict]:
        same_book = [n for n in nodes if n["id"] != node["id"] and n["book"] == node["book"]]
        return sorted(same_book, key=lambda n: (abs(n["page"] - node["page"]), n["id"]))[:limit]

    terms = pool("term")
    for node in terms:
        definition = clean(node["data"].get("definition", ""))
        if not 25 <= len(definition) <= 170 or not good_name(node["name"]):
            continue
        related = nearby(terms, node)
        alternatives = [n["data"].get("definition", "") for n in related
                        if 25 <= len(clean(n["data"].get("definition", ""))) <= 170]
        emit("term_definition", f"\u00ab{node['name']}\u00bb nima?", definition,
             [definition] + others(alternatives, definition), node)

        names = [n["name"] for n in related if good_name(n["name"])]
        emit("definition_term",
             f"Quyidagi ta\u2019rif qaysi tushunchaga tegishli: \u00ab{definition[:130]}\u00bb?",
             node["name"], [node["name"]] + others(names, node["name"]), node, "HARD")

    # qoida -> u o'rganiladigan mavzu
    sections = [n for n in pool("section") if 6 <= len(n["name"]) <= 90]
    seen_pages: set[tuple[str, int]] = set()
    for node in pool("rule"):
        statement = clean(node["data"].get("statement", ""))
        if not 60 <= len(statement) <= 220 or node["topic"] is None:
            continue
        key = (node["book"], node["page"])
        if key in seen_pages:
            continue  # one "which topic?" question per page keeps the set varied
        same_topic = [s["name"] for s in sections
                      if s["topic"] == node["topic"] and s["name"] != node["topic_title"]]
        candidates = same_topic + [s["name"] for s in nearby(sections, node, 12)
                                   if s["name"] not in same_topic]
        if node["topic_title"] and node["topic_title"] not in candidates:
            candidates = [node["topic_title"]] + candidates
        options = [node["topic_title"]] + others(candidates, node["topic_title"])
        if len(options) < 4:
            continue
        seen_pages.add(key)
        emit("rule_topic",
             f"Quyidagi qoida qaysi mavzuda o\u2018rganiladi: \u00ab{statement[:150]}\u00bb?",
             node["topic_title"], options, node)
    return seeds


# --------------------------------------------------------------------------- #
# problem_solving (matematika, informatika) and skill_language (ingliz/rus tili)
# --------------------------------------------------------------------------- #
PAGE_BAND_TITLE = re.compile(r"^\d+\s*[\u2013-]\s*\d+-betlar$")
GENERIC_RULE_NAMES = {
    "qoida", "qoidasi", "xossa", "xossasi", "teorema", "aksioma", "algoritm",
    "qonuniyat", "nisbat", "natija", "buyruq", "dastur", "operator", "funksiya",
    "rule", "sentence", "grammar",
}
PROBLEM_ENTITY_SPECS = (
    ("definition", "term", "term", ("definition",)),
    ("rule", "rule", "statement", ("statement",)),
    ("formula", "formula", "expression", ("lhs", "rhs")),
    ("theorem", "theorem", "statement", ("statement",)),
    ("algorithm", "algorithm", "statement", ("statement",)),
    ("command", "command", "statement", ("statement",)),
    ("figure", "figure", "caption", ("caption",)),
)
LANGUAGE_ENTITY_SPECS = (
    ("vocabulary", "vocabulary", "word", ("translation",)),
    ("grammar_rule", "rule", "rule", ("statement",)),
    ("phrase", "phrase", "phrase", ()),
    ("passage", "passage", "prompt", ()),
    ("dialogue", "dialogue", "line", ()),
    ("exercise", "exercise", "task", ()),
    ("figure", "figure", "caption", ("caption",)),
    ("caption", "caption", "text", ()),
)
# Domain families share one generic builder: (fact kind, entity kind, name field,
# extra data fields). Each subject keeps its own kinds; only the graph shape is shared.
FAMILY_ENTITY_SPECS = {
    "science": (
        ("definition", "term", "term", ("definition",)),
        ("law", "law", "name", ("statement",)),
        ("process", "process", "name", ("statement",)),
        ("experiment", "experiment", "description", ()),
        ("quantity", "quantity", "name", ("value", "unit")),
    ),
    "humanities": (
        ("definition", "term", "term", ("definition",)),
        ("event", "event", "statement", ("year",)),
        ("person", "person", "name", ("statement", "born", "died")),
        ("rule", "rule", "name", ("statement",)),
        ("concept", "concept", "name", ("statement",)),
    ),
    "arts": (
        ("definition", "term", "term", ("definition",)),
        ("tool", "tool", "name", ("purpose",)),
        ("material", "material", "name", ("usage",)),
        ("technique", "technique", "name", ("steps",)),
        ("safety", "rule", "rule", ()),
    ),
    "economics": (
        ("definition", "term", "term", ("definition",)),
        ("law", "law", "name", ("statement",)),
        ("process", "process", "name", ("statement",)),
        ("indicator", "indicator", "name", ("value", "unit")),
        ("statistic", "indicator", "subject", ("value", "unit")),
    ),
}


def readable(text: str, minimum: int = 3) -> bool:
    """Text that is actual letters, not glyph indexes and not just punctuation."""
    body = clean(text)
    if len(body) < minimum or glyph_control_ratio(body) > GLYPH_CONTROL_RATIO:
        return False
    return sum(1 for char in body if char.isalpha()) >= 2


def add_sections(graph: Graph, facts: dict[str, list[dict]], page_map) -> None:
    for item in facts.get("section", []):
        title = clean(item.get("title", ""))
        if len(title) < 3 or not isinstance(item.get("page"), int):
            continue
        graph.add_entity("section", title, item["page"], item.get("evidence", title),
                         topic_for(item["page"], page_map), source_kind="section",
                         number=clean(item.get("number", "")),
                         chapter=clean(item.get("chapter", "")))


def build_problem_entities(graph: Graph, facts: dict[str, list[dict]],
                           page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    add_sections(graph, facts, page_map)
    for fact_kind, entity_kind, name_field, data_fields in PROBLEM_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            evidence = clean(item.get("evidence", ""))
            page = item.get("page")
            if not isinstance(page, int) or len(evidence) < 12 or not readable(name):
                continue
            if fact_kind in ("rule", "theorem", "algorithm", "command") and len(name) < 20:
                continue  # a bare keyword ("teorema") is not an entity
            if fact_kind == "definition" and len(clean(item.get("definition", ""))) < 20:
                continue
            if fact_kind == "formula" and len(name) > 70:
                continue
            data = {field: item.get(field, "") for field in data_fields}
            node = graph.add_entity(entity_kind, name[:90], page, evidence,
                                    topic_for(page, page_map), source_kind=fact_kind, **data)
            ids[entity_kind].append(node)
    for item in facts.get("unit", []):
        value = clean(item.get("value", ""))
        unit = clean(item.get("unit", ""))
        page = item.get("page")
        if not isinstance(page, int) or not value or not unit:
            continue
        graph.add_entity("unit", f"{value} {unit}", page, item.get("evidence", ""),
                         topic_for(page, page_map), source_kind="unit",
                         value=value, unit=unit)
    return ids


def build_problem_relations(graph: Graph, facts: dict[str, list[dict]],
                            ids: dict[str, list[str]]) -> None:
    sections = [n for n in graph.entities.values() if n["kind"] == "section"]
    formulas = [n for n in graph.entities.values() if n["kind"] == "formula"]
    for node in list(graph.entities.values()):
        if node["kind"] not in ("rule", "theorem", "algorithm"):
            continue
        statement = clean(node["data"].get("statement", ""))
        for formula in formulas:
            expression = formula["name"]
            if len(expression) >= 5 and expression in statement:
                graph.relate("rule_formula", node["id"], formula["id"])
    for node in list(graph.entities.values()):
        if node["kind"] != "term" or node["topic"] is None:
            continue
        for section in sections:
            if section["topic"] == node["topic"] and section["page"] <= node["page"]:
                graph.relate("defined_in", node["id"], section["id"])
                break


def build_family_entities(graph: Graph, facts: dict[str, list[dict]],
                          page_map: list[tuple[int, dict]], family: str) -> dict[str, list[str]]:
    """Entities for science/humanities/arts/economics books, driven by the family spec."""
    ids: dict[str, list[str]] = defaultdict(list)
    add_sections(graph, facts, page_map)
    for fact_kind, entity_kind, name_field, data_fields in FAMILY_ENTITY_SPECS[family]:
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            evidence = clean(item.get("evidence", ""))
            page = item.get("page")
            if not isinstance(page, int) or len(evidence) < 12 or not readable(name):
                continue
            if fact_kind in ("law", "process", "rule", "concept", "technique") \
                    and len(name) < 4:
                continue
            if fact_kind == "definition" and len(clean(item.get("definition", ""))) < 20:
                continue
            data = {field: item.get(field, "") for field in data_fields
                    if item.get(field) not in (None, "", [])}
            node = graph.add_entity(entity_kind, name[:90], page, evidence,
                                    topic_for(page, page_map), source_kind=fact_kind, **data)
            ids[entity_kind].append(node)
    return ids


def build_language_entities(graph: Graph, facts: dict[str, list[dict]],
                            page_map: list[tuple[int, dict]]) -> dict[str, list[str]]:
    ids: dict[str, list[str]] = defaultdict(list)
    add_sections(graph, facts, page_map)
    for fact_kind, entity_kind, name_field, data_fields in LANGUAGE_ENTITY_SPECS:
        for item in facts.get(fact_kind, []):
            name = clean(item.get(name_field, ""))
            evidence = clean(item.get("evidence", ""))
            page = item.get("page")
            if not isinstance(page, int) or len(evidence) < 12 or not readable(name):
                continue
            if glyph_control_ratio(evidence) > GLYPH_CONTROL_RATIO:
                continue
            if fact_kind == "grammar_rule" and name.lower() in GENERIC_RULE_NAMES:
                continue
            data = {field: item.get(field, "") for field in data_fields}
            node = graph.add_entity(entity_kind, name[:90], page, evidence,
                                    topic_for(page, page_map), source_kind=fact_kind, **data)
            ids[entity_kind].append(node)
    return ids


def build_language_relations(graph: Graph, facts: dict[str, list[dict]],
                             ids: dict[str, list[str]]) -> None:
    sections = [n for n in graph.entities.values() if n["kind"] == "section"]
    for node in list(graph.entities.values()):
        if node["kind"] not in ("vocabulary", "rule") or node["topic"] is None:
            continue
        for section in sections:
            if section["topic"] == node["topic"] and section["page"] <= node["page"]:
                graph.relate("explains" if node["kind"] == "rule" else "defined_in",
                             node["id"], section["id"])
                break


def seed_options(answer: str, alternatives: list[str], limit: int = 3) -> list[str]:
    picked: list[str] = []
    for value in alternatives:
        value = clean(value)
        if value and value != answer and value not in picked:
            picked.append(value)
        if len(picked) == limit:
            break
    return [answer] + picked


def append_seed(seeds: list[dict], template: str, question: str, answer: str,
                options: list[str], node: dict, difficulty: str = "MEDIUM") -> None:
    answer = clean(answer)
    unique: list[str] = []
    for option in options:
        option = clean(option)
        if option and option not in unique:
            unique.append(option)
    evidence = clean(node["evidence"][0]) if node["evidence"] else ""
    if answer not in unique or len(unique) < 4 or len(evidence) < 12:
        return
    unique.remove(answer)  # R3: answer is options[answer_index]
    seeds.append({
        "id": f"{template}:{node['id']}",
        "template": template,
        "question": clean(question),
        "options": [answer] + unique[:3],
        "answer": answer,
        "answer_index": 0,
        "explanation": f"Manba: {node['book']}, {node['page']}-bet.",
        "evidence": evidence,
        "page": node["page"],
        "topic": node["topic"],
        "topic_title": node["topic_title"],
        "chapter": node["chapter"],
        "book": node["book"],
        "grade": node["grade"],
        "quality": node["quality"],
        "difficulty": difficulty,
        "entity": node["id"],
    })


def add_topic_seeds(graph: Graph, seeds: list[dict]) -> None:
    """A rule/grammar statement belongs to the topic it is taught in."""
    sections = [n for n in graph.entities.values()
                if n["kind"] == "section" and not PAGE_BAND_TITLE.match(n["name"])]
    titles = {n["topic_title"] for n in graph.entities.values()
              if n["topic_title"] and not PAGE_BAND_TITLE.match(n["topic_title"])}
    seen: set[tuple[str, int]] = set()
    for node in graph.entities.values():
        if node["kind"] != "rule" or node["topic"] is None:
            continue
        statement = clean(node["data"].get("statement", ""))
        title = clean(node["topic_title"])
        if not 40 <= len(statement) <= 220 or not title or title not in titles:
            continue
        if (node["book"], node["page"]) in seen:
            continue
        same_topic = [s["name"] for s in sections if s["topic"] == node["topic"]]
        candidates = [title] + same_topic + sorted(titles)
        options = seed_options(title, [c for c in candidates if c != title])
        if len(options) < 4:
            continue
        seen.add((node["book"], node["page"]))
        append_seed(
            seeds, "rule_topic",
            f"Quyidagi qoida qaysi mavzuda o\u2018rganiladi: \u00ab{statement[:150]}\u00bb?",
            title, options, node,
        )


BAD_TERM_START = ("qanday", "nechta", "nima", "nega", "qaysi", "deyiladi", "deb",
                  "ya'ni", "masalan", "bunday", "shunday", "bu", "shu")


def good_term(name: str) -> bool:
    words = clean(name).split()
    if not 1 <= len(words) <= 4 or any(len(word) < 2 for word in words):
        return False
    if words[0].lower().strip(",.;:") in BAD_TERM_START:
        return False
    return all(re.fullmatch(r"[A-Za-z\u00c0-\u00ff\u0400-\u04ff\u2018\u2019'`.-]+", word)
               for word in words)


def build_problem_seeds(graph: Graph, facts: dict[str, list[dict]],
                        quiz_items: list[dict]) -> list[dict]:
    seeds: list[dict] = []
    terms = [n for n in graph.entities.values() if n["kind"] == "term"]
    for node in terms:
        definition = clean(node["data"].get("definition", ""))
        if not 25 <= len(definition) <= 170 or definition.endswith("?"):
            continue
        if not good_name(node["name"]) or not good_term(node["name"]):
            continue
        alternatives = [n["data"].get("definition", "") for n in terms if n["id"] != node["id"]]
        append_seed(seeds, "term_definition", f"\u00ab{node['name']}\u00bb nima?",
                    definition, seed_options(definition, alternatives), node)
        names = [n["name"] for n in terms
                 if n["id"] != node["id"] and good_term(n["name"])]
        append_seed(
            seeds, "definition_term",
            f"Quyidagi ta\u2019rif qaysi tushunchaga tegishli: \u00ab{definition[:130]}\u00bb?",
            node["name"], seed_options(node["name"], names), node, "HARD",
        )
    add_topic_seeds(graph, seeds)
    return seeds


def build_language_seeds(graph: Graph, facts: dict[str, list[dict]],
                         quiz_items: list[dict]) -> list[dict]:
    """A grammar rule is asked through the topic it is taught in.

    Vocabulary pairs are not used yet: the structural extractor picks up any
    ``word — text`` line, so a translation question would not be trustworthy.
    """
    seeds: list[dict] = []
    sections = [n for n in graph.entities.values()
                if n["kind"] == "section" and not PAGE_BAND_TITLE.match(n["name"])]
    titles = {n["topic_title"] for n in graph.entities.values()
              if n["topic_title"] and not PAGE_BAND_TITLE.match(n["topic_title"])}
    seen: set[tuple[str, str]] = set()
    for node in graph.entities.values():
        if node["kind"] != "rule" or node["topic"] is None:
            continue
        name = clean(node["name"])
        title = clean(node["topic_title"])
        if len(name) < 3 or not title or title not in titles:
            continue
        key = (node["book"], name.lower())
        if key in seen:
            continue  # the same rule name repeats across pages
        same_topic = [s["name"] for s in sections if s["topic"] == node["topic"]]
        options = seed_options(title, [c for c in [title] + same_topic + sorted(titles) if c != title])
        if len(options) < 4:
            continue
        seen.add(key)
        append_seed(seeds, "rule_topic",
                    f"\u00ab{name}\u00bb qaysi mavzuda o\u2018rganiladi?", title, options, node)
    return seeds


def load_reference_items(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("items", [])


def reference_node(kind: str, name: str, evidence: str, **data) -> dict:
    return {
        "id": f"reference:{kind}:{slug(name)}",
        "kind": kind,
        "name": name,
        "book": "reference",
        "grade": 0,
        "quality": "reference",
        "page": 0,
        "topic": None,
        "topic_title": "",
        "chapter": "",
        "evidence": [evidence],
        "data": {k: v for k, v in data.items() if v not in ("", None, [], {})},
        "mentions": 0,
    }


def build_vitamin_entities() -> list[dict]:
    return [
        reference_node("vitamin", f"{item['letter']} vitamini",
                       "Biologiya darsliklari (vitaminlar bo\u2018limi)",
                       letter=item["letter"], name_uz=item.get("name_uz", ""),
                       type=item.get("type", ""), sources=item.get("sources", ""),
                       function=item.get("function", ""), deficiency=item.get("deficiency", ""),
                       source="reference")
        for item in load_reference_items(BIO_VITAMINS)
        if item.get("letter")
    ]


def build_genre_entities() -> list[dict]:
    return [
        reference_node("genre", item["name"], "Adabiyot darsliklari (janrlar bo\u2018limi)",
                       type=item.get("type", ""), definition=item.get("definition", ""),
                       source="reference")
        for item in load_reference_items(LIT_GENRES)
        if item.get("name")
    ]


def build_prosody_entities() -> list[dict]:
    return [
        reference_node("prosody_term", item["name"], "Adabiyot darsliklari (nazm bo\u2018limi)",
                       group=item.get("group", ""), definition=item.get("definition", ""),
                       source="reference")
        for item in load_reference_items(LIT_PROSODY)
        if item.get("name")
    ]


def build_vitamin_seeds(nodes: list[dict], allowed: set[str] | None) -> list[dict]:
    """Every question comes from the reference table, gated by R1 (mentioned only)."""
    targets = [n for n in nodes if allowed is None or n["data"]["letter"].lower() in allowed]
    seeds: list[dict] = []
    names = [n["data"].get("name_uz", "") for n in nodes]
    deficiencies = [n["data"].get("deficiency", "") for n in nodes]

    def emit(template: str, question: str, answer: str, options: list[str], node: dict,
             difficulty: str) -> None:
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": question,
            "options": options,
            "answer": answer,
            "answer_index": options.index(answer),
            "explanation": f"Ma'lumotnoma: {node['name']} \u2014 {node['data'].get('name_uz', '')}.",
            "evidence": node["evidence"][0],
            "page": 0,
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": "reference",
            "grade": 0,
            "quality": "reference",
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def pick(values: list[str], answer: str) -> list[str]:
        picked: list[str] = []
        for value in values:
            if value and value != answer and value not in picked:
                picked.append(value)
            if len(picked) == 3:
                break
        return picked

    for node in targets:
        name = node["data"].get("name_uz", "")
        deficiency = node["data"].get("deficiency", "")
        if name:
            emit("vitamin_name", f"{node['name']} qanday nomlanadi?", name,
                 [name] + pick(names, name), node, "MEDIUM")
        if deficiency:
            emit("vitamin_deficiency",
                 f"{node['name']} yetishmasa qanday kasallik kelib chiqadi?", deficiency,
                 [deficiency] + pick(deficiencies, deficiency), node, "MEDIUM")
    return seeds


def build_definition_seeds(nodes: list[dict], allowed: set[str] | None, label: str,
                           template: str) -> list[dict]:
    targets = [n for n in nodes if allowed is None or n["name"].lower() in allowed]
    seeds: list[dict] = []
    definitions = [n["data"].get("definition", "") for n in nodes]
    names = [n["name"] for n in nodes]

    def emit(question: str, answer: str, options: list[str], node: dict, difficulty: str) -> None:
        if len(options) < 4 or answer not in options:
            return
        seeds.append({
            "id": f"{template}:{node['id']}",
            "template": template,
            "question": question,
            "options": options,
            "answer": answer,
            "answer_index": options.index(answer),
            "explanation": f"Ma'lumotnoma: {label}.",
            "evidence": node["evidence"][0],
            "page": 0,
            "topic": None,
            "topic_title": "",
            "chapter": "",
            "book": "reference",
            "grade": 0,
            "quality": "reference",
            "difficulty": difficulty,
            "entity": node["id"],
        })

    def pick(values: list[str], answer: str) -> list[str]:
        picked: list[str] = []
        for value in values:
            if value and value != answer and value not in picked:
                picked.append(value)
            if len(picked) == 3:
                break
        return picked

    for node in targets:
        definition = node["data"].get("definition", "")
        if not clear_definition(definition):
            continue
        emit(f"\u00ab{node['name']}\u00bb nima?", definition,
             [definition] + pick(definitions, definition), node, "MEDIUM")
        emit(f"Quyidagi ta'rif qaysi atamaga tegishli: \u00ab{definition}\u00bb", node["name"],
             [node["name"]] + pick(names, node["name"]), node, "HARD")
    return seeds


def process_book(book_dir: Path, subject: str) -> tuple[list[dict], list[dict], list[dict], dict]:
    book = book_dir.name
    grade = int(re.search(r"(\d{1,2})-sinf", book).group(1)) if re.search(r"(\d{1,2})-sinf", book) \
        else (int(re.match(r"(\d{1,2})", book).group(1)) if re.match(r"(\d{1,2})", book) else 0)
    quality = "ocr" if book in OCR_BOOKS else "text"

    topics, facts = load_book(book_dir)
    source_path = book_dir / "source" / SOURCE_NAMES.get(subject, "Fizika.txt")
    if not source_path.exists():
        candidates = sorted((book_dir / "source").glob("*.txt"))
        source_path = candidates[0] if candidates else source_path
    source_text = source_path.read_text(encoding="utf-8") if source_path.exists() else ""

    ratio = glyph_control_ratio(source_text)
    if ratio > GLYPH_CONTROL_RATIO:
        raise BrokenSource(
            f"{book}: matnning {ratio:.0%} qismi boshqaruv belgilari — PDF shriftida "
            "ToUnicode xaritasi yo'q (glif kodlari). OCR kerak: "
            "content/tools/ocr_pdf_book.py (RULES.md G1)."
        )

    if subject in SECTION_SUBJECTS:
        section_topics = topics_from_facts(facts, book)
        if section_topics:
            topics, topic_quality = section_topics, "sections"
        else:  # scanned book without headings: fall back to page bands
            topics, topic_quality = prepare_topics(topics, source_text)
    else:
        topics, topic_quality = prepare_topics(topics, source_text)
        apply_chapters(topics, source_text)
    page_map = build_page_map(topics)
    graph = Graph(book, grade, quality)

    if subject == DEFAULT_CHEM_SUBJECT:
        build_chem_entities(graph, facts, page_map)
        build_chem_relations(graph, facts)
        link_quantities(graph, facts)
    elif subject == DEFAULT_BIO_SUBJECT:
        build_biology_entities(graph, facts, page_map)
        build_biology_relations(graph, facts)
    elif subject == DEFAULT_LIT_SUBJECT:
        build_literature_entities(graph, facts, page_map)
        build_literature_relations(graph, facts)
    elif subject == DEFAULT_GEO_SUBJECT:
        build_geography_entities(graph, facts, page_map)
        build_geography_relations(graph, facts)
    elif subject == DEFAULT_ONA_SUBJECT:
        build_ona_tili_entities(graph, facts, page_map)
        build_ona_tili_relations(graph, facts)
    elif subject in PROBLEM_SUBJECTS:
        ids = build_problem_entities(graph, facts, page_map)
        build_problem_relations(graph, facts, ids)
    elif subject in LANGUAGE_SUBJECTS:
        ids = build_language_entities(graph, facts, page_map)
        build_language_relations(graph, facts, ids)
    elif subject in FAMILY_SUBJECTS:
        family = FAMILY_SUBJECTS[subject]
        ids = build_family_entities(graph, facts, page_map, family)
        build_problem_relations(graph, facts, ids)
    else:
        ids = build_entities(graph, facts, page_map)
        add_application_nodes(graph, facts, page_map)
        build_relations(graph, facts, ids, page_map)
        link_quantities(graph, facts)

    # topic edges for every node
    for node_id, node in list(graph.entities.items()):
        if node["topic"] is not None:
            topic_id = graph.add_entity(
                "topic", f"{node['topic']}-mavzu", node["page"], node["evidence"][0], None,
                number=node["topic"], title=node["topic_title"], chapter=node["chapter"],
            )
            graph.relate("in_topic", node_id, topic_id)

    quiz_items = build_quiz_items(facts, book, grade)
    if quality == "ocr" and not INCLUDE_OCR_SEEDS and subject in OCR_SEED_BLOCKED_SUBJECTS:
        seeds = []  # OCR mangles formulas and symbols; keep facts, skip questions
    elif subject == DEFAULT_BIO_SUBJECT:
        seeds = build_biology_seeds(graph, facts, quiz_items)
    elif subject == DEFAULT_LIT_SUBJECT:
        seeds = build_literature_seeds(graph, quiz_items)
    elif subject == DEFAULT_GEO_SUBJECT:
        seeds = build_geography_seeds(graph, facts, quiz_items)
    elif subject == DEFAULT_ONA_SUBJECT:
        seeds = build_ona_tili_seeds(graph, facts)
    elif subject in PROBLEM_SUBJECTS:
        seeds = build_problem_seeds(graph, facts, quiz_items)
    elif subject in LANGUAGE_SUBJECTS:
        seeds = build_language_seeds(graph, facts, quiz_items)
    elif subject in FAMILY_SUBJECTS:
        seeds = build_problem_seeds(graph, facts, quiz_items)
    elif subject == DEFAULT_CHEM_SUBJECT:
        seeds = build_chem_seeds(graph, quiz_items)
    else:
        seeds = build_seeds(graph, facts, quiz_items)
    seeds = filter_seeds(seeds)

    out_dir = book_dir / "knowledge"
    out_dir.mkdir(parents=True, exist_ok=True)
    entities = [graph.entities[key] for key in sorted(graph.entities)]
    relations = sorted(graph.relations, key=lambda r: (r["type"], r["from"], r["to"]))
    write_jsonl(out_dir / "entities.jsonl", entities)
    write_jsonl(out_dir / "relations.jsonl", relations)
    write_jsonl(out_dir / "quiz_items.jsonl", quiz_items)
    write_jsonl(out_dir / "seeds.jsonl", seeds)

    stats = {
        "book": book,
        "subject": subject,
        "grade": grade,
        "quality": quality,
        "topic_quality": topic_quality,
        "topics": len(topics),
        "pages": max((t["book_page"] for t in topics), default=0),
        "entities": len(entities),
        "entities_by_kind": dict(sorted(Counter(n["kind"] for n in entities).items())),
        "relations": len(relations),
        "relations_by_type": dict(sorted(Counter(r["type"] for r in relations).items())),
        "seeds": len(seeds),
        "seeds_by_template": dict(sorted(Counter(s["template"] for s in seeds).items())),
        "quiz_items": len(quiz_items),
        "elements_mentioned": len(facts.get("element_mention", [])),
        "mentioned_symbols": sorted(item["symbol"] for item in facts.get("element_mention", [])),
        "topics_covered": len({n["topic"] for n in entities if n["topic"] is not None}),
    }
    if subject == DEFAULT_BIO_SUBJECT:
        stats["mentioned_vitamins"] = sorted({item["letter"].lower()
                                              for item in facts.get("vitamin", [])})
    if subject == DEFAULT_LIT_SUBJECT:
        stats["mentioned_genres"] = sorted(
            {item["name"].lower() for item in facts.get("genre", [])}
            | {item["genre"].lower() for item in facts.get("work_genre", [])}
        )
        stats["mentioned_prosody"] = sorted({item["name"].lower()
                                             for item in facts.get("prosody", [])})
    (out_dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    return entities, relations, seeds, stats


PLAUSIBLE_UNIT = re.compile(r"^[A-Za-z\u00b0\u03a9\u00b5][A-Za-z0-9\u00b0\u03a9\u00b5/\u00b2\u00b3\u00b7\u00b7\-]{0,9}$")
ACCEPTED_UNITS = set(UNIT_SI) | {
    "m", "s", "kg", "g", "N", "J", "W", "Pa", "C", "V", "A", "\u03a9", "F", "H", "T",
    "Hz", "K", "mol", "cd", "m/s", "m/s\u00b2", "m/s2", "rad/s", "rad/s\u00b2",
    "rad/s2", "rad", "kg/m\u00b3", "kg/m3", "J/K", "J/(kg\u00b7\u00b0C)", "kg/mol",
    "N/kg", "m\u00b3", "m3", "\u00b0C", "J/kg", "W/m\u00b2", "Pa\u00b7s", "N\u00b7m",
    "g/mol", "%", "l/mol", "mol/l", "g/sm\u00b3", "g/sm3", "l", "ml", "sm\u00b3",
    "kJ/mol", "kkal", "kJ",
}
VAGUE_START = ("bunday", "bu", "shu", "shunday", "masalan", "demak", "lekin", "endi")
CONSTANT_SEED_SYMBOLS = {"g", "G", "c", "h", "k", "R", "NA", "Na", "e", "me", "mp"}
BAD_NAME_START = ("bundan", "uchun", "shuning", "bunga", "bu", "lekin", "natijada", "endi", "yana")


def usable_unit(text: str) -> bool:
    unit = clean(text).split()[0] if clean(text) else ""
    return bool(PLAUSIBLE_UNIT.match(unit)) and len(unit) <= 10


def accepted_unit(text: str) -> bool:
    return clean(text) in ACCEPTED_UNITS


def clear_definition(text: str) -> bool:
    """A definition good enough to be an answer: not "Bunday ... deyiladi"."""
    body = clean(text)
    if not 20 <= len(body) <= 160:
        return False
    return body.split()[0].lower().strip(",.;:") not in VAGUE_START


def good_name(name: str) -> bool:
    words = clean(name).split()
    if not 1 <= len(words) <= 4:
        return False
    return words[0].lower().strip(",.;:") not in BAD_NAME_START


def filter_seeds(seeds: list[dict]) -> list[dict]:
    """Drop seeds whose distractors are not comparable (units that are not units, ...)."""
    kept: list[dict] = []
    for seed in seeds:
        if seed["template"] in ("quantity_unit", "substance_formula", "element_name") and seed["options"]:
            if seed["template"] == "quantity_unit" and not all(accepted_unit(o) for o in seed["options"]):
                continue
            if seed["template"] in ("substance_formula", "element_name") and not all(
                o and len(o) <= 60 for o in seed["options"]
            ):
                continue
        if seed["template"] == "constant_value":
            symbol = seed["question"].split()[0]
            parts = seed["options"][0].split(maxsplit=1)
            if symbol not in CONSTANT_SEED_SYMBOLS or len(parts) != 2 or not accepted_unit(parts[1]):
                continue
        if seed["template"] == "law_scientist" and not good_name(seed["question"].strip("\u00ab\u00bb").split("\u00bb")[0]):
            continue
        kept.append(seed)
    return kept


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the physics knowledge graph and question seeds")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--book", default="", help="one book folder; default: every book")
    parser.add_argument("--include-ocr-seeds", action="store_true",
                        help="also generate questions from scanned (OCR) books")
    parser.add_argument("--include-unmentioned-elements", action="store_true",
                        help="also generate element questions for elements no textbook mentions")
    parser.add_argument("--include-unmentioned-reference", action="store_true",
                        help="also generate reference questions for vitamins/genres no book mentions")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    global INCLUDE_OCR_SEEDS
    INCLUDE_OCR_SEEDS = args.include_ocr_seeds

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    subject_dir = ROOT / args.subject
    books_root = subject_dir / "books"
    if not books_root.exists():
        print(f"ERROR: no books in {books_root}", file=sys.stderr)
        return 1

    book_dirs = sorted(p for p in books_root.iterdir() if p.is_dir())
    if args.book:
        book_dirs = [p for p in book_dirs if p.name == args.book]
        if not book_dirs:
            print(f"ERROR: book not found: {args.book}", file=sys.stderr)
            return 1

    all_entities: list[dict] = []
    all_relations: list[dict] = []
    all_seeds: list[dict] = []
    per_book: dict[str, dict] = {}
    failed: list[str] = []

    for book_dir in book_dirs:
        try:
            entities, relations, seeds, stats = process_book(book_dir, args.subject)
        except BrokenSource as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            failed.append(book_dir.name)
            continue
        all_entities += entities
        all_relations += relations
        all_seeds += seeds
        per_book[book_dir.name] = stats
        if not args.quiet:
            kinds = ", ".join(f"{k}:{v}" for k, v in stats["entities_by_kind"].items())
            print(f"  {book_dir.name:16s} entities={stats['entities']:4d} "
                  f"relations={stats['relations']:4d} seeds={stats['seeds']:4d}  [{kinds}]")

    if not per_book:
        print(f"ERROR: {args.subject}: hech bir kitob ishlanmadi", file=sys.stderr)
        return 1

    knowledge_dir = subject_dir / "knowledge"
    knowledge_dir.mkdir(parents=True, exist_ok=True)

    reference_entities: list[dict] = []
    reference_seeds: list[dict] = []
    if args.subject == DEFAULT_CHEM_SUBJECT:
        reference_entities = build_reference_entities()
        mentioned: set[str] = set()
        for stats in per_book.values():
            mentioned.update(stats.get("mentioned_symbols", []))
        allowed = None if args.include_unmentioned_elements else mentioned
        reference_seeds = build_reference_seeds(reference_entities, allowed)
        write_jsonl(knowledge_dir / "reference.jsonl", reference_entities)
        if not args.quiet:
            scope = "all 118" if allowed is None else f"{len(mentioned)} mentioned in books"
            print(f"  reference elements: {scope}")
    elif args.subject == DEFAULT_BIO_SUBJECT:
        reference_entities = build_vitamin_entities()
        mentioned = set()
        for stats in per_book.values():
            mentioned.update(stats.get("mentioned_vitamins", []))
        allowed = None if args.include_unmentioned_reference else mentioned
        reference_seeds = build_vitamin_seeds(reference_entities, allowed)
        write_jsonl(knowledge_dir / "reference.jsonl", reference_entities)
        if not args.quiet:
            scope = "all vitamins" if allowed is None else f"{len(mentioned)} mentioned in books"
            print(f"  reference vitamins: {scope}")
    elif args.subject == DEFAULT_LIT_SUBJECT:
        genre_nodes = build_genre_entities()
        prosody_nodes = build_prosody_entities()
        reference_entities = genre_nodes + prosody_nodes
        mentioned_genres: set[str] = set()
        mentioned_prosody: set[str] = set()
        for stats in per_book.values():
            mentioned_genres.update(stats.get("mentioned_genres", []))
            mentioned_prosody.update(stats.get("mentioned_prosody", []))
        genre_scope = None if args.include_unmentioned_reference else mentioned_genres
        prosody_scope = None if args.include_unmentioned_reference else mentioned_prosody
        reference_seeds = (
            build_definition_seeds(genre_nodes, genre_scope, "janrlar", "genre_definition")
            + build_definition_seeds(prosody_nodes, prosody_scope, "nazm atamalari",
                                     "prosody_reference")
        )
        write_jsonl(knowledge_dir / "reference.jsonl", reference_entities)
        if not args.quiet:
            print(f"  reference: {len(genre_nodes)} janr ({len(mentioned_genres)} uchragan), "
                  f"{len(prosody_nodes)} nazm atamasi ({len(mentioned_prosody)} uchragan)")

    write_jsonl(knowledge_dir / "entities.jsonl", sorted(all_entities, key=lambda n: n["id"]))
    write_jsonl(knowledge_dir / "relations.jsonl", sorted(all_relations, key=lambda r: (r["type"], r["from"], r["to"])))
    write_jsonl(knowledge_dir / "seeds.jsonl", sorted(all_seeds + reference_seeds, key=lambda s: s["id"]))
    subject_stats = {
        "subject": args.subject,
        "books": per_book,
        "totals": {
            "books": len(per_book),
            "entities": len(all_entities) + len(reference_entities),
            "relations": len(all_relations),
            "seeds": len(all_seeds) + len(reference_seeds),
            "entities_by_kind": dict(sorted(Counter(n["kind"] for n in all_entities + reference_entities).items())),
            "relations_by_type": dict(sorted(Counter(r["type"] for r in all_relations).items())),
            "seeds_by_template": dict(sorted(Counter(s["template"] for s in all_seeds + reference_seeds).items())),
            "reference_elements": len(reference_entities),
            "reference_seeds": len(reference_seeds),
        },
    }
    (knowledge_dir / "stats.json").write_text(json.dumps(subject_stats, ensure_ascii=False, indent=1), encoding="utf-8")

    if not args.quiet:
        totals = subject_stats["totals"]
        print(f"{args.subject}: {totals['entities']} entities, {totals['relations']} relations, "
              f"{totals['seeds']} seeds -> {knowledge_dir}")
        if failed:
            print(f"{args.subject}: o'tkazib yuborilgan kitoblar (OCR kerak): "
                  f"{', '.join(failed)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
