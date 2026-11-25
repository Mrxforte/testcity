"""Regenerate subject README.md from what is actually on disk.

Every subject gets the same shape, filled with real numbers: books (year, pages,
chunks, coverage, ready), fact kinds, knowledge counts, blocked books and the
commands that rebuild the layer.

Usage (from testcity/):
  python content/tools/sync_readmes.py                 # every subject
  python content/tools/sync_readmes.py --subject huquq
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
CONTENT = TOOLS.parent
SUBJECT_SKIP = {"tools", "certificates", "schema", "library"}
# Hand-written READMEs (no marker) are kept unless --all is passed.
GENERATED_MARKER = "<!-- generated: content/tools/sync_readmes.py -->"

FAMILY_LABEL = {
    "science": "tabiiy fan (qonun, jarayon, kattalik, tajriba)",
    "humanities": "gumanitar fan (voqea, shaxs, sana, qoida, tushuncha)",
    "arts": "amaliy-san'at fan (asbob, material, usul, xavfsizlik)",
    "economics": "iqtisodiy fan (ko'rsatkich, qonun, jarayon)",
    "language": "til fan (lug'at, grammatika, matn, mashq)",
    "problem": "hisoblash fan (formula, masala, teorema, birlik)",
}


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def count_jsonl(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def book_rows(subject_dir: Path) -> list[dict]:
    rows = []
    for book in sorted(p for p in (subject_dir / "books").iterdir() if p.is_dir()):
        manifest = load_json(book / "structure" / "structure.json", {})
        coverage = manifest.get("coverage") or {}
        training = manifest.get("training") or {}
        edition = manifest.get("edition") or {}
        rows.append({
            "book": book.name,
            "year": edition.get("year") or "-",
            "pages": (manifest.get("source") or {}).get("pages", "-"),
            "chunks": (manifest.get("chunks") or {}).get("count", 0),
            "coverage": coverage.get("page_coverage", 0),
            "text_coverage": coverage.get("text_page_coverage", coverage.get("page_coverage", 0)),
            "section_coverage": coverage.get("section_coverage", 0),
            "kinds": ((manifest.get("layers") or {}).get("facts") or {}).get("kinds_total", 0),
            "records": ((manifest.get("layers") or {}).get("facts") or {}).get("records", 0),
            "ready": bool(training.get("ready")),
            "blocked": training.get("blocked", ""),
            "blocked_note": training.get("note", ""),
        })
    return rows


def kinds_table(subject_dir: Path) -> list[tuple[str, int, str]]:
    totals: Counter = Counter()
    fields: dict[str, set[str]] = {}
    for path in sorted((subject_dir / "books").glob("*/facts/*.json")):
        if path.name == "index.json":
            continue
        data = load_json(path, {})
        items = data.get("items")
        if isinstance(items, list):
            for item in items:
                if not isinstance(item, dict):
                    continue
                kind = str(item.get("kind", path.stem))
                totals[kind] += 1
                fields.setdefault(kind, set()).update(
                    key for key, value in item.items()
                    if key not in ("kind", "page", "evidence", "book", "grade")
                    and value not in (None, "", [])
                )
        elif isinstance(data.get("topics"), list):
            for topic in data["topics"]:
                for item in topic.get("items") or []:
                    if isinstance(item, dict):
                        kind = str(item.get("kind", path.stem))
                        totals[kind] += 1
                        fields.setdefault(kind, set()).update(
                            key for key, value in item.items()
                            if key not in ("kind", "page", "evidence", "book", "grade")
                            and value not in (None, "", [])
                        )
    return [(kind, count, ", ".join(sorted(fields.get(kind, []))))
            for kind, count in sorted(totals.items(), key=lambda kv: -kv[1])]


def render(subject_dir: Path) -> str:
    profile = load_json(subject_dir / "PROFILE.json", {})
    subject = subject_dir.name
    name = profile.get("name") or subject
    archetype = profile.get("archetype", "")
    family = profile.get("family") or ""
    knowledge = profile.get("knowledge") or {}
    rows = book_rows(subject_dir)
    blocked = [row["book"] for row in rows if row["blocked"]]
    kinds = kinds_table(subject_dir)
    knowledge_counts = {
        "entities": count_jsonl(subject_dir / "knowledge" / "entities.jsonl"),
        "relations": count_jsonl(subject_dir / "knowledge" / "relations.jsonl"),
        "seeds": count_jsonl(subject_dir / "knowledge" / "seeds.jsonl"),
    }
    templates = knowledge.get("seed_templates") or []
    total_pages = sum(row["pages"] for row in rows if isinstance(row["pages"], int))
    total_chunks = sum(row["chunks"] for row in rows)
    ready = sum(1 for row in rows if row["ready"])

    lines = [GENERATED_MARKER, f"# {name} — kontent", ""]
    lines.append(f"Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md)."
                 f" · Arxetip: `{archetype}`"
                 + (f" · oila: `{family}`" if family else "")
                 + (" · app katalogida" if profile.get("catalog", True)
                    else " · faqat kontent (app katalogida hali yo'q)"))
    if family in FAMILY_LABEL:
        lines.append("")
        lines.append(f"Fan turi: {FAMILY_LABEL[family]}.")
    lines += [
        "",
        f"**Holat:** `{profile.get('status')}` · **Kitoblar:** {len(rows)} "
        f"({ready} tayyor) · **Bet:** {total_pages} · **Chunk:** {total_chunks}",
        "",
        "```",
        f"content/{subject}/",
        "  books/<kitob>/",
        "    source/<Nomi>.txt         matn (<<<PAGE n>>>) + topics.json + metadata.json",
        "    facts/<kind>.json          {book, kind, count, items[]}",
        "    knowledge/*.jsonl          entities / relations / seeds / quiz_items + stats.json",
        "    structure/structure.json   arxetip, qamrov, chunk statistikasi (U10)",
        "    structure/chunks.jsonl     AI uchun bo'laklar",
        "  knowledge/*.jsonl            fan darajasidagi birlashma",
        "  structure/index.json         fan bo'yicha barcha kitoblar qamrovi",
        "```",
        "",
        "## Kitoblar",
        "",
        "| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | "
        "Fakt turi | Yozuv | Tayyor |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        flag = "⛔ " + row["blocked"] if row["blocked"] else ("✅" if row["ready"] else "—")
        lines.append(
            f"| `{row['book']}` | {row['year']} | {row['pages']} | {row['chunks']} | "
            f"{row['coverage']:.2f} | {row['text_coverage']:.2f} | "
            f"{row['section_coverage']:.2f} | {row['kinds']} | "
            f"{row['records']} | {flag} |")
    if not rows:
        lines.append("| — | — | — | — | — | — | — | — | — | — |")

    lines += ["", "## Fakt turlari", ""]
    if kinds:
        lines += ["| Tur | Jami | Maydonlar |", "|---|---|---|"]
        for kind, count, field_text in kinds:
            lines.append(f"| `{kind}` | {count} | {field_text or '—'} |")
    else:
        lines.append("Faktlar hali ajratilmagan (skan/OCR kutilmoqda).")

    lines += [
        "",
        "## Bilim grafi",
        "",
        f"- entities: {knowledge_counts['entities']}",
        f"- relations: {knowledge_counts['relations']}",
        f"- seeds: {knowledge_counts['seeds']}"
        + (f" ({', '.join(templates)})" if templates else ""),
        "",
    ]
    if profile.get("status") in ("facts", "planned"):
        lines.append("Bilim grafi hali qurilmagan: `build_knowledge_graph.py`.")
        lines.append("")
    if profile.get("knowledge", {}).get("layout") == "banks":
        lines.append("Savollar kitob banklari (`banks/manifest.json`) orqali beriladi.")
        lines.append("")

    if blocked:
        image_only = [row for row in rows if row["blocked"] == "image_only_workbook"]
        needs_ocr = [row for row in rows if row["blocked"] and row not in image_only]
        if needs_ocr:
            lines += [
                "## OCR kerak",
                "",
                "Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:",
                "",
            ]
            for row in needs_ocr:
                lines.append(f"- `{row['book']}` ({row['blocked']})")
            lines += ["", "Tiklash: `python content/tools/ocr_blocked_books.py "
                          f"--subject {subject} --install --dpi 150` (RULES.md 7.2).", ""]
        if image_only:
            lines += [
                "## Manba emas (o'qiladigan matn yo'q)",
                "",
                "Bu kitoblarda faqat rasm, raqam va mashq kataklari bor — OCR ham matn "
                "bermaydi, shuning uchun savol manbasi sifatida ishlatilmaydi:",
                "",
            ]
            for row in image_only:
                lines.append(f"- `{row['book']}`" + (f" — {row['blocked_note']}"
                                                     if row["blocked_note"] else ""))
            lines.append("")

    lines += [
        "## Buyruqlar",
        "",
        "```bash",
        f"python content/tools/sync_content.py --subject {subject}",
        f"python content/tools/build_knowledge_graph.py --subject {subject}",
        f"python content/tools/build_book_structure.py --subject {subject}",
        f"python content/tools/sync_profiles.py --subject {subject}",
        f"python content/tools/validate_structure.py --subject {subject}",
        "```",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate subject README.md files")
    parser.add_argument("--subject", action="append", default=[])
    parser.add_argument("--all", action="store_true",
                        help="also rewrite curated READMEs (default: only new/TODO ones)")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    written = 0
    for subject_dir in sorted(CONTENT.iterdir()):
        if not subject_dir.is_dir() or subject_dir.name in SUBJECT_SKIP \
                or subject_dir.name.startswith("."):
            continue
        if args.subject and subject_dir.name not in args.subject:
            continue
        if not (subject_dir / "PROFILE.json").exists():
            continue
        target = subject_dir / "README.md"
        profile = load_json(subject_dir / "PROFILE.json", {})
        if target.exists() and not args.all:
            body = target.read_text(encoding="utf-8", errors="replace")
            curated = (profile.get("catalog", True) and "TODO:" not in body
                       and GENERATED_MARKER not in body)
            if curated:
                continue  # hand-written README: keep it
        body = render(subject_dir)
        target.write_text(body, encoding="utf-8")
        written += 1
        if not args.quiet:
            print(f"  {subject_dir.name:26} {len(body):6d} belgi")
    if not args.quiet:
        print(f"{written} README yozildi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
