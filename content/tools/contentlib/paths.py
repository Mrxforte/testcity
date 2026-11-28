"""Where things live: repo roots, subjects, books and their `source/` files.

Every function takes the content root explicitly so tests can point at a
temporary directory instead of monkey-patching module globals.
"""
from __future__ import annotations

from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
CONTENT = TOOLS.parent

# Folders inside `content/` that are registries or metadata, not subjects.
SUBJECT_SKIP = frozenset({"tools", "certificates", "schema", "library", "exams", "nul",
                          "batches"})

# Derivative text files inside `source/`; a plain `.txt` is the real source.
SOURCE_SUFFIXES = (".raw.txt", ".ocr.txt", ".clean.txt")


def is_subject(path: Path) -> bool:
    path = Path(path)
    return (path.is_dir() and path.name not in SUBJECT_SKIP
            and not path.name.startswith(".") and (path / "PROFILE.json").exists())


def subject_dirs(content: Path | None = None, only: list[str] | tuple[str, ...] = (),
                 catalog_only: bool = False) -> list[Path]:
    """Subject folders under `content/`, sorted; `only` filters by code."""
    root = Path(content) if content is not None else CONTENT
    found = []
    for path in sorted(root.iterdir()):
        if not is_subject(path):
            continue
        if only and path.name not in only:
            continue
        if catalog_only and not is_catalog(path):
            continue
        found.append(path)
    return found


def subject_codes(content: Path | None = None, **kwargs) -> list[str]:
    return [path.name for path in subject_dirs(content, **kwargs)]


def is_catalog(subject_dir: Path) -> bool:
    from .jsonio import load_json

    return bool(load_json(Path(subject_dir) / "PROFILE.json", {}).get("catalog"))


def book_dirs(subject_dir: Path) -> list[Path]:
    books = Path(subject_dir) / "books"
    if not books.is_dir():
        return []
    return [path for path in sorted(books.iterdir()) if path.is_dir()]


def source_files(book_dir: Path) -> list[Path]:
    source = Path(book_dir) / "source"
    if not source.is_dir():
        return []
    return [path for path in sorted(source.glob("*.txt")) if path.is_file()]


def plain_sources(book_dir: Path) -> list[Path]:
    """`.txt` files that are real sources (not raw/ocr/clean derivatives)."""
    return [path for path in source_files(book_dir)
            if not path.name.endswith(SOURCE_SUFFIXES)]


def preferred_source(book_dir: Path) -> Path | None:
    """The text the pipeline reads: plain > clean > ocr > anything."""
    plain = plain_sources(book_dir)
    if plain:
        return plain[0]
    for suffix in (".clean.txt", ".ocr.txt"):
        derived = [path for path in source_files(book_dir) if path.name.endswith(suffix)]
        if derived:
            return derived[0]
    sources = source_files(book_dir)
    return sources[0] if sources else None


def derived_source(book_dir: Path, suffix: str) -> Path:
    """`<book>/source/<stem><suffix>` — e.g. `.ocr.txt`, using the plain stem."""
    plain = plain_sources(book_dir)
    stem = plain[0].stem if plain else Path(book_dir).name
    return Path(book_dir) / "source" / f"{stem}{suffix}"
