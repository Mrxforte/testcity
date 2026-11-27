"""OCR the books whose text layer is unusable and put them back into the pipeline.

`build_book_structure.py` marks a book `training.blocked=no_text_layer` when the
PDF keeps only a watermark line on every page, and `glyph_cipher` when the font
has no ToUnicode map. Those books can only be recovered with OCR: this tool runs
`ocr_pdf_book.py` (RapidOCR, no external binaries), cleans the output, makes it the
book's source text and rebuilds facts -> knowledge -> structure for that book.

Usage (from testcity/):
  python content/tools/ocr_blocked_books.py --list
  python content/tools/ocr_blocked_books.py --all
  python content/tools/ocr_blocked_books.py --all --install      # OCR + pipeline
  python content/tools/ocr_blocked_books.py --subject ingliz-tili --install
  python content/tools/ocr_blocked_books.py --all --install --no-rebuild
  python content/tools/ocr_blocked_books.py --all --install --idle-timeout 0
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONTENT = TOOLS.parent
INVENTORY = CONTENT / "library" / "books.json"
PAGE_MARK = re.compile(r"(?m)^<<<PAGE (\d+)>>>[ \t]*$")
OCR_TOOL = TOOLS / "ocr_pdf_book.py"
CLEAN_TOOL = TOOLS / "clean_ocr.py"


def app_catalog_subjects() -> set[str]:
    """Subjects the app catalog uses (`catalog: true` in PROFILE.json)."""
    names = set()
    for profile_path in CONTENT.glob("*/PROFILE.json"):
        if load_json(profile_path, {}).get("catalog"):
            names.add(profile_path.parent.name)
    return names


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def inventory_pdfs() -> dict[tuple[str, str], dict]:
    data = load_json(INVENTORY, {})
    found = {}
    for item in data.get("items") or []:
        found[(item.get("subject"), item.get("title"))] = item
    return found


# Books that carry no readable text at all: OCR is pointless, keep the manifest.
IMAGE_ONLY_REASON = "image_only_workbook"


def blocked_books(subject: str = "", include_image_only: bool = False) -> list[dict]:
    result = []
    for subject_dir in sorted(p for p in CONTENT.iterdir() if p.is_dir()):
        if subject and subject_dir.name != subject:
            continue
        books_dir = subject_dir / "books"
        if not books_dir.is_dir():
            continue
        for book_dir in sorted(p for p in books_dir.iterdir() if p.is_dir()):
            manifest = book_dir / "structure" / "structure.json"
            data = load_json(manifest, {})
            training = (data.get("training") or {}) if isinstance(data, dict) else {}
            reason = training.get("blocked")
            if not reason:
                continue
            if reason == IMAGE_ONLY_REASON and not include_image_only:
                continue
            metadata = load_json(book_dir / "source" / "metadata.json", {})
            result.append({
                "subject": subject_dir.name,
                "book": book_dir.name,
                "reason": reason,
                "pages": (data.get("source") or {}).get("pages"),
                "pdf": metadata.get("file"),
                "dir": book_dir,
            })
    return result


def pdf_path(item: dict, pdfs: dict[tuple[str, str], dict]) -> Path | None:
    rel = item.get("pdf") or (pdfs.get((item["subject"], item["book"])) or {}).get("rel_file")
    if not rel:
        return None
    candidate = Path(rel)
    if candidate.is_absolute() and candidate.exists():
        return candidate
    root = (load_json(INVENTORY, {}) or {}).get("root") or ""
    for base in (Path(root), Path(root).parent):
        path = base / rel
        if path.exists():
            return path
    return None


def ocr_target(book_dir: Path) -> Path:
    plain = sorted(p for p in (book_dir / "source").glob("*.txt")
                   if not p.name.endswith((".raw.txt", ".ocr.txt", ".clean.txt")))
    stem = plain[0].stem if plain else book_dir.name
    return book_dir / "source" / f"{stem}.ocr.txt"


def dedupe_pages(path: Path) -> int:
    """Keep the first copy of every page (an interrupted run can append again)."""
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8", errors="replace")
    marks = list(PAGE_MARK.finditer(text))
    if not marks:
        return 0
    head = text[: marks[0].start()]
    pages: dict[int, str] = {}
    for index, mark in enumerate(marks):
        stop = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        number = int(mark.group(1))
        pages.setdefault(number, text[mark.start():stop])
    if len(pages) == len(marks):
        return 0
    path.write_text(head + "".join(pages[number] for number in sorted(pages)),
                    encoding="utf-8")
    return len(pages)


def count_pages(path: Path) -> int:
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8", errors="replace")
    return text.count("<<<PAGE ")


def run(argv: list[str], log) -> int:
    process = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                             errors="replace")
    if process.returncode != 0:
        log.write((process.stdout or "")[-2000:] + "\n" + (process.stderr or "")[-2000:] + "\n")
        log.flush()
    return process.returncode


def ocr_book(item: dict, pdf: Path, log, dpi: int, pages: str = "") -> int:
    target = ocr_target(item["dir"])
    total = item.get("pages") or 0
    done = count_pages(target)
    if total and done >= total:
        print(f"  {item['subject']}/{item['book']}: OCR already complete ({done} pages)",
              flush=True)
        return 0
    print(f"  {item['subject']}/{item['book']}: OCR {done}/{total} -> {target.name}", flush=True)
    argv = [sys.executable, str(OCR_TOOL), "--pdf", str(pdf), "--out", str(target),
            "--dpi", str(dpi), "--resume"]
    if pages:
        argv += ["--pages", pages]
    return run(argv, log)


def install_ocr(item: dict, log) -> bool:
    """Make the cleaned OCR text the book's source, keeping the old one as `.raw.txt`."""
    book_dir = item["dir"]
    ocr_path = ocr_target(book_dir)
    if not ocr_path.exists() or count_pages(ocr_path) == 0:
        print(f"  {item['subject']}/{item['book']}: OCR matni yo'q")
        return False
    if dedupe_pages(ocr_path):
        print(f"  {item['subject']}/{item['book']}: takrorlangan betlar tozalandi")
    plain = sorted(p for p in (book_dir / "source").glob("*.txt")
                   if not p.name.endswith((".raw.txt", ".ocr.txt", ".clean.txt")))
    stem = plain[0].stem if plain else book_dir.name
    clean_path = book_dir / "source" / f"{stem}.clean.txt"
    code = run([sys.executable, str(CLEAN_TOOL), "--in", str(ocr_path),
                "--out", str(clean_path)], log)
    if code != 0 or not clean_path.exists():
        print(f"  {item['subject']}/{item['book']}: clean_ocr xato ({code})")
        return False
    if plain:
        raw = book_dir / "source" / f"{stem}.raw.txt"
        if not raw.exists():
            plain[0].rename(raw)
        else:
            plain[0].unlink()
    installed = book_dir / "source" / f"{stem}.txt"
    installed.write_text(clean_path.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"  {item['subject']}/{item['book']}: OCR matni manba qilib qo'yildi"
          f" ({count_pages(installed)} bet)")
    return True


