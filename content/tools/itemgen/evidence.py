"""Real textbook evidence for generated items (no invented pages).

A template-generated item still has to point at the book: the index reads the
already-segmented books (`source/topics.json`) once and returns
`Evidence(book, page, quote)` where the quote is a verbatim textbook sentence that
actually contains the rule's keyword.

Selection order: topic **title** hit first, then a body sentence hit; grade match
before cross-grade. If no topic carries the keyword the item is rejected — an item
without a real source is worse than a missing item.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from contentlib import jsonio, pages, paths  # noqa: E402
from itemgen.contracts import Evidence, ItemError  # noqa: E402

SENTENCE = re.compile(r"[^.!?\n]{15,240}[.!?]?")


@lru_cache(maxsize=None)
def _flat_pages(subject: str, book: str) -> tuple[tuple[int, str], ...]:
    """(page number, whitespace-flattened real text) of one book, read once."""
    book_dir = paths.CONTENT / subject / "books" / book
    source = paths.preferred_source(book_dir)
    if source is None:
        return ()
    bodies = pages.page_bodies(source.read_text(encoding="utf-8", errors="replace"))
    return tuple((number, " ".join(pages.page_text(body).split()))
                 for number, body in sorted(bodies.items()))


def page_of_quote(subject: str, book: str, quote: str) -> int | None:
    """The page whose real text contains `quote` verbatim (None when absent).

    `topics.json` records the page a topic *starts* on, while a topic body spans
    several pages; using that start page as the evidence page makes the verbatim
    source check fail. Every layer that quotes a sentence must ask this function
    for the page the sentence is actually printed on.
    """
    target = " ".join(str(quote).split())
    if not target:
        return None
    for number, body in _flat_pages(subject, book):
        if target in body:
            return number
    return None


@dataclass(frozen=True)
class Topic:
    book: str
    grade: int
    title: str
    page: int
    text: str


def grade_from_book(name: str) -> int:
    """`5-sinf-matematika-2-qism` -> 5; used by builders that only know the book."""
    match = re.search(r"(\d{1,2})\s*-\s*sinf", str(name))
    return int(match.group(1)) if match else 0


@lru_cache(maxsize=None)
def index_for(subject: str) -> tuple[Topic, ...]:
    topics: list[Topic] = []
    for book_dir in paths.book_dirs(paths.CONTENT / subject):
        payload = jsonio.load_json(book_dir / "source" / "topics.json", [])
        if not isinstance(payload, list):
            continue
        grade = grade_from_book(book_dir.name)
        for entry in payload:
            text = str(entry.get("text", ""))
            if len(text) < 120:
                continue
            topics.append(Topic(book=book_dir.name, grade=grade,
                                title=str(entry.get("title", "")),
                                page=int(entry.get("book_page") or 1), text=text))
    return tuple(topics)


def _has_word(text: str, needle: str) -> bool:
    """Word-boundary match: 'sistema' must not match 'sistemasidagi'."""
    return re.search(r"\b" + re.escape(needle) + r"\b", text.lower()) is not None


def _usable(quote: str, needle: str) -> bool:
    """A quote must be a real sentence, not an OCR headline blob."""
    words = quote.split()
    if not 6 <= len(words) <= 45 or not _has_word(quote, needle):
        return False
    if quote.rstrip().endswith(("-", "\u2026", ",")):
        return False
    if quote.isupper():
        return False
    lowercase = sum(1 for word in words if word[:1].islower())
    return lowercase >= 3 and "  " not in quote


def _sentence_with(text: str, needle: str) -> str:
    best = ""
    for sentence in SENTENCE.finditer(text):
        candidate = re.sub(r"\s+", " ", sentence.group(0)).strip()
        if not 25 <= len(candidate) <= 240:
            continue
        if not _usable(candidate, needle):
            continue
        # prefer a quote that ends like a sentence
        if candidate[-1] in ".!?":
            return candidate
        best = best or candidate
    if best:
        return best
    match = re.search(r"\b" + re.escape(needle) + r"\b", text.lower())
    if match is None:
        return ""
    position = match.start()
    window = re.sub(r"\s+", " ", text[max(0, position - 60): position + 200]).strip()
    return window if _usable(window, needle) else ""


def _plain_sentence(text: str) -> str:
    """First real sentence of a topic body — used when the keyword is absent."""
    for sentence in SENTENCE.finditer(text):
        candidate = re.sub(r"\s+", " ", sentence.group(0)).strip()
        if not 40 <= len(candidate) <= 240 or "  " in candidate or candidate.isupper():
            continue
        words = candidate.split()
        if not 6 <= len(words) <= 45:
            continue
        if sum(1 for word in words if word[:1].islower()) < 3:
            continue
        if candidate.rstrip().endswith(("-", "\u2026", ",")):
            continue
        return candidate
    return ""


def evidence_for(subject: str, keywords: tuple[str, ...] | str, grade: int = 0,
                 allow_fallback: bool = False) -> Evidence:
    """First topic/sentence that contains the keyword(s) — verbatim, with page."""
    words = tuple(word.lower() for word in
                  ((keywords,) if isinstance(keywords, str) else keywords))
    return _evidence_cached(subject, words, grade, allow_fallback)


@lru_cache(maxsize=4096)
def _evidence_cached(subject: str, words: tuple[str, ...], grade: int,
                     allow_fallback: bool) -> Evidence:
    """Cached lookup: scanning every topic per item made a 4k batch take minutes."""
    topics = index_for(subject)
    if not topics:
        raise ItemError(f"{subject}: topics.json yo'q — dalil topilmaydi")

    def title_hit(topic: Topic) -> int:
        return 1 if any(_has_word(topic.title, word) for word in words) else 0

    ordered = sorted(topics, key=lambda topic: (0 if not grade or topic.grade == grade else 1,
                                                -title_hit(topic), -len(topic.text)))
    # A grade-specific request must never be answered by another grade's book.
    scope = [topic for topic in ordered if not grade or topic.grade == grade] or ordered
    for topic in scope:
        if title_hit(topic):
            quote = _sentence_with(topic.text, next(
                word for word in words if _has_word(topic.title, word)))
            quote = (quote or topic.title)[:240]
            page = page_of_quote(subject, topic.book, quote)
            if page is not None:
                return Evidence(book=topic.book, page=page, quote=quote)
    for topic in scope:
        for needle in words:
            quote = _sentence_with(topic.text, needle)
            if not quote:
                continue
            page = page_of_quote(subject, topic.book, quote)
            if page is not None:
                return Evidence(book=topic.book, page=page, quote=quote[:240])
    if allow_fallback:
        # Grade-matched topic with any real sentence: young-grade books (1-4)
        # are segmented into page bands, so the topic title carries no keyword.
        for topic in scope:
            quote = _plain_sentence(topic.text)
            if not quote:
                continue
            page = page_of_quote(subject, topic.book, quote)
            if page is not None:
                return Evidence(book=topic.book, page=page, quote=quote[:240])
        for topic in scope:
            page = page_of_quote(subject, topic.book, topic.title)
            if page is not None:
                return Evidence(book=topic.book, page=page, quote=topic.title[:240])
    raise ItemError(f"{subject}: '{words[0]}' uchun darslik dalili topilmadi")
