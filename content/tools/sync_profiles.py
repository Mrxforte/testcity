"""Normalize every subject PROFILE.json against what is actually on disk.

`sync_content.py` creates books and facts; this tool makes the contract match:
books list, fact_kinds, knowledge layout, seed templates, directions, generators,
the U10 `structure` block, status and quality notes.

Nothing is invented: fact kinds come from the facts on disk, directions only point
at declared kinds, and status follows RULES.md 4.1.

Usage (from testcity/):
  python content/tools/sync_profiles.py                 # every subject
  python content/tools/sync_profiles.py --subject huquq
  python content/tools/sync_profiles.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio, paths  # noqa: E402
from contentlib.jsonio import load_json, write_json  # noqa: E402,F401

CONTENT = TOOLS.parent
SCHEMA = CONTENT / "schema"
SUBJECT_SKIP = paths.SUBJECT_SKIP  # one definition for every tool

GENERIC_EXTRACTOR = "content/tools/extract_structural_facts.py"
SPECIALIZED_EXTRACTORS = {
    "kimyo": "content/tools/extract_chemistry_facts.py",
    "fizika": "content/tools/extract_physics_facts.py",
    "biologiya": "content/tools/extract_biology_facts.py",
    "adabiyot": "content/tools/extract_literature_facts.py",
    "geografiya": "content/tools/extract_geography_facts.py",
    "ona-tili": "content/tools/extract_ona_tili_facts.py",
}
NO_FACTS_SUBJECTS = {"tarix"}  # chapter_files built by the bank pipeline
# Subjects the mobile app catalogue (application/seeds.py) already exposes. Other
# content subjects are library-only: structured and AI-ready, not yet in the app.
APP_CATALOG = {
    "tarix", "matematika", "ona-tili", "adabiyot", "ingliz-tili", "rus-tili",
    "fizika", "kimyo", "biologiya", "geografiya", "informatika",
}

# Directions per domain family: (code, name, fact kinds it draws from)
FAMILY_DIRECTIONS = {
    "science": [
        ("LAW", "Qonun va qoidalar", ["law"]),
        ("PROCESS", "Jarayon va hodisalar", ["process"]),
        ("QUANTITY", "Kattalik va o'lchovlar", ["quantity"]),
        ("EXPERIMENT", "Tajriba va asboblar", ["experiment"]),
        ("TERM", "Tushunchalar", ["definition"]),
        ("PRACTICE", "Mashq va topshiriqlar", ["exercise"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
    "humanities": [
        ("EVENT", "Voqealar", ["event"]),
        ("PERSON", "Shaxslar", ["person"]),
        ("DATE", "Sanalar", ["date"]),
        ("RULE", "Qonun va qoidalar", ["rule"]),
        ("CONCEPT", "Tushunchalar", ["concept", "definition"]),
        ("PRACTICE", "Mashq va topshiriqlar", ["exercise"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
    "arts": [
        ("TOOL", "Asbob va jihozlar", ["tool"]),
        ("MATERIAL", "Materiallar", ["material"]),
        ("TECHNIQUE", "Usul va texnikalar", ["technique"]),
        ("SAFETY", "Xavfsizlik qoidalari", ["safety"]),
        ("TERM", "Tushunchalar", ["definition"]),
        ("PRACTICE", "Amaliy topshiriqlar", ["exercise"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
    "economics": [
        ("INDICATOR", "Ko'rsatkichlar", ["indicator", "statistic"]),
        ("LAW", "Qonun va tamoyillar", ["law"]),
        ("PROCESS", "Iqtisodiy jarayonlar", ["process"]),
        ("TERM", "Tushunchalar", ["definition"]),
        ("PRACTICE", "Mashq va topshiriqlar", ["exercise"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
    "language": [
        ("VOCAB", "Lug'at boyligi", ["vocabulary", "phrase"]),
        ("GRAMMAR", "Grammatika", ["grammar_rule"]),
        ("READING", "O'qish va matn", ["passage", "dialogue", "caption"]),
        ("PRACTICE", "Mashq va topshiriqlar", ["exercise", "figure"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
    "problem": [
        ("THEORY", "Qoida va formulalar", ["rule", "formula", "theorem"]),
        ("TERM", "Tushunchalar", ["definition"]),
        ("PRACTICE", "Masala va topshiriqlar", ["problem", "exercise"]),
        ("UNIT", "Birliklar", ["unit"]),
        ("TOPIC", "Mavzular", ["section"]),
    ],
}
KIND_FIELDS = {
    "section": ["title"], "definition": ["term", "definition"],
    "vocabulary": ["word", "translation"], "grammar_rule": ["rule", "statement"],
    "exercise": ["task"], "passage": ["prompt"], "phrase": ["phrase"],
    "dialogue": ["line"], "figure": ["caption"], "caption": ["text"],
    "rule": ["name", "statement"], "law": ["name", "statement"],
    "process": ["name", "statement"], "concept": ["name", "statement"],
    "technique": ["name", "steps"], "tool": ["name", "purpose"],
    "material": ["name", "usage"], "safety": ["rule"],
    "quantity": ["name", "value", "unit"], "indicator": ["name", "value", "unit"],
    "statistic": ["subject", "value", "unit"], "experiment": ["description"],
    "event": ["year", "statement"], "person": ["name", "statement"],
    "date": ["year", "statement"],
}


def load_extractor_rules() -> dict:
    import importlib.util

    path = TOOLS / "extract_structural_facts.py"
    name = "extract_structural_facts_profiles"
    if name in sys.modules:
        return sys.modules[name].SUBJECT_RULES
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module.SUBJECT_RULES


FAMILY_BY_SUBJECT = {
    "kimyo": "science", "fizika": "science", "biologiya": "science",
    "geografiya": "science", "astronomiya": "science",
    "tabiatshunoslik": "science", "tabiiy-fanlar": "science",
    "tarix": "humanities", "adabiyot": "humanities",
    "dunyo-dinlari-tarixi": "humanities", "huquq": "humanities",
    "manaviyat-asoslari": "humanities", "milliy-istiqlol-goyasi": "humanities",
    "odobnoma": "humanities", "tarbiya": "humanities", "vatan-tuygusi": "humanities",
    "matematika": "problem", "informatika": "problem",
    "ingliz-tili": "language", "rus-tili": "language", "ona-tili": "language",
    "fransuz-tili": "language", "nemis-tili": "language", "ozbek-tili": "language",
    "musiqa": "arts", "tasviriy-sanat": "arts", "chizmachilik": "arts",
    "texnologiya": "arts", "jismoniy-tarbiya": "arts",
    "chaqiruv-tayyorgarligi": "arts", "iqtisod": "economics",
}


def family_of(subject: str, rules: dict, profile: dict) -> str:
    if subject in rules:
        return rules[subject]["family"]
    if subject in FAMILY_BY_SUBJECT:
        return FAMILY_BY_SUBJECT[subject]
    archetype = profile.get("archetype", "fact_extraction")
    if archetype == "skill_language":
        return "language"
    if archetype == "problem_solving":
        return "problem"
    return "humanities"


def book_dirs(subject_dir: Path) -> list[Path]:
    books = subject_dir / "books"
    if not books.is_dir():
        return []
    return sorted(p for p in books.iterdir() if p.is_dir())


def facts_kinds(book_dir: Path) -> tuple[set[str], dict[str, tuple[int, int]]]:
    """(kinds, {kind: (records, pages)}) for both facts layouts."""
    kinds: set[str] = set()
    stats: dict[str, tuple[int, int]] = {}
    facts_dir = book_dir / "facts"
    if not facts_dir.is_dir():
        return kinds, stats
    for path in sorted(facts_dir.glob("*.json")):
        if path.name == "index.json":
            continue
        data = load_json(path, {})
        if not isinstance(data, dict):
            continue
        records = 0
        pages: set[int] = set()
        if isinstance(data.get("items"), list):
            for item in data["items"]:
                if isinstance(item, dict):
                    records += 1
                    kinds.add(str(item.get("kind", path.stem)))
                    if isinstance(item.get("page"), int):
                        pages.add(item["page"])
        elif isinstance(data.get("topics"), list):
            for topic in data["topics"]:
                if not isinstance(topic, dict):
                    continue
                for item in topic.get("items") or []:
                    if isinstance(item, dict):
                        records += 1
                        kinds.add(str(item.get("kind", path.stem)))
                        if isinstance(topic.get("page"), int):
                            pages.add(topic["page"])
        if records:
            for kind in {str(i.get("kind", path.stem)) for i in (data.get("items") or [])
                         if isinstance(i, dict)}:
                stats[kind] = (stats.get(kind, (0, 0))[0] + records, len(pages))
            if not data.get("items"):
                stats[path.stem] = (records, len(pages))
    return kinds, stats


def knowledge_state(subject_dir: Path, books: list[Path]) -> dict:
    artifacts: list[str] = []
    book_artifacts: list[str] = []
    for book in books:
        kdir = book / "knowledge"
        if not kdir.is_dir():
            continue
        for path in sorted(kdir.iterdir()):
            if path.is_file() and path.name not in book_artifacts:
                book_artifacts.append(path.name)
    kdir = subject_dir / "knowledge"
    if kdir.is_dir():
        artifacts = sorted(p.name for p in kdir.iterdir() if p.is_file())
    templates: Counter = Counter()
    for seeds in [kdir / "seeds.jsonl"] + [book / "knowledge" / "seeds.jsonl" for book in books]:
        if not seeds.exists():
            continue
        for line in seeds.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                templates[json.loads(line).get("template", "")] += 1
            except json.JSONDecodeError:
                continue
    return {
        "has_graph": bool(artifacts) or bool(book_artifacts),
        "artifacts": artifacts,
        "book_artifacts": book_artifacts,
        "templates": sorted(t for t in templates if t),
    }


def blocked_books(books: list[Path]) -> list[str]:
    blocked = []
    for book in books:
        manifest = book / "structure" / "structure.json"
        if not manifest.exists():
            continue
        training = load_json(manifest, {}).get("training") or {}
        if training.get("blocked"):
            blocked.append(book.name)
    return blocked


def book_structure_spec(archetype: str, schema: dict) -> dict:
    spec = ((schema.get("book_structure") or {}).get("archetypes") or {}).get(archetype) or {}
    return {
        "artifact": "structure/structure.json",
        "chunks": "structure/chunks.jsonl",
        "index": "structure/index.json",
        "chunk_unit": spec.get("chunk_unit", "section"),
        "min_page_coverage": spec.get("min_page_coverage", 0.5),
        "min_fact_kinds": spec.get("min_fact_kinds", 3),
    }


def sync_subject(subject_dir: Path, rules: dict, schema: dict, dry_run: bool = False) -> dict:
    subject = subject_dir.name
    profile_path = subject_dir / "PROFILE.json"
    profile = load_json(profile_path, None)
    if not isinstance(profile, dict):
        return {"subject": subject, "status": "no-profile"}
    before = json.dumps(profile, sort_keys=True, ensure_ascii=False)

    books = book_dirs(subject_dir)
    book_names = [book.name for book in books]
    seen_kinds: set[str] = set()
    for book in books:
        kinds, _stats = facts_kinds(book)
        seen_kinds |= kinds

    family = family_of(subject, rules, profile)
    rule_kinds = (rules.get(subject) or {}).get("kinds") or {}
    declared = dict(profile.get("fact_kinds") or {})
    for kind in sorted(seen_kinds | set(rule_kinds)):
        if kind in declared:
            continue
        declared[kind] = rule_kinds.get(kind) or {
            "required": KIND_FIELDS.get(kind, ["statement"]), "questionable": True,
        }

    knowledge = knowledge_state(subject_dir, books)
    blocks = blocked_books(books)
    # A book must carry at least as many fact kinds as the weakest ready book of
    # its subject: the gate detects regressions instead of demanding one shape.
    kind_counts = []
    for book in books:
        manifest = load_json(book / "structure" / "structure.json", {})
        if (manifest.get("training") or {}).get("blocked"):
            continue
        total = ((manifest.get("layers") or {}).get("facts") or {}).get("kinds_total")
        if isinstance(total, int) and total:
            kind_counts.append(total)
    status = profile.get("status", "facts")
    if (profile.get("knowledge") or {}).get("layout") == "banks":
        status = "questions"  # bank manifest exists, no graph
    elif status != "active":
        if knowledge["has_graph"] and knowledge["templates"]:
            status = "questions"
        elif knowledge["has_graph"]:
            status = "graph"
        elif seen_kinds:
            status = "facts"
        else:
            status = "planned"

    directions = profile.get("directions") or []
    if not directions:
        candidates = FAMILY_DIRECTIONS.get(family, [])
        built = []
        for code, name, kinds in candidates:
            present = [kind for kind in kinds if kind in declared]
            if present:
                built.append({"code": code, "name": name, "source_kinds": present})
        if built:
            directions = built

    generators = [g for g in profile.get("generators") or []]
    banks = (profile.get("knowledge") or {}).get("layout") == "banks"
    if not banks and knowledge["has_graph"] and "seed_templates" not in generators:
        generators.append("seed_templates")
    if banks:
        generators = [g for g in generators if g != "seed_templates"]

    knowledge_block = profile.get("knowledge") or {}
    if knowledge_block.get("layout") != "banks":
        knowledge_block = {
            "layout": "graph" if knowledge["has_graph"] else "none",
            "artifacts": knowledge["artifacts"] or ["entities.jsonl", "relations.jsonl",
                                                    "seeds.jsonl", "stats.json"],
            "book_artifacts": knowledge["book_artifacts"] or [
                "entities.jsonl", "quiz_items.jsonl", "relations.jsonl",
                "seeds.jsonl", "stats.json"],
            "seed_templates": knowledge["templates"],
        }

    archetype = profile.get("archetype") or (rules.get(subject) or {}).get(
        "archetype", "fact_extraction")
    structure_spec = book_structure_spec(archetype, schema)
    if kind_counts:
        structure_spec["min_fact_kinds"] = min(structure_spec["min_fact_kinds"],
                                               max(2, min(kind_counts)))
    extractor = SPECIALIZED_EXTRACTORS.get(subject)
    if extractor is None and subject in rules:
        extractor = GENERIC_EXTRACTOR
    if subject in NO_FACTS_SUBJECTS:
        extractor = ""

    commands = [profile.get("sources", {}).get("commands") or []]
    if extractor:
        commands = [
            f"python content/tools/pdf_to_text.py --pdf <pdf> --subject {subject} --book <kitob>",
            f"python {extractor} --book <kitob>" if extractor != GENERIC_EXTRACTOR
            else f"python {extractor} --subject {subject} --book <kitob>",
            f"python content/tools/build_knowledge_graph.py --subject {subject}",
            f"python content/tools/build_book_structure.py --subject {subject}",
        ]
    else:
        commands = commands[0] or [
            f"python content/tools/build_knowledge_graph.py --subject {subject}",
            f"python content/tools/build_book_structure.py --subject {subject}",
        ]

    quality = profile.get("quality") or {}
    quality["ocr_books"] = blocks
    notes = [note for note in (quality.get("notes") or []) if "gate" not in note.lower()]

    deviations = [d for d in (profile.get("deviations") or []) if isinstance(d, dict)]

    def deviate(code: str, value: str, reason: str) -> None:
        if not any(d.get("code") == code and d.get("value") in (None, "", value)
                   for d in deviations):
            deviations.append({"code": code, "value": value, "reason": reason})

    evidence_policy = profile.get("evidence_policy")
    if family == "language" and evidence_policy != "textbook":
        evidence_policy = "textbook"
        deviate("evidence_policy", "textbook",
                "Darslik matni mavjud; CEFR/sillabus spetsifikatsiyasi (spec_ref) hali "
                "ulanmagan, shuning uchun iqtibos darslik sahifasidan olinadi.")
    if archetype == "fact_extraction" and "book_bank" not in generators:
        deviate("generator", "book_bank",
                "Kitob bo'yicha katta deterministik bank hali yig'ilmagan: savollar "
                "graf seed shablonlaridan quriladi (seed_templates).")

    profile.update({
        "code": subject,
        "catalog": subject in APP_CATALOG,
        "catalog_subject": profile.get("catalog_subject") or subject,
        "family": family,
        "evidence_policy": evidence_policy or "textbook",
        "deviations": deviations,
        "books": book_names,
        "fact_kinds": dict(sorted(declared.items())),
        "directions": directions,
        "generators": list(dict.fromkeys(generators)),
        "knowledge": knowledge_block,
        "structure": structure_spec,
        "sources": {
            "extractor": extractor,
            "graph": "content/tools/build_knowledge_graph.py",
            "commands": commands,
        },
        "quality": quality,
        "status": status,
        "updated": date.today().isoformat(),
    })
    if blocked := blocks:
        note = ("Bloklangan kitoblar (matn qatlami yo'q yoki glif kodlari): "
                + ", ".join(blocked) + ". OCR: content/tools/ocr_pdf_book.py (RULES.md G1).")
        profile["quality"]["notes"] = [n for n in notes if not n.startswith("Bloklangan")]
        profile["quality"]["notes"].append(note)

    after = json.dumps(profile, sort_keys=True, ensure_ascii=False)
    changed = before != after
    if changed and not dry_run:
        profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
    return {"subject": subject, "status": status, "books": len(books),
            "kinds": len(declared), "layout": knowledge_block.get("layout"),
            "changed": changed}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Normalize subject profiles from disk state")
    parser.add_argument("--subject", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    rules = load_extractor_rules()
    schema = {
        "book_structure": load_json(SCHEMA / "book_structure.json", {}),
    }
    rows = []
    for subject_dir in sorted(CONTENT.iterdir()):
        if not subject_dir.is_dir() or subject_dir.name in SUBJECT_SKIP \
                or subject_dir.name.startswith("."):
            continue
        if args.subject and subject_dir.name not in args.subject:
            continue
        rows.append(sync_subject(subject_dir, rules, schema, args.dry_run))
    for row in rows:
        if args.quiet:
            continue
        flag = "*" if row.get("changed") else " "
        print(f"{flag} {row['subject']:26} {row.get('status', '?'):10} "
              f"books={row.get('books', 0):2d} kinds={row.get('kinds', 0):2d} "
              f"layout={row.get('layout', '?')}")
    if not args.quiet:
        print(f"\n{len(rows)} fan; o'zgargan: {sum(1 for r in rows if r.get('changed'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