def rebuild(item: dict) -> bool:
    sys.path.insert(0, str(TOOLS))
    import sync_content as SYNC  # noqa: PLC0415 — heavy imports, only for rebuild

    code = SYNC.run_facts(item["subject"], item["book"])
    if code != 0 and item["subject"] in SYNC.SPECIALIZED_EXTRACTORS:
        # ona-tili / kimyo / fizika / ... have their own extractor tools
        code = SYNC.run_specialized(item["subject"], item["book"])
    if code != 0:
        print(f"  {item['subject']}/{item['book']}: faktlar xato ({code})")
        return False
    code = SYNC.STRUCTURE.main(["--subject", item["subject"], "--book", item["book"],
                                "--quiet"])
    if code != 0:
        print(f"  {item['subject']}/{item['book']}: struktura xato ({code})")
        return False
    return True


def rebuild_graph(subject: str, log) -> int:
    """Book-level knowledge (entities/relations/seeds) for a repaired subject."""
    code = run([sys.executable, str(TOOLS / "build_knowledge_graph.py"),
                "--subject", subject, "--quiet"], log)
    if code != 0:
        print(f"  {subject}: bilim grafi xato ({code})")
    return code


def probe_book(item: dict, pdf: Path, log, dpi: int, pages: int) -> dict:
    """OCR a few body pages and decide whether a full OCR is worth it."""
    target = item["dir"] / "source" / ".probe.ocr.txt"
    total = item.get("pages") or 0
    first = min(9, max(1, total))
    last = min(total, first + pages - 1) if total else pages
    code = run([sys.executable, str(OCR_TOOL), "--pdf", str(pdf), "--out", str(target),
                "--dpi", str(dpi), "--pages", f"{first}-{last}"], log)
    stats = {"book": item["book"], "subject": item["subject"], "reason": item["reason"],
             "pages": total, "sampled": 0, "chars": 0, "verdict": "xato"}
    if code != 0 or not target.exists():
        return stats
    text = target.read_text(encoding="utf-8", errors="replace")
    bodies = [body for body in text.split("<<<PAGE ")[1:]]
    chars = [len(body.split(">>>", 1)[-1].strip()) for body in bodies]
    target.unlink()
    stats["sampled"] = len(chars)
    stats["chars"] = round(sum(chars) / len(chars)) if chars else 0
    if stats["chars"] >= 200:
        stats["verdict"] = "yaroqli"
    elif stats["chars"] >= 80:
        stats["verdict"] = "o'rtacha"
    else:
        stats["verdict"] = "yaroqsiz"
    return stats


