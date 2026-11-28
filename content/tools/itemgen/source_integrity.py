"""Exact source provenance and subject-filter validation, with no SQL.

Never infer a chapter or topic solely from similar words or a nearby page.
Use explicit source object references and the textbook's topic hierarchy.
CERTIFICATE tasks follow their exam-specification provenance instead.
"""
from __future__ import annotations

import json
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[2]
CHAPTERLESS = "__NO_CHAPTER__"


def read_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, ValueError, OSError):
        return None


def validate_school_filters(row: dict, content_root: Path = CONTENT) -> list[str]:
    """Check a question's actual book, object, chapter, topic and direction.

    Return explicit problems rather than inventing or repairing metadata.
    """
    errors = []
    subject = row.get("subject")
    grade = row.get("grade")
    if not isinstance(subject, str) or subject == "tarix":
        return ["unsupported_or_excluded_subject"]
    profile = read_json(content_root / subject / "PROFILE.json")
    if not isinstance(profile, dict):
        return ["missing_subject_profile"]
    if type(grade) is not int or grade not in set(range(5,12)):
        errors.append("grade_out_of_scope")
    allowed = {d["code"]: d for d in profile.get("directions", [])
               if isinstance(d, dict) and isinstance(d.get("code"), str)}
    direction = row.get("direction_code")
    if direction not in allowed:
        errors.append("unknown_direction_code")
    source = row.get("source_object") or {}
    if not isinstance(source, dict):
        return errors + ["missing_source_object"]
    ref = source.get("id")
    if not isinstance(ref, str) or len(ref.split("/")) != 3:
        return errors + ["invalid_source_object_path"]
    book_name, kind, index = ref.split("/")
    if "/" in book_name or ".." in book_name or not index.isdecimal():
        return errors + ["unsafe_source_object_path"]
    book = content_root / subject / "books" / book_name
    evidence = row.get("evidence") or {}
    if not isinstance(evidence, dict):
        return errors + ["invalid_evidence"]
    if evidence.get("book") != book_name:
        errors.append("bank_book_differs_from_object")
    if kind == "topic":
        topics_source = read_json(book / "source" / "topics.json")
        if not isinstance(topics_source, list) or int(index) >= len(topics_source):
            return errors + ["source_topic_not_found"]
        obj = topics_source[int(index)]
        if (obj.get("book_page") != evidence.get("page")
            or str(evidence.get("quote") or "") not in str(obj.get("text") or "")):
            errors.append("source_topic_evidence_mismatch")
    else:
        facts = read_json(book / "facts" / f"{kind}.json")
        items = facts.get("items", []) if isinstance(facts, dict) else []
        if not isinstance(items, list) or int(index) >= len(items):
            return errors + ["source_object_not_found"]
        obj = items[int(index)]
        if (obj.get("book") != book_name or obj.get("grade") != grade
            or obj.get("page") != evidence.get("page")
            or obj.get("evidence") != evidence.get("quote")):
            errors.append("source_object_evidence_mismatch")
    if direction in allowed:
        source_kinds = allowed[direction].get("source_kinds") or []
        if source_kinds and kind not in source_kinds and kind != "topic" and not row.get("reviewed_direction_override"):
            errors.append("direction_not_supported_by_object_kind")
    topics = read_json(book / "source" / "topics.json")
    if not isinstance(topics, list):
        return errors + ["missing_book_topics"]
    title = row.get("topic")
    matches = [t for t in topics if isinstance(t, dict) and t.get("title") == title]
    if not matches:
        errors.append("topic_not_found_in_book_structure")
    elif len(matches) > 1:
        errors.append("ambiguous_duplicate_topic_title")
    elif not str(matches[0].get("text") or "").strip():
        errors.append("topic_has_no_text")
    else:
        source_page = evidence.get("page")
        # The topic boundary is checked by the object quote and the text,
        # not by assuming topic start page alone establishes exact location.
        quote = str(evidence.get("quote") or "").strip()
        source_text = str(matches[0].get("text") or "")
        if quote and quote not in source_text and not row.get("reviewed_topic_override"):
            errors.append("quote_not_inside_selected_topic")
        actual_chapter = str(matches[0].get("chapter") or "").strip() or CHAPTERLESS
        if row.get("chapter") != actual_chapter:
            errors.append("chapter_mismatch")
    return errors
