"""Ingest real exam papers and turn them into metadata-tagged specs.

Why: a generated bank must follow the shape of the real paper (sections, grades,
directions), not the shape of whatever the builder happened to implement.

Pipeline:

1. `read_exam(...)`      — `.json` transcription, text-layer `.pdf`, `.docx`, or `.txt`;
                          a scanned PDF/DOCX without a text layer is reported, not guessed.
2. `validate(exam)`      — every question needs id, topic, direction, question, options.
3. `analyse(exam)`       — counts per topic/direction, answer coverage, image needs.
4. `derive_specs(exam)`  — one spec per (topic, subtopic): the competency, the direction,
                          whether an image is required, and the algorithm that implements it.
5. writes `analysis.json` and `specs.json` next to the source file.

Usage:
    python content/tools/exam_ingest.py content/exams/fizika-2019-06-30
    python content/tools/exam_ingest.py --input path/to/exam.pdf --out content/exams/new-exam
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from contentlib import jsonio  # noqa: E402

DIRECTIONS = ("CALCULATION", "CONCEPT", "FORMULA_SELECT", "COMPARISON", "GRAPH",
              "DIAGRAM", "MULTI_SELECT")
NEEDS_IMAGE = frozenset({"GRAPH", "DIAGRAM"})
REQUIRED = ("id", "topic", "direction", "question", "options")


def read_text_file(path: Path) -> tuple[str, str]:
    """(text, kind). Raises for a scan without a text layer instead of inventing one."""
    suffix = path.suffix.lower()
    if suffix == ".json":
        return "", "json"
    if suffix == ".pdf":
        import fitz

        with fitz.open(path) as doc:
            text = "\n".join(page.get_text() for page in doc)
        if len(text.strip()) < 200:
            raise ValueError(f"{path.name}: matn qatlami yo'q (skanerlangan) — OCR kerak")
        return text, "pdf-text"
    if suffix == ".docx":
        import docx

        document = docx.Document(str(path))
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        if len(text.strip()) < 200:
            raise ValueError(f"{path.name}: matn qatlami yo'q (rasmli docx) — OCR kerak")
        return text, "docx-text"
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace"), "text"
    raise ValueError(f"{path.name}: qo'llab-quvvatlanmaydigan format")


def validate(exam: dict) -> list[str]:
    problems: list[str] = []
    questions = exam.get("questions") or []
    if not questions:
        problems.append("savollar yo'q")
    for index, row in enumerate(questions, start=1):
        missing = [field for field in REQUIRED if not row.get(field)]
        if missing:
            problems.append(f"{index}-savol: {', '.join(missing)} yo'q")
        if row.get("direction") not in DIRECTIONS:
            problems.append(f"{index}-savol: noma'lum yo'nalish {row.get('direction')!r}")
        if len(row.get("options") or []) not in (4, 5):
            problems.append(f"{index}-savol: variant soni {len(row.get('options') or [])}")
    return problems


def analyse(exam: dict) -> dict:
    questions = exam.get("questions") or []
    topics = Counter(row["topic"] for row in questions)
    directions = Counter(row["direction"] for row in questions)
    answered = sum(1 for row in questions if row.get("answer"))
    image = sum(1 for row in questions if row["direction"] in NEEDS_IMAGE)
    return {
        "exam": exam.get("exam"),
        "subject": exam.get("subject"),
        "questions": len(questions),
        "topics": dict(sorted(topics.items(), key=lambda item: -item[1])),
        "directions": dict(sorted(directions.items(), key=lambda item: -item[1])),
        "answer_coverage": answered,
        "needs_image": image,
        "grade_band": exam.get("grade_band"),
    }


def derive_specs(exam: dict) -> list[dict]:
    implemented = exam.get("implemented") or {}
    specs: dict[str, dict] = {}
    for row in exam.get("questions") or []:
        key = f"{row['topic']}.{row.get('subtopic') or row['topic']}"
        spec = specs.setdefault(key, {
            "key": key,
            "subject": exam.get("subject"),
            "grade": exam.get("grade_band"),
            "topic": row["topic"],
            "subtopic": row.get("subtopic") or "",
            "directions": [],
            "requires_image": False,
            "exam_questions": [],
            "implemented_as": implemented.get(row.get("subtopic") or "", ""),
        })
        if row["direction"] not in spec["directions"]:
            spec["directions"].append(row["direction"])
        spec["requires_image"] = spec["requires_image"] or row["direction"] in NEEDS_IMAGE
        spec["exam_questions"].append(row["id"])
    return [specs[key] for key in sorted(specs)]


def run(source: Path, out_dir: Path | None = None) -> dict:
    exam_path = source / "questions.json" if source.is_dir() else source
    if exam_path.suffix.lower() != ".json":
        text, kind = read_text_file(exam_path)
        raise ValueError(f"{exam_path.name}: {kind} matni topildi, lekin savollarni "
                         f"ajratish qo'lda tasdiqlashni talab qiladi")
    exam = jsonio.load_json(exam_path, {})
    problems = validate(exam)
    if problems:
        raise ValueError("; ".join(problems[:6]))
    mapping = exam_path.with_name("implemented.json")
    if mapping.exists():
        exam["implemented"] = jsonio.load_json(mapping, {})
    analysis = analyse(exam)
    specs = derive_specs(exam)
    analysis["specs"] = len(specs)
    analysis["specs_implemented"] = sum(1 for spec in specs if spec["implemented_as"])
    target = out_dir or exam_path.parent
    jsonio.write_json(target / "analysis.json", analysis)
    jsonio.write_json(target / "specs.json", {"exam": exam.get("exam"), "specs": specs})
    return {"analysis": analysis, "specs": specs}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="", help="exam folder or questions.json")
    parser.add_argument("--input", default="", help="file to read (pdf/docx/json)")
    parser.add_argument("--out", default="", help="output folder")
    args = parser.parse_args(argv)
    source = Path(args.input or args.source)
    if not source.exists():
        parser.error(f"topilmadi: {source}")
    result = run(source, Path(args.out) if args.out else None)
    analysis = result["analysis"]
    print(json.dumps(analysis, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