def order_jobs(jobs: list[tuple[dict, Path]]) -> list[tuple[dict, Path]]:
    """App-catalog subjects first, then the shortest books.

    Partial runs then deliver finished books instead of a pile of half-OCR-ed ones.
    """
    catalog = app_catalog_subjects()
    return sorted(jobs, key=lambda job: (job[0]["subject"] not in catalog,
                                         job[0].get("pages") or 0))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OCR scanned books back into the pipeline")
    parser.add_argument("--subject", action="append", default=[])
    parser.add_argument("--list", action="store_true", help="show blocked books, do nothing")
    parser.add_argument("--all", action="store_true", help="OCR every blocked book")
    parser.add_argument("--install", action="store_true",
                        help="cleaned OCR text becomes the source (otherwise OCR only)")
    parser.add_argument("--no-rebuild", action="store_true",
                        help="with --install: do not re-run facts/structure")
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--workers", type=int, default=1,
                        help="parallel OCR processes (one per book)")
    parser.add_argument("--include-image-only", action="store_true",
                        help="also try books marked image_only_workbook")
    parser.add_argument("--skip", action="append", default=[], metavar="FAN/KITOB",
                        help="leave these books alone (e.g. image-only workbooks)")
    parser.add_argument("--probe", type=int, default=0, metavar="N",
                        help="OCR N body pages per book and report if a full OCR is worth it")
    parser.add_argument("--limit", type=int, default=0, help="stop after N books")
    parser.add_argument("--pages", default="", help="page range per book, e.g. 5-40")
    parser.add_argument("--log", default="ocr_blocked.log")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    pdfs = inventory_pdfs()
    subjects = args.subject
    items = []
    for subject in (subjects or [""]):
        items.extend(blocked_books(subject, include_image_only=args.include_image_only))

    if args.list:
        for item in items:
            pdf = pdf_path(item, pdfs)
            state = "ocr bor" if count_pages(ocr_target(item["dir"])) else "—"
            print(f"{item['subject']:22s} {item['book']:34s} {item['reason']:14s} "
                  f"pages={item['pages'] or 0:4d} {state:8s} {pdf if pdf else 'PDF YO`Q'}")
        print(f"\n{len(items)} bloklangan kitob")
        return 0

    if not args.all and not subjects:
        parser.error("--list, --all yoki --subject kerak")

    jobs = []
    skipped = 0
    skip = {name.replace("\\", "/") for name in args.skip}
    for item in items:
        if f"{item['subject']}/{item['book']}" in skip:
            print(f"{item['subject']}/{item['book']}: --skip bilan o'tkazildi")
            skipped += 1
            continue
        pdf = pdf_path(item, pdfs)
        if pdf is None or not pdf.exists():
            print(f"{item['subject']}/{item['book']}: PDF topilmadi")
            skipped += 1
            continue
        jobs.append((item, pdf))
    if args.limit:
        jobs = jobs[: args.limit]

    log = Path(args.log).open("a", encoding="utf-8")
    failures: list[str] = []
    install_lock = threading.Lock()
    jobs = order_jobs(jobs)

    if args.probe:
        def probe_job(job: tuple[dict, Path]) -> dict:
            item, pdf = job
            stats = probe_book(item, pdf, log, args.dpi, args.probe)
            print(f"  {stats['verdict']:9s} {stats['chars']:4d} belgi/bet  "
                  f"{stats['subject']}/{stats['book']}", flush=True)
            return stats

        if args.workers > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                results = list(pool.map(probe_job, jobs))
        else:
            results = [probe_job(job) for job in jobs]
        log.close()
        results.sort(key=lambda row: row["chars"], reverse=True)
        print(f"\nprobe: {len(results)} kitob")
        for row in results:
            print(f"{row['verdict']:9s} {row['chars']:4d} belgi/bet  {row['subject']:20s} "
                  f"{row['book']:34s} {row['reason']}")
        return 0

    def ocr_job(job: tuple[dict, Path]) -> None:
        item, pdf = job
        started = time.time()
        code = ocr_book(item, pdf, log, args.dpi, args.pages)
        name = f"{item['subject']}/{item['book']}"
        if code != 0:
            failures.append(name)
            print(f"  XATO {int(time.time() - started)}s {name}", flush=True)
            return
        print(f"  OCR OK {int(time.time() - started)}s {name}", flush=True)
        if not args.install:
            return
        # install/rebuild write shared index files: one book at a time
        with install_lock:
            if not install_ocr(item, log) or (not args.no_rebuild and not rebuild(item)):
                failures.append(name)
                print(f"  XATO quvurga qaytarishda {name}", flush=True)

    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(ocr_job, jobs))
    else:
        for job in jobs:
            ocr_job(job)

    done = len(jobs) - len(failures) if args.install else len(jobs) - len(failures)

    log.close()
    if args.install and not args.no_rebuild:
        repaired = sorted({item["subject"] for item, _pdf in jobs
                           if f"{item['subject']}/{item['book']}" not in failures})
        for subject in repaired:
            if rebuild_graph(subject, log) == 0:
                run([sys.executable, str(TOOLS / "build_book_structure.py"),
                     "--subject", subject, "--quiet"], log)

    print(f"\nocr={len(jobs)} tayyor={done} xato={len(failures)} "
          f"o'tkazildi={skipped} (log: {args.log})")
    for name in failures:
        print(f"  XATO {name}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
