"""Refresh every derived layer of `content/` in one go, then validate.

Order matters: knowledge graphs read `facts/`, book structures read both, profiles
and READMEs read the manifests. Run it after `sync_content.py` or
`ocr_blocked_books.py` changed any book.

The stage list below is the extension point: to change the pipeline, add, remove
or reorder a `SubjectStep`/`BatchStep` — nothing else in this file changes.

Usage (from testcity/):
  python content/tools/sync_all.py                 # graphs -> structures -> profiles -> readmes
  python content/tools/sync_all.py --facts         # also re-extract facts per book
  python content/tools/sync_all.py --subject huquq
  python content/tools/sync_all.py --skip-validate
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import jsonio, loader, paths, pipeline  # noqa: E402

CONTENT = paths.CONTENT
# `sync_content` owns the subject -> extractor mapping; ask it, do not copy it.
SYNC_CONTENT = "sync_content"


def subjects(only: list[str] | None = None) -> list[str]:
    """Subject codes under `content/`, registry folders excluded."""
    return paths.subject_codes(CONTENT, only=only or ())


def refresh_facts(subject: str, options: dict) -> list[str]:
    """Re-run the right extractor for every book of one subject (source untouched)."""
    sync = loader.load_tool(SYNC_CONTENT)
    failures: list[str] = []
    extractor = sync.SPECIALIZED_EXTRACTORS.get(subject)
    if extractor is None and subject not in sync.FACTS.SUBJECT_RULES:
        return failures  # tarix: banklar alohida yig'iladi
    for book in paths.book_dirs(CONTENT / subject):
        if not paths.source_files(book):
            continue
        manifest = jsonio.load_json(book / "structure" / "structure.json", {})
        training = (manifest.get("training") or {}) if isinstance(manifest, dict) else {}
        if training.get("blocked"):
            continue  # OCR/image-only books: nothing to extract yet
        code = (sync.run_specialized(subject, book.name) if extractor
                else sync.run_facts(subject, book.name))
        if code != 0:
            failures.append(f"facts {subject}/{book.name}")
    return failures


def build_graph(subject: str, options: dict) -> list[str]:
    code = loader.call_tool("build_knowledge_graph", ["--subject", subject, "--quiet"])
    return [] if code == 0 else [f"graph {subject}"]


def build_structure(subject: str, options: dict) -> list[str]:
    code = loader.call_tool("build_book_structure", ["--subject", subject, "--quiet"])
    return [] if code == 0 else [f"structure {subject}"]


def write_profiles(subject_list, options: dict) -> list[str]:
    argv = ["--quiet"]
    for subject in subject_list if options.get("subject_filter") else []:
        argv += ["--subject", subject]
    code = loader.call_tool("sync_profiles", argv)
    return [] if code == 0 else ["sync_profiles"]


def sync_readmes(subject_list, options: dict) -> list[str]:
    code = loader.call_tool("sync_readmes", ["--quiet"])
    return [] if code == 0 else ["sync_readmes"]


def validate(subject_list, options: dict) -> list[str]:
    code = loader.call_tool("validate_structure", [])
    return [] if code == 0 else ["validate"]


def build_steps(with_facts: bool, with_validate: bool) -> list:
    steps = []
    if with_facts:
        steps.append(pipeline.SubjectStep("facts", "faktlar", refresh_facts))
    steps += [
        pipeline.SubjectStep("graph", "bilim grafi", build_graph),
        pipeline.SubjectStep("structure", "kitob strukturalari", build_structure),
        pipeline.BatchStep("profiles", "profillar", write_profiles),
        pipeline.BatchStep("readmes", "README", sync_readmes),
    ]
    if with_validate:
        steps.append(pipeline.BatchStep("validate", "tekshiruv", validate))
    return steps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild every derived content layer")
    parser.add_argument("--subject", action="append", default=[])
    parser.add_argument("--facts", action="store_true",
                        help="also re-run the extractor for every book (source/ untouched)")
    parser.add_argument("--skip-validate", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    names = subjects(args.subject)
    options = {"subject_filter": bool(args.subject)}
    report = pipeline.run_steps(build_steps(args.facts, not args.skip_validate), names,
                                options, reporter=(lambda line: None) if args.quiet else print)

    print(f"\nfan={len(names)} xato={len(report.failures)}")
    for failure in report.failures:
        print(f"  XATO {failure}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
