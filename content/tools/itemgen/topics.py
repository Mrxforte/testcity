"""Structure-driven items: a textbook sentence and the topic it belongs to.

Books are already segmented (`source/topics.json`): topic title, page, text. That is
the cleanest possible source for 4-option items and scales with the structure we
already have, unlike raw facts:

* question = a real sentence from the topic text + "which topic is this from?";
* correct answer = that topic's title, distractors = other topic titles of the same
  book (same subject), so a guesser cannot win by style;
* evidence = the sentence with book and page;
* validator = the answer must be the title of the topic that contains the quote.

Capacity = (topics) × (usable sentences per topic), so every subject with a topic
layer can produce thousands of items without any hand-written algorithm.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contentlib import jsonio, paths  # noqa: E402
from itemgen.contracts import Evidence, Item, ItemError  # noqa: E402
from itemgen.evidence import grade_from_book, page_of_quote  # noqa: E402
from itemgen.registry import algorithm, algorithms_for, attach_validator  # noqa: E402

BATCH = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})
MIN_QUOTE = 60
MAX_QUOTE = 240
MIN_TITLE = 5
CYRILLIC = re.compile(r"[\u0400-\u04ff]")
SENTENCE = re.compile(r"[^.!?\n]{60,240}[.!?]")
BANNED = ("/", "«", "»", "___", "  ")


@dataclass(frozen=True)
class TopicText:
    subject: str
    book: str
    title: str
    page: int
    text: str
    grade: int


def _clean(sentence: str) -> bool:
    if len(sentence.split()) < 8 or CYRILLIC.search(sentence):
        return False
    return not any(marker in sentence for marker in BANNED)


def topics_for(subject: str) -> tuple[TopicText, ...]:
    cached = _CACHE.get(subject)
    if cached is not None:
        return cached
    result: list[TopicText] = []
    for book_dir in paths.book_dirs(paths.CONTENT / subject):
        payload = jsonio.load_json(book_dir / "source" / "topics.json", [])
        if not isinstance(payload, list):
            continue
        for entry in payload:
            title = str(entry.get("title") or "").strip()
            text = str(entry.get("text") or "").strip()
            page = int(entry.get("book_page") or 1)
            if len(title) < MIN_TITLE or len(text) < 200 or page < 1:
                continue
            result.append(TopicText(subject=subject, book=book_dir.name, title=title,
                                    page=page, text=text,
                                    grade=grade_from_book(book_dir.name)))
    _CACHE[subject] = tuple(result)
    return _CACHE[subject]


_CACHE: dict[str, tuple[TopicText, ...]] = {}


def sentences(topic: TopicText) -> list[str]:
    return [match.group(0).strip() for match in SENTENCE.finditer(topic.text)
            if _clean(match.group(0).strip())]


def build_item(topic: TopicText, quote: str, distractors: list[str], rng,
               page: int | None = None) -> Item:
    options = [topic.title]
    for candidate in distractors:
        if candidate and candidate != topic.title and candidate not in options:
            options.append(candidate)
    if len(options) < 4:
        raise ItemError(f"{topic.title}: 4 variant uchun mavzu yetarli emas")
    rng.shuffle(options)
    evidence_page = page if page is not None else topic.page
    return Item(subject=topic.subject, algorithm=f"{topic.subject}-topics",
                grade=topic.grade,
                question=f"Ushbu gap qaysi mavzudan olingan? «{quote}»",
                options=tuple(options), answer_index=options.index(topic.title),
                explanation=f"Gap «{topic.title}» mavzusida uchraydi "
                            f"({topic.book}, {evidence_page}-bet).",
                evidence=Evidence(book=topic.book, page=evidence_page, quote=quote[:240]),
                difficulty="medium", topic=topic.title,
                competency=f"{topic.subject}.mavzu", seed="",
                tags=(f"topic_title={topic.title}", f"book={topic.book}"))


def usable_pairs(subject: str) -> list[tuple[TopicText, str, int]]:
    """(topic, sentence, real page): exactly what the `-topics` builder may use."""
    pairs: list[tuple[TopicText, str, int]] = []
    for topic in topics_for(subject):
        for sentence in sentences(topic):
            if len(sentence.strip()) < MIN_QUOTE:
                continue
            page = page_of_quote(subject, topic.book, sentence)
            if page is not None:
                pairs.append((topic, sentence, page))
    return pairs


def register_subject(subject: str) -> int:
    """Register one `-topics` algorithm; returns the number of usable topics."""
    usable = topics_for(subject)
    by_book: dict[str, list[str]] = {}
    for topic in usable:
        by_book.setdefault(topic.book, [])
        if topic.title not in by_book[topic.book]:
            by_book[topic.book].append(topic.title)
    pairs = usable_pairs(subject)
    if not pairs:
        return 0
    code = f"{subject}-topics"
    if any(entry.code == code for entry in algorithms_for(subject)):
        return len(usable)

    @algorithm(code, subject, "Mavzuni aniqlash (darslik gapi)", "medium", BATCH,
               competence=f"{subject}.mavzu")
    def builder(rng, level="medium"):
        topic, quote, page = rng.choice(pairs)
        pool = [title for title in by_book.get(topic.book, []) if title != topic.title]
        rng.shuffle(pool)
        return build_item(topic, quote, pool[:3], rng, page)

    @attach_validator(code)
    def validator(item: Item) -> str:
        tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
        title = tags.get("topic_title", "")
        if not title:
            raise ItemError(f"{item.algorithm}: topic_title teg yo'q")
        if len(item.evidence.quote.strip()) < MIN_QUOTE:
            raise ItemError(f"{item.algorithm}: dalil gapi juda qisqa")
        return title

    return len(pairs)


STOPWORDS = frozenset("""
va bilan uchun ham ammo lekin yoki ya'ni bu shu o'sha har bir kabi singari keyin oldin
edi ekan bo'lib bo'ladi bo'lgan qilib qilish mumkin kerak zarur juda eng ko'p kam
ular uning buning shuning shu u bu men sen biz siz ularning o'z
""".split())
TERM = re.compile(r"[A-Za-z\u0400-\u04ff][A-Za-z\u0400-\u04ff'-]{3,}")


def name_pairs(subject: str) -> list[tuple[str, str, str, int, int]]:
    """(term, sentence, book, page, grade): term occurs once in a real sentence."""
    pairs: list[tuple[str, str, str, int, int]] = []
    seen: set[str] = set()
    banned = ("chop etildi", "jamg'armasi", "nashriyot", "isbn", "muqova", "sahifalash")
    for topic in topics_for(subject):
        for sentence in sentences(topic):
            if not sentence[:1].isupper() or not sentence.rstrip().endswith("."):
                continue
            words = sentence.split()
            if not 8 <= len(words) <= 35:
                continue
            if any(marker in sentence.lower() for marker in banned):
                continue
            lowered = sentence.lower()
            candidates = [word for word in TERM.findall(sentence)
                          if len(word) >= 6 and word.lower() not in STOPWORDS
                          and lowered.count(word.lower()) == 1]
            candidates.sort(key=len, reverse=True)
            if not candidates:
                continue
            term = candidates[0]
            key = f"{term.lower()}|{sentence[:60].lower()}"
            if key in seen:
                continue
            page = page_of_quote(subject, topic.book, sentence)
            if page is None:
                continue
            seen.add(key)
            pairs.append((term, sentence, topic.book, page, topic.grade))
    return pairs


__all__ = ["TopicText", "build_item", "name_pairs", "register_subject", "sentences",
           "topics_for", "usable_pairs"]
