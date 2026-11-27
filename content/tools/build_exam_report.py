"""Render the mandatory exam research report from the registry data.

The report is generated, never hand-written: matrix rows come from
`content/exams/sources.json` + `patterns.json`, so the document cannot drift away
from the verified provenance.

    python content/tools/build_exam_report.py            # writes content/exams/research-report.md
    python content/tools/build_exam_report.py --stdout   # print only
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import exam_registry  # noqa: E402
from contentlib import paths  # noqa: E402

REPORT = paths.CONTENT / "exams" / "research-report.md"

HEADER = """# Imtihon tadqiqoti — manbalar matritsasi va savol naqshlari

> Bu fayl `python content/tools/build_exam_report.py` bilan **avtomatik** yig'iladi.
> Manbalar: `content/exams/sources.json`, naqshlar: `content/exams/patterns.json`.
> Har qanday o'zgarish avval JSON'ga, keyin shu hisobotga tushadi.

- Hisobot sanasi: {today}
- Tekshirilgan manbalar: **{sources}**
- Registrdagi naqshlar: **{patterns}** (rasmiy spetsifikatsiya: {official}, uchinchi tomon asosida: {inferred})

"""

MATRIX_HEAD = """## 1. Manbalar matritsasi (imtihon profili bo'yicha)

| Imtihon | Versiya | Rasmiy manba | Mustaqil manba 1 | Mustaqil manba 2 | Naqshlar | Rasmiy / xulosa | Konflikt | Ishonch |
|---|---|---|---|---|---|---|---|---|
"""

PATTERN_HEAD = """
## 2. Savol naqshlari (QuestionPatternRegistry)

| ID | Imtihon | Fan | Sinf/daraja | Kompetensiya | Fikrlash strategiyasi | Tasdiqlash | Manbalar | Turi |
|---|---|---|---|---|---|---|---|---|
"""

GAPS_HEAD = """
## 3. Cheklovlar va tasdiqlanmagan qismlar

"""

RULES = """
## 4. Qoidalar (buzilmasligi kerak)

1. **Rasmiy manba ustuvor** — format, ball, savol soni va reglament bo'yicha
   ziddiyat bo'lsa, rasmiy hujjat tanlanadi; uchinchi tomon sayti dalil bo'lmaydi.
2. **Uch manba** — har profil uchun kamida 3 mustaqil manba; kam bo'lsa shu yerda
   cheklov sifatida yoziladi (o'ylab topilgan manba qo'shilmaydi).
3. **Rasmiy vs xulosa** — `official_spec` faqat rasmiy manbaga tayanadi;
   uchinchi tomondan olingan naqsh `inferred` deb belgilanadi.
4. **Mualliflik** — TestCity savollari hech qachon "rasmiy imtihon savoli" deb
   atalmaydi; yopiq/kontent himoyalangan banklar ko'chirilmaydi.
5. **Darslik ustuvor** — maktab mavzusi savollari `content/<fan>` dalillaridan
   quriladi; imtihon tadqiqoti faqat **generatsiya strategiyasini** beradi.
"""


def _short(urls: list[str], limit: int = 2) -> str:
    picked = urls[:limit]
    return "<br>".join(picked) if picked else "—"


def render(sources, patterns, today: str | None = None) -> str:
    rows = exam_registry.matrix(sources, patterns)
    gaps = exam_registry.gaps(sources, patterns)
    official = sum(1 for pattern in patterns if pattern.classification == "official_spec")
    inferred = len(patterns) - official
    parts = [HEADER.format(today=today or date.today().isoformat(), sources=len(sources),
                           patterns=len(patterns), official=official, inferred=inferred)]
    parts.append(MATRIX_HEAD.rstrip("\n"))
    for row in rows:
        confidence = sorted(set(row["confidence"]))
        parts.append(
            f"| {row['exam']} | {row['exam_version'] or '—'} | {_short(row['official'], 1)} | "
            f"{_short(row['independent'], 1)} | {_short(row['independent'][1:] or [], 1)} | "
            f"{row['patterns']} | {row['official_patterns']} / {row['inferred_patterns']} | "
            f"{row['conflicts'] or '—'} | {', '.join(confidence) or '—'} |")
    parts.append(PATTERN_HEAD.strip("\n"))
    by_id = {source.id: source for source in sources}
    for pattern in patterns:
        urls = "<br>".join(by_id[ref].url for ref in pattern.sources if ref in by_id)
        parts.append(
            f"| `{pattern.id}` | {pattern.exam} | {pattern.subject} | "
            f"{'/'.join(str(grade) for grade in pattern.grades) or ', '.join(pattern.levels) or '—'} | "
            f"{pattern.competency or '—'} | {pattern.reasoning_strategy or '—'} | "
            f"{pattern.validation or '—'} | {urls} | {pattern.classification} |")
    parts.append(GAPS_HEAD.strip("\n"))
    if gaps:
        parts.extend(f"- {message}" for message in gaps)
    else:
        parts.append("- Cheklov qayd etilmadi.")
    parts.append(RULES.strip("\n"))
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render the exam research report")
    parser.add_argument("--stdout", action="store_true", help="faqat chop etish")
    parser.add_argument("--out", default=str(REPORT))
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    sources = exam_registry.load_sources()
    patterns = exam_registry.load_patterns()
    exam_registry.validate(sources, patterns)
    report = render(sources, patterns)
    if args.stdout:
        print(report)
        return 0
    Path(args.out).write_text(report, encoding="utf-8")
    print(f"yozildi: {args.out} ({len(patterns)} naqsh, {len(sources)} manba)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
