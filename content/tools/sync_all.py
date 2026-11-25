"""Refresh every derived layer of `content/` in one go, then validate.

Order matters: knowledge graphs read `facts/`, book structures read both, profiles
and READMEs read the manifests. Run it after `sync_content.py` / `ocr_blocked_books.py`
changed any book.

Usage (from testcity/):
  python content/tools/sync_all.py                 # graphs -> structures -> profiles -> readmes
  python content/tools/sync_all.py --subject huquq
  python content/tools/sync_all.py --skip-validate
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONTENT = TOOLS.parent
SUBJECT_SKIP = {"tools", "certificates", "schema", "library", "nul"}


def subjects(only: list[str]) -> list[str]:
    names = [path.name for path in sorted(CONTENT.iterdir())
             if path.is_dir() and (path / "PROFILE.json").exists()
             and path.name not in SUBJECT_SKIP]
    if only:
        names = [name for name in names if name in only]
    return names


def refresh_facts(names: list[str]) -> list[str]:
    """Re-run the right extractor for every book, without touching `source/`."""
    sys.path.insert(0, str(TOOLS))
    import sync_content as SYNC  # noqa: PLC0415 ? only needed for --facts

    failures = []
    for name in names:
        books_dir = CONTENT / name / "books"
        if not books_dir.is_dir():
            continue
        for book in sorted(path for path in books_dir.iterdir() if path.is_dir()):
            if not any((book / "source").glob("*.txt")):
                continue
            manifest = book / "structure" / "structure.json"
            if manifest.exists():
                try:
                    blocked = (json.loads(manifest.read_text(encoding="utf-8"))
                               .get("training") or {}).get("blocked")
                except (json.JSONDecodeError, OSError):
                    blocked = None
                if blocked:
                    continue  # OCR/image-only books: nothing to extract yet
            if name in SYNC.SPECIALIZED_EXTRACTORS:
                code = SYNC.run_specialized(name, book.name)
            elif name in SYNC.FACTS.SUBJECT_RULES:
                code = SYNC.run_facts(name, book.name)
            else:
                continue
            if code != 0:
                failures.append(f"facts {name}/{book.name}")
    print(f"  faktlar: {len(names)} fan, xato={len(failures)}", flush=True)
    return failures


def run(argv: list[str], label: str) -> int:
    started = time.time()
    process = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                             errors="replace")
    elapsed = int(time.time() - started)
    state = "OK " if process.returncode == 0 else "XATO"
    print(f"  {state} {elapsed:4d}s {label}", flush=True)
    if process.returncode != 0:
        tail = ((process.stdout or "") + (process.stderr or "")).strip()[-400:]
        print(f"       {tail}", flush=True)
    return process.returncode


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
    failures: list[str] = []

    if args.facts:
        print(f"0/4 faktlar qayta ajratiladi ({len(names)} fan)", flush=True)
        for failure in refresh_facts(names):
            failures.append(failure)

    print(f"1/4 bilim grafi ({len(names)} fan)", flush=True)
    for name in names:
        code = run([sys.executable, str(TOOLS / "build_knowledge_graph.py"),
                    "--subject", name, "--quiet"], f"graph {name}")
        if code != 0:
            failures.append(f"graph {name}")

    print("2/4 kitob strukturalari", flush=True)
    for name in names:
        code = run([sys.executable, str(TOOLS / "build_book_structure.py"),
                    "--subject", name, "--quiet"], f"structure {name}")
        if code != 0:
            failures.append(f"structure {name}")

    print("3/4 profillar", flush=True)
    profile_argv = [sys.executable, str(TOOLS / "sync_profiles.py"), "--quiet"]
    for name in names:
        if args.subject:
            profile_argv += ["--subject", name]
    if run(profile_argv, "sync_profiles") != 0:
        failures.append("sync_profiles")

    print("4/4 README", flush=True)
    if run([sys.executable, str(TOOLS / "sync_readmes.py"), "--quiet"], "sync_readmes") != 0:
        failures.append("sync_readmes")

    status = 0
    if not args.skip_validate:
        print("tekshiruv", flush=True)
        status = run([sys.executable, str(TOOLS / "validate_structure.py")], "validate")
        if status != 0:
            failures.append("validate")

    print(f"\nxato={len(failures)}")
    for name in failures:
        print(f"  XATO {name}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
