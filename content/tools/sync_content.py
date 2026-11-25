"""Turn the PDF library into per-subject content: text -> facts -> structure.

Every book is structured with its own subject contract (RULES.md 3.5): mathematics
gets formulas/problems, literature gets poems/authors, music gets tools/materials,
law gets events/persons/rules. Nothing is forced into one generic shape.

Steps per book (G0 -> G3 -> G4b):
    source/<Nomi>.txt       PyMuPDF text with <<<PAGE n>>> markers
    source/metadata.json    publication year + edition (from library/books.json)
    facts/<kind>.json       subject-specific kinds (extract_structural_facts.py)
    structure/              manifest + chunks (build_book_structure.py)

Scanned books (text layer is only a watermark) are marked
``training.blocked=no_text_layer`` instead of producing garbage facts.

Usage (from testcity/):
  python content/tools/sync_content.py --list                 # what is missing
  python content/tools/sync_content.py --all                  # every missing book
  python content/tools/sync_content.py --subject astronomiya
  python content/tools/sync_content.py --all --force           # rebuild everything
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

CONTENT = TOOLS.parent
DEFAULT_INVENTORY = CONTENT / "library" / "books.json"
MIN_CHARS_PER_PAGE = 100
# Subjects already covered by a hand-written extractor: the generic pipeline must
# not overwrite their facts (they carry subject-specific patterns).
SPECIALIZED_EXTRACTORS = {
    "kimyo": "extract_chemistry_facts",
    "fizika": "extract_physics_facts",
    "biologiya": "extract_biology_facts",
    "adabiyot": "extract_literature_facts",
    "geografiya": "extract_geography_facts",
    "ona-tili": "extract_ona_tili_facts",
}
SPECIALIZED_SUBJECTS = set(SPECIALIZED_EXTRACTORS) | {"tarix"}
SOURCE_FILE_NAMES = {
    "matematika": "Matematika", "informatika": "Informatika", "ingliz-tili": "Ingliz-tili",
    "rus-tili": "Rus-tili", "fransuz-tili": "Fransuz-tili", "nemis-tili": "Nemis-tili",
    "ozbek-tili": "Ozbek-tili", "astronomiya": "Astronomiya", "tabiatshunoslik": "Tabiatshunoslik",
    "tabiiy-fanlar": "Tabiiy-fanlar", "dunyo-dinlari-tarixi": "Dunyo-dinlari-tarixi",
    "huquq": "Huquq", "manaviyat-asoslari": "Manaviyat-asoslari",
    "milliy-istiqlol-goyasi": "Milliy-istiqlol-goyasi", "odobnoma": "Odobnoma",
    "tarbiya": "Tarbiya", "vatan-tuygusi": "Vatan-tuygusi", "musiqa": "Musiqa",
    "tasviriy-sanat": "Tasviriy-sanat", "chizmachilik": "Chizmachilik",
    "texnologiya": "Texnologiya", "jismoniy-tarbiya": "Jismoniy-tarbiya",
    "chaqiruv-tayyorgarligi": "Chaqiruv-tayyorgarligi", "iqtisod": "Iqtisod",
    # specialized extractors look for these exact names
    "kimyo": "Kimyo", "fizika": "Fizika", "biologiya": "Biologiya",
    "adabiyot": "Adabiyot", "geografiya": "Geografiya", "ona-tili": "Ona_tili",
}

# Library title -> existing content folder when the names differ substantially.
BOOK_ALIASES = {
    ("kimyo", "10-sinf-organik-kimyo"): "10-sinf_Kimyo",
    ("kimyo", "11-sinf-umumiy-kimyo"): "11-sinf_Kimyo",
}


def load_module(name: str):
    import importlib.util

    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look the module up by __module__
    spec.loader.exec_module(module)
    return module


FACTS = load_module("extract_structural_facts")
STRUCTURE = load_module("build_book_structure")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def book_tokens(name: str) -> tuple[str, ...]:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower())
    return tuple(sorted(token for token in slug.split("-") if token and token != "sinf"))


EDITION_SUFFIX = re.compile(r"-\d{4}-\d+nashr$")


def match_tokens(name: str) -> tuple[str, ...]:
    """Tokens without the edition suffix `-2020-3nashr` that sync appends."""
    return book_tokens(EDITION_SUFFIX.sub("", name))


def book_meta(book_dir: Path) -> dict:
    path = book_dir / "source" / "metadata.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def find_book_dir(subject: str, title: str, item: dict | None = None) -> Path | None:
    """Existing folder for this book; a different edition is a different folder."""
    books_dir = CONTENT / subject / "books"
    if not books_dir.is_dir():
        return None
    alias = BOOK_ALIASES.get((subject, title))
    if alias:
        candidate = books_dir / alias
        return candidate if candidate.is_dir() else None
    tokens = match_tokens(title)
    matches = [p for p in books_dir.iterdir() if p.is_dir() and match_tokens(p.name) == tokens]
    if not matches:
        return None
    if item is not None and item.get("year"):
        year = item["year"]
        same = [p for p in matches if book_meta(p).get("year") in (None, year)]
        if not same:
            return None  # only other editions exist: this is a new edition folder
        matches = same
    return sorted(matches)[0]


def unique_book_dir(subject: str, item: dict) -> Path:
    """Reuse an existing folder; two editions of one book get `<title>-<year>`."""
    existing = find_book_dir(subject, item["title"], item)
    if existing is not None:
        return existing
    books_dir = CONTENT / subject / "books"
    base = item["title"]
    candidate = books_dir / base
    if not candidate.exists():
        return candidate
    year = item.get("year") or "n"
    edition = item.get("edition") or "n"
    return books_dir / f"{base}-{year}-{edition}nashr"


def extract_text(pdf_path: Path) -> str:
    """PyMuPDF text (pdfplumber returns blank pages for these books)."""
    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    try:
        blocks = []
        for number in range(doc.page_count):
            try:
                body = doc[number].get_text("text") or ""
            except Exception:
                body = ""
            lines = [line.rstrip() for line in body.split("\n")]
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            blocks.append(f"<<<PAGE {number + 1}>>>\n" + "\n".join(lines))
        return "\n".join(blocks) + "\n"
    finally:
        doc.close()


def write_source(book_dir: Path, subject: str, item: dict) -> tuple[Path, float]:
    stem = SOURCE_FILE_NAMES.get(subject, clean(item["title"]).replace(" ", "-"))
    target = book_dir / "source" / f"{stem}.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    text = extract_text(Path(item["file"]))
    target.write_text(text, encoding="utf-8")
    pages = max(1, text.count("<<<PAGE "))
    return target, len(text) / pages


def write_metadata(book_dir: Path, item: dict) -> None:
    payload = {
        "year": item.get("year"),
        "edition": item.get("edition"),
        "edition_text": item.get("edition_text", ""),
        "pages": item.get("pages"),
        "file": item.get("rel_file") or item.get("file"),
        "year_source": item.get("year_source"),
        "year_confidence": item.get("year_confidence"),
        "source": "content/library/books.json",
    }
    target = book_dir / "source" / "metadata.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def blocked_manifest(book_dir: Path, subject: str, item: dict, reason: str, pages: int,
                     chars: int) -> dict:
    structure = {
        "book": book_dir.name,
        "subject": subject,
        "archetype": (FACTS.SUBJECT_RULES.get(subject) or {}).get("archetype", ""),
        "grade": item.get("grade", 0),
        "source": {"file": f"source/{item['title']}.txt", "pages": pages, "chars": chars},
        "layers": {"facts": {"records": 0, "kinds": {}, "kinds_total": 0,
                            "pages_with_facts": 0}, "knowledge": {}},
        "chunks": {"unit": "page_band", "count": 0, "file": "structure/chunks.jsonl",
                   "with_text": False},
        "coverage": {"page_coverage": 0.0, "fact_kind_coverage": 0.0,
                     "min_page_coverage": 0.0, "min_fact_kinds": 0},
        "training": {"schema": "content/schema/book_structure.json#chunk_record",
                     "ready": False, "blocked": reason},
        "quality": reason,
        "edition": {key: item.get(key) for key in ("year", "edition") if item.get(key)},
    }
    out = book_dir / "structure"
    out.mkdir(parents=True, exist_ok=True)
    (out / "structure.json").write_text(json.dumps(structure, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8")
    (out / "chunks.jsonl").write_text("", encoding="utf-8")
    return structure


def sync_book(subject: str, item: dict, force: bool = False) -> dict:
    rules = FACTS.SUBJECT_RULES.get(subject)
    extractor = SPECIALIZED_EXTRACTORS.get(subject)
    existing = find_book_dir(subject, item["title"], item)
    if rules is None and extractor is None:
        # No extractor (tarix): only an existing, already-processed book can get
        # a structure; empty folders are not created.
        if existing is None or not (
                (existing / "facts").is_dir() and any((existing / "facts").glob("*.json"))):
            return {"file": item["file"], "subject": subject, "status": "no-extractor"}
    book_dir = unique_book_dir(subject, item)
    book_dir.mkdir(parents=True, exist_ok=True)
    write_metadata(book_dir, item)

    sources = sorted(p for p in (book_dir / "source").glob("*.txt") if p.is_file())
    plain = [p for p in sources
             if not p.name.endswith((".raw.txt", ".ocr.txt", ".clean.txt"))]
    usable = plain or sources  # an OCR'd book keeps only <Nomi>.clean.txt
    if force or not usable:
        source_path, cpp = write_source(book_dir, subject, item)
    else:
        source_path = usable[0]
        text = source_path.read_text(encoding="utf-8")
        cpp = len(text) / max(1, text.count("<<<PAGE "))

    text = source_path.read_text(encoding="utf-8")
    pages = text.count("<<<PAGE ")
    if cpp < MIN_CHARS_PER_PAGE and pages >= 8 and not (book_dir / "facts").is_dir():
        blocked_manifest(book_dir, subject, item, "no_text_layer", pages, len(text))
        return {"file": item["file"], "subject": subject, "book": book_dir.name,
                "status": "blocked-no-text", "pages": pages, "cpp": round(cpp)}

    has_facts = (book_dir / "facts").is_dir() and any((book_dir / "facts").glob("*.json"))
    if force or not has_facts:
        if rules:
            code = run_facts(subject, book_dir.name)
            if code != 0 and FACTS.control_ratio(text) > FACTS.GLYPH_CONTROL_RATIO:
                blocked_manifest(book_dir, subject, item, "glyph_cipher", pages, len(text))
                return {"file": item["file"], "subject": subject, "book": book_dir.name,
                    "status": "blocked-glyph", "pages": pages, "cpp": round(cpp)}
        elif extractor:
            code = run_specialized(subject, book_dir.name)
        else:
            return {"file": item["file"], "subject": subject, "book": book_dir.name,
                    "status": "no-extractor"}
        if code != 0:
            return {"file": item["file"], "subject": subject, "book": book_dir.name,
                "status": "facts-failed"}
    ensure_profile(subject, rules["archetype"] if rules else "fact_extraction")
    code = run_structure(subject, book_dir.name)
    if code != 0:
        return {"file": item["file"], "subject": subject, "book": book_dir.name,
            "status": "structure-failed"}

    index = book_dir / "facts" / "index.json"
    kinds = json.loads(index.read_text(encoding="utf-8")).get("kinds", {}) if index.exists() else {}
    return {"file": item["file"], "subject": subject, "book": book_dir.name,
            "status": "ok", "pages": pages,
            "cpp": round(cpp), "records": sum(kinds.values()), "kinds": len(kinds)}


def run_facts(subject: str, book: str) -> int:
    argv = ["--subject", subject, "--book", book, "--quiet"]
    try:
        return FACTS.main(argv)
    except SystemExit as exc:  # argparse / early exit
        return int(exc.code or 0)


def run_specialized(subject: str, book: str) -> int:
    name = SPECIALIZED_EXTRACTORS[subject]
    module = load_module(name)
    argv = ["--book", book, "--quiet"]
    try:
        return module.main(argv)
    except SystemExit as exc:
        return int(exc.code or 0)


def run_structure(subject: str, book: str) -> int:
    argv = ["--subject", subject, "--book", book, "--quiet"]
    try:
        return STRUCTURE.main(argv)
    except SystemExit as exc:
        return int(exc.code or 0)


_VALIDATOR = None


def validator():
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = load_module("validate_structure")
    return _VALIDATOR


def ensure_profile(subject: str, archetype: str) -> Path:
    """A subject folder needs PROFILE.json before build_book_structure.py runs."""
    profile_path = CONTENT / subject / "PROFILE.json"
    if profile_path.exists():
        return profile_path
    validator().write_profiles(CONTENT, only=subject, archetype=archetype)
    profile_path = CONTENT / subject / "PROFILE.json"
    if profile_path.exists():
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        profile["catalog_subject"] = subject
        profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
    return profile_path


def is_cross_subject(item: dict, subjects: list[str]) -> bool:
    """`fizika/11-sinf-astronomiya.pdf` belongs to astronomiya, not to fizika.

    A shorter subject code inside a longer one is not a conflict:
    ``jismoniy-tarbiya`` contains ``tarbiya``, but the book belongs to the former.
    """
    tokens = set(re.split(r"[^a-z\u0400-\u04ff]+", item["title"].lower()))
    current = set(item["subject"].split("-"))
    for other in subjects:
        if other == item["subject"]:
            continue
        parts = {part for part in other.split("-") if part}
        if not parts or parts <= current:
            continue  # same or less specific subject code
        if parts <= tokens:
            return True
    return False


def select(items: list[dict], subjects: list[str], grades: list[int],
           kinds: list[str]) -> list[dict]:
    selected = []
    known = sorted({item["subject"] for item in items})
    for item in items:
        if subjects and item["subject"] not in subjects:
            continue
        if grades and item.get("grade") not in grades:
            continue
        if kinds and item.get("kind") not in kinds:
            continue
        if is_cross_subject(item, known):
            continue
        selected.append(item)
    return selected


def pending(items: list[dict], force: bool) -> list[dict]:
    """Books whose facts/structure do not exist yet."""
    result = []
    for item in items:
        book_dir = find_book_dir(item["subject"], item["title"], item)
        if book_dir is None or force:
            result.append(item)
            continue
        has_facts = (book_dir / "facts").is_dir() and any((book_dir / "facts").glob("*.json"))
        has_structure = (book_dir / "structure" / "structure.json").exists()
        if not (has_facts and has_structure):
            result.append(item)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PDF library -> per-subject content pipeline")
    parser.add_argument("--inventory", default=str(DEFAULT_INVENTORY))
    parser.add_argument("--subject", action="append", default=[], help="only these subjects")
    parser.add_argument("--grade", action="append", type=int, default=[])
    parser.add_argument("--kind", action="append", default=[],
                        help="darslik / daftar / metodika (default: all)")
    parser.add_argument("--list", action="store_true", help="show pending books, do not build")
    parser.add_argument("--all", action="store_true", help="build every pending book")
    parser.add_argument("--force", action="store_true", help="rebuild text/facts/structure")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    inventory_path = Path(args.inventory)
    if not inventory_path.exists():
        print(f"ERROR: inventar yo'q -> {inventory_path} "
              "(book_library.py --root ...)", file=sys.stderr)
        return 1
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    root = Path(inventory.get("root", ""))
    items = select(inventory["items"], args.subject, args.grade, args.kind)
    for item in items:
        item["rel_file"] = item["file"]
        if not Path(item["file"]).is_absolute():
            item["file"] = str(root / item["file"])

    todo = pending(items, args.force)
    if args.limit:
        todo = todo[: args.limit]

    by_subject: dict[str, list[dict]] = defaultdict(list)
    for item in todo:
        by_subject[item["subject"]].append(item)

    if args.list:
        for subject in sorted(by_subject):
            rules = FACTS.SUBJECT_RULES.get(subject)
            tag = rules["family"] if rules else ("specialized" if subject in SPECIALIZED_SUBJECTS
                                                 else "no-rules")
            books = by_subject[subject]
            print(f"\n{subject}  [{tag}]  {len(books)} kitob")
            for item in books:
                print(f"    {item['grade']:>2}-sinf  {item['year']}  "
                      f"{item['kind']:<9} {item['title']}")
        print(f"\njami: {len(todo)} kitob ishlanmagan")
        return 0

    if not args.all and not args.subject:
        print("ERROR: --all yoki --subject bering (yoki --list)", file=sys.stderr)
        return 2

    results = []
    for index, item in enumerate(todo, start=1):
        result = sync_book(item["subject"], item, args.force)
        results.append(result)
        if not args.quiet:
            detail = ""
            if result.get("status") == "ok":
                detail = (f"pages={result['pages']} cpp={result['cpp']} "
                          f"records={result['records']} kinds={result['kinds']}")
            elif result.get("status") == "blocked-no-text":
                detail = f"pages={result['pages']} cpp={result['cpp']} (OCR kerak)"
            print(f"[{index}/{len(todo)}] {item['subject']}/{result.get('book', item['title'])} "
                  f"{result.get('status')} {detail}")

    summary: dict[str, dict] = {}
    for result in results:
        subject = result.get("subject") or "?"
        bucket = summary.setdefault(subject, defaultdict(int))
        bucket[result.get("status", "unknown")] += 1
    if not args.quiet:
        print("\n=== xulosa ===")
        for subject, counts in sorted(summary.items()):
            parts = ", ".join(f"{key}:{value}" for key, value in sorted(counts.items()))
            print(f"  {subject:28} {parts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
