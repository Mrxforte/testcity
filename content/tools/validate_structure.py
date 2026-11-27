"""Validate the content contract defined in `content/RULES.md`.

The contract makes every subject, direction and certificate explicit through a
`PROFILE.json`, so adding a new textbook or exam cannot silently break the
structure. Subject personalities live in `content/schema/*.json` (archetypes,
generators, certificate kinds), so a brand-new subject type never needs code
changes.

    python content/tools/validate_structure.py                 # report
    python content/tools/validate_structure.py --strict        # warnings fail too
    python content/tools/validate_structure.py --subject kimyo
    python content/tools/validate_structure.py --coverage      # katalog qamrovi
    python content/tools/validate_structure.py --write-profiles  # bootstrap profiles
    python content/tools/validate_structure.py --new-subject informatika --archetype problem_solving
    python content/tools/validate_structure.py --new-certificate dtm --family national --kind national_certificate

Exit code: 0 clean, 1 problems found.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = CONTENT / "schema"

sys.path.insert(0, str(Path(__file__).resolve().parent))

from contentlib import paths as content_paths  # noqa: E402

SUBJECT_SKIP = content_paths.SUBJECT_SKIP
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KIND_RE = re.compile(r"^[a-z][a-z0-9_]*$")
SUBJECT_CODE_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
DIRECTION_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
GATE_RE = re.compile(r"^(U(?:[1-9]|10)|R[1-6])$")

SUBJECT_STATUSES = ("planned", "facts", "graph", "questions", "active")
SUBJECT_CATEGORIES = ("exact", "natural", "humanities", "language")
FACT_LAYOUTS = ("kind_files", "chapter_files")
KNOWLEDGE_LAYOUTS = ("none", "graph", "banks")
CERT_STATUSES = ("planned", "active")
SCORE_MODES = ("sum", "overall_band")
SEED_FIELDS = (
    "id", "template", "question", "options", "answer", "answer_index",
    "explanation",
)
SUBJECT_PROFILE_KEYS = (
    "code", "name", "version", "updated", "status", "category", "catalog_subject",
    "archetype", "grades", "facts_layout", "books", "record_contract", "fact_kinds",
    "directions", "generators", "knowledge", "sources", "change_log",
)
CERT_PROFILE_KEYS = (
    "code", "name", "version", "updated", "status", "family", "kind", "subject",
    "sections", "score_mode", "total_score", "content", "gates", "change_log",
)
# Fallback used only when `content/schema/` is missing (standalone temp trees).
DEFAULT_POLICY = {
    "textbook": {"rule": "R1", "fact_fields": ["evidence", "page"],
                 "seed_fields": ["evidence", "page"], "min_chars": 12},
}


@dataclass(frozen=True)
class Problem:
    level: str  # "error" | "warn"
    where: str
    message: str
    gate: bool = False  # quality debt: blocks `status: active`

    def __str__(self) -> str:
        suffix = " [gate]" if self.gate else ""
        return f"{self.level.upper():5} {self.where}: {self.message}{suffix}"

    def promoted(self) -> "Problem":
        return Problem("error", self.where, self.message + " (status=active talab qiladi)", self.gate)


class Report:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.problems: list[Problem] = []

    def error(self, where: Path | str, message: str) -> None:
        self.problems.append(Problem("error", self._rel(where), message))

    def warn(self, where: Path | str, message: str) -> None:
        self.problems.append(Problem("warn", self._rel(where), message))

    def quality(self, where: Path | str, message: str) -> None:
        """Quality debt: allowed while building, forbidden once `status: active`."""
        self.problems.append(Problem("warn", self._rel(where), message, gate=True))

    def promote_gates(self, prefix: str) -> None:
        promoted = []
        for problem in self.problems:
            if problem.gate and problem.level == "warn" and problem.where.startswith(prefix):
                promoted.append(problem.promoted())
            else:
                promoted.append(problem)
        self.problems = promoted

    def _rel(self, where: Path | str) -> str:
        if isinstance(where, Path):
            try:
                return where.relative_to(self.root).as_posix()
            except ValueError:
                return where.as_posix()
        return where

    @property
    def errors(self) -> list[Problem]:
        return [p for p in self.problems if p.level == "error"]


def _filled(value: object) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict)):
        return bool(value)
    return value is not None


def _load_json(report: Report, path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.error(path, f"JSON buzilgan: {exc}")
    except OSError as exc:
        report.error(path, f"o'qib bo'lmadi: {exc}")
    return None


def subject_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return [
        p for p in sorted(root.iterdir())
        if p.is_dir() and p.name not in SUBJECT_SKIP and not p.name.startswith(".")
    ]


def subject_profile(root: Path, code: str) -> dict | None:
    path = root / code / "PROFILE.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    return data if isinstance(data, dict) else None


def load_schema(root: Path) -> dict:
    """Archetype / generator / certificate registries (RULES.md 3.4-3.6).

    Each registry is read from `<root>/schema/` when present and from the
    repository schema otherwise, so a data-only `--content` tree can override a
    single registry without copying the rest.
    """
    schema_dir = root / "schema"

    def read(name: str) -> dict:
        for base in (schema_dir, SCHEMA_DIR):
            path = base / name
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            if isinstance(data, dict):
                return data
        return {}

    archetypes = read("archetypes.json")
    generators = read("generators.json")
    certificates = read("certificate_kinds.json")
    book_structure = read("book_structure.json")
    return {
        "dir": schema_dir if schema_dir.is_dir() else SCHEMA_DIR,
        "policies": archetypes.get("evidence_policies") or DEFAULT_POLICY,
        "checks": archetypes.get("checks") or {},
        "archetypes": archetypes.get("archetypes") or {},
        "generators": generators.get("generators") or {},
        "cert_families": certificates.get("families") or {},
        "cert_kinds": certificates.get("kinds") or {},
        "book_structure": book_structure,
    }


def _deviation(profile: dict, code: str, value: str = "") -> dict | None:
    """Arxetip standartidan ataylab chetlashish (sababi bilan yozilgan bo'lsa)."""
    for entry in profile.get("deviations") or []:
        if not isinstance(entry, dict) or entry.get("code") != code:
            continue
        if value and entry.get("value") not in (None, "", value):
            continue
        if _filled(entry.get("reason")):
            return entry
    return None


def resolve_evidence_policy(profile: dict, schema: dict) -> tuple[str, dict]:
    """Profile override -> archetype default -> textbook (RULES.md 3.5)."""
    archetype = (schema.get("archetypes") or {}).get(profile.get("archetype") or "") or {}
    code = profile.get("evidence_policy") or archetype.get("evidence_policy") or "textbook"
    policies = schema.get("policies") or DEFAULT_POLICY
    return code, policies.get(code) or DEFAULT_POLICY["textbook"]


def catalog_subjects(repo: Path) -> dict[str, str]:
    """`application/seeds.py` dagi SUBJECT_DEFINITIONS (import qilmasdan, ast orqali)."""
    path = repo / "application" / "seeds.py"
    if not path.exists():
        return {}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "SUBJECT_DEFINITIONS" for t in node.targets):
            continue
        if not isinstance(node.value, (ast.List, ast.Tuple)):
            continue
        found: dict[str, str] = {}
        for element in node.value.elts:
            if isinstance(element, (ast.Tuple, ast.List)) and len(element.elts) >= 2:
                code, name = element.elts[0], element.elts[1]
                if isinstance(code, ast.Constant) and isinstance(name, ast.Constant):
                    found[str(code.value)] = str(name.value)
        return found
    return {}


# --------------------------------------------------------------------------- #
# subject profiles
# --------------------------------------------------------------------------- #
BLOCKED_NOTES = {
    "glyph_cipher": "manba matni glif kodlari (PDF shriftida ToUnicode yo'q), OCR kerak",
    "no_text_layer": "manba matni qatlami yo'q (skanerlangan kitob), OCR kerak",
    "image_only_workbook": "faqat rasm, raqam va mashq kataklari: o'qiladigan matn yo'q "
                           "(OCR ham bermaydi, 300 dpi da tekshirilgan)",
}


def blocked_note(reason: str) -> str:
    return BLOCKED_NOTES.get(reason, reason or "sabab ko'rsatilmagan") + " (RULES.md G1)"


def blocked_books(subj: Path) -> dict[str, str]:
    """{book: reason} for books whose structure manifest declares them blocked."""
    result: dict[str, str] = {}
    books_dir = subj / "books"
    if not books_dir.is_dir():
        return result
    for book_dir in books_dir.iterdir():
        manifest = book_dir / "structure" / "structure.json"
        if not book_dir.is_dir() or not manifest.exists():
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(data, dict) and (data.get("training") or {}).get("blocked"):
            result[book_dir.name] = str(data["training"]["blocked"])
    return result


def validate_subject(root: Path, subj: Path, report: Report, schema: dict | None = None) -> dict | None:
    schema = schema if schema is not None else load_schema(root)
    profile_path = subj / "PROFILE.json"
    if not profile_path.exists():
        report.error(profile_path, "PROFILE.json yo'q — RULES.md 3.1 (profil majburiy)")
        return None

    profile = _load_json(report, profile_path)
    if not isinstance(profile, dict):
        return None

    if not (subj / "README.md").exists():
        report.error(subj / "README.md", "README.md yo'q — RULES.md 2-bo'lim (fan izohi majburiy)")

    for key in SUBJECT_PROFILE_KEYS:
        if key not in profile:
            report.error(profile_path, f"`{key}` maydoni yo'q")
    if profile.get("code") != subj.name:
        report.error(profile_path, f"`code` ({profile.get('code')!r}) papka nomi ({subj.name!r}) bilan mos emas")
    if not VERSION_RE.match(str(profile.get("version", ""))):
        report.error(profile_path, "`version` X.Y.Z ko'rinishida bo'lishi kerak")
    if not DATE_RE.match(str(profile.get("updated", ""))):
        report.error(profile_path, "`updated` YYYY-MM-DD ko'rinishida bo'lishi kerak")
    if profile.get("status") not in SUBJECT_STATUSES:
        report.error(profile_path, f"`status` {SUBJECT_STATUSES} dan biri bo'lishi kerak")
    if profile.get("category") not in SUBJECT_CATEGORIES:
        report.error(profile_path, f"`category` {SUBJECT_CATEGORIES} dan biri bo'lishi kerak")
    if profile.get("facts_layout") not in FACT_LAYOUTS:
        report.error(profile_path, f"`facts_layout` {FACT_LAYOUTS} dan biri bo'lishi kerak")

    grades = profile.get("grades")
    if not isinstance(grades, list) or not grades or any(
        not isinstance(g, int) or not 1 <= g <= 11 for g in grades
    ):
        report.error(profile_path, "`grades` — 1..11 orasidagi sinflar ro'yxati bo'lishi kerak")

    change_log = profile.get("change_log")
    if not isinstance(change_log, list) or not change_log:
        report.error(profile_path, "`change_log` bo'sh bo'lmasligi kerak (RULES.md 7-bo'lim)")
    else:
        for entry in change_log:
            if not isinstance(entry, dict) or not _filled(entry.get("change")):
                report.error(profile_path, "`change_log` yozuvida `change` matni bo'lishi kerak")

    certificates = profile.get("certificates", [])
    if not isinstance(certificates, list) or any(not isinstance(c, str) for c in certificates):
        report.error(profile_path, "`certificates` sertifikat kodlari ro'yxati bo'lishi kerak")

    archetypes = schema.get("archetypes") or {}
    archetype_code = profile.get("archetype")
    archetype: dict = {}
    if not isinstance(archetype_code, str) or not archetype_code.strip():
        report.error(profile_path, "`archetype` majburiy — RULES.md 3.5 (fan turi registrdan tanlanadi)")
    elif archetype_code not in archetypes:
        report.error(
            profile_path,
            f"`archetype={archetype_code}` content/schema/archetypes.json da yo'q "
            f"(mavjud: {', '.join(sorted(archetypes)) or '—'})",
        )
    else:
        archetype = archetypes[archetype_code]
        expected_layout = archetype.get("default_facts_layout")
        if expected_layout and profile.get("facts_layout") != expected_layout:
            if _deviation(profile, "facts_layout"):
                pass
            else:
                report.warn(
                    profile_path,
                    f"`facts_layout={profile.get('facts_layout')}` arxetip standarti "
                    f"`{expected_layout}` dan farq qiladi — `deviations` ga sabab bilan yozing",
                )

    policy_code, policy = resolve_evidence_policy(profile, schema)
    if "evidence_policy" in profile and profile.get("evidence_policy") not in (schema.get("policies") or {}):
        report.error(
            profile_path,
            f"`evidence_policy={profile.get('evidence_policy')!r}` registrda yo'q "
            f"(mavjud: {', '.join(sorted((schema.get('policies') or {}))) or '—'})",
        )
    if not isinstance(policy.get("fact_fields"), list) or not policy.get("fact_fields"):
        report.error(profile_path, f"`evidence_policy={policy_code}` uchun `fact_fields` yo'q (schema)")

    source_requirements = profile.get("source_requirements") or {}
    if not isinstance(source_requirements, dict):
        report.error(profile_path, "`source_requirements` obyekt bo'lishi kerak")
        source_requirements = {}

    deviations = profile.get("deviations", [])
    if not isinstance(deviations, list):
        report.error(profile_path, "`deviations` ro'yxat bo'lishi kerak (RULES.md 7.2)")
    else:
        for entry in deviations:
            if not isinstance(entry, dict) or not _filled(entry.get("code")) or not _filled(entry.get("reason")):
                report.error(profile_path, "`deviations` yozuvida `code` va `reason` bo'lishi kerak (RULES.md 7.2)")

    contract = profile.get("record_contract")
    if not isinstance(contract, dict):
        report.error(profile_path, "`record_contract` obyekt bo'lishi kerak")
        contract = {}
    common_fields = contract.get("required") or []
    if not isinstance(common_fields, list) or "kind" not in common_fields:
        report.error(profile_path, "`record_contract.required` ichida `kind` bo'lishi shart")
    min_evidence = contract.get("evidence_min_chars", policy.get("min_chars", 0))
    if not isinstance(min_evidence, int) or min_evidence < 0:
        report.error(profile_path, "`record_contract.evidence_min_chars` butun son bo'lishi kerak")
        min_evidence = 0

    kinds = profile.get("fact_kinds")
    planned = profile.get("status") == "planned"
    if not isinstance(kinds, dict) or (not kinds and not planned):
        report.error(profile_path, "`fact_kinds` bo'sh bo'lmasligi kerak (status=planned dan tashqari)")
        kinds = kinds if isinstance(kinds, dict) else {}
    for kind, spec in kinds.items():
        if not KIND_RE.match(kind):
            report.error(profile_path, f"fakt turi nomi noto'g'ri: {kind!r} (snake_case kerak)")
        if not isinstance(spec, dict):
            report.error(profile_path, f"`fact_kinds.{kind}` obyekt bo'lishi kerak")
            continue
        required = spec.get("required")
        if not isinstance(required, list) or not required:
            report.error(profile_path, f"`fact_kinds.{kind}.required` ro'yxat bo'lishi kerak")
        for optional_key, expected in (("questionable", bool),):
            if optional_key in spec and not isinstance(spec[optional_key], expected):
                report.error(profile_path, f"`fact_kinds.{kind}.{optional_key}` {expected.__name__} bo'lishi kerak")

    books_dir = subj / "books"
    on_disk_books = sorted(p.name for p in books_dir.iterdir() if p.is_dir()) if books_dir.is_dir() else []
    blocked = blocked_books(subj)
    declared_books = profile.get("books")
    if not isinstance(declared_books, list) or (not declared_books and not planned):
        report.error(profile_path, "`books` bo'sh bo'lmasligi kerak (status=planned dan tashqari)")
        declared_books = declared_books if isinstance(declared_books, list) else []
    for book in declared_books:
        if book not in on_disk_books:
            report.error(profile_path, f"`books` da {book!r} e'lon qilingan, lekin papka yo'q")
    for book in on_disk_books:
        if book not in declared_books:
            report.error(profile_path, f"{book!r} papkasi bor, lekin `books` da e'lon qilinmagan")
        source = books_dir / book / "source"
        if not any(source.glob("*.txt")):
            report.error(books_dir / book, "source/*.txt yo'q (PDF matni saqlanmagan)")
        if book in blocked and source_requirements.get("topics", True) \
                and not (source / "topics.json").exists():
            continue  # manba glif kodlari: OCR gacha topics/facts talab qilinmaydi
        if source_requirements.get("topics", True) and not (source / "topics.json").exists():
            report.error(books_dir / book, "source/topics.json yo'q (RULES.md 2-bo'lim)")

    facts_seen = _validate_facts(subj, profile, report, policy, min_evidence)
    _validate_knowledge(subj, profile, report, policy)
    _validate_book_structure(subj, profile, profile_path, report)
    _validate_references(subj, profile, report)
    _validate_directions(profile, profile_path, report)
    _validate_generators(profile, profile_path, report, schema, archetype)
    _validate_sources(subj, profile, profile_path, report)

    status = profile.get("status")
    if isinstance(status, str) and status != "planned" and not facts_seen:
        report.error(profile_path, f"`status={status}`, lekin hech bir kitobda fakt yo'q")
    if isinstance(status, str) and status in ("questions", "active"):
        if profile.get("knowledge", {}).get("layout") == "none":
            report.error(profile_path, f"`status={status}`, lekin savol manbasi (knowledge) yo'q")
        if not profile.get("directions"):
            report.error(profile_path, f"`status={status}`, lekin `directions` bo'sh (RULES.md 6.1)")
        generators = profile.get("generators") or []
        produces = {
            (schema.get("generators") or {}).get(code, {}).get("produces")
            for code in generators if isinstance(code, str)
        }
        if not produces & {"seeds", "question_bank"}:
            report.error(
                profile_path,
                f"`status={status}`, lekin savol ishlab chiqaradigan generator yo'q "
                f"(`generators` = {generators or '—'})",
            )
    if status == "active":
        report.promote_gates(f"{subj.name}/")

    return profile


def _validate_record(
    report: Report,
    where: Path,
    kind: str,
    record: object,
    required: list[str],
    min_evidence: int,
    *,
    policy: dict,
    need_page: bool,
    questionable: bool = True,
) -> None:
    if not isinstance(record, dict):
        report.error(where, f"{kind}: yozuv obyekt emas")
        return
    if record.get("kind") != kind:
        report.error(where, f"yozuv `kind` ({record.get('kind')!r}) fayl turi ({kind!r}) bilan mos emas")
    missing = [field for field in required if not _filled(record.get(field))]
    if missing:
        report.quality(where, f"{kind}: to'liq emas, bo'sh maydonlar {missing} — R4 bo'yicha savolga aylanmaydi")
    if not questionable:
        return
    rule = policy.get("rule", "R1")
    for field in policy.get("fact_fields") or ["evidence", "page"]:
        if field == "page":
            if need_page and not isinstance(record.get("page"), int):
                report.quality(where, f"{kind}: `page` yo'q — manbasiz yozuv, savolga aylanmaydi ({rule})")
            continue
        limit = min_evidence if field == "evidence" else 0
        value = record.get(field)
        if not isinstance(value, str) or len(value.strip()) < limit:
            extra = f" kamida {limit} belgi" if limit else ""
            report.quality(where, f"{kind}: `{field}` majburiy{extra} ({rule})")


def _validate_facts(
    subj: Path, profile: dict, report: Report, policy: dict, min_evidence: int,
) -> set[str]:
    """Return every fact kind that actually exists on disk."""
    contract = profile.get("record_contract") or {}
    required = contract.get("required") or []
    kinds = profile.get("fact_kinds") or {}
    seen: set[str] = set()
    books_dir = subj / "books"
    if not books_dir.is_dir():
        return seen

    blocked = blocked_books(subj)
    for book_dir in sorted(p for p in books_dir.iterdir() if p.is_dir()):
        if book_dir.name in blocked:
            report.warn(book_dir, f"kitob bloklangan ({blocked[book_dir.name]}): "
                                  "facts/ OCR gacha talab qilinmaydi")
            continue
        facts_dir = book_dir / "facts"
        if not facts_dir.is_dir():
            report.error(book_dir, "facts/ papkasi yo'q")
            continue
        facts_files = sorted(f for f in facts_dir.glob("*.json") if f.name != "index.json")
        if not facts_files:
            report.quality(facts_dir, "fakt fayllari yo'q — kitob qo'shilgan, faktlar hali ajratilmagan")
        if profile.get("facts_layout") == "kind_files":
            index_path = facts_dir / "index.json"
            if index_path.exists():
                index = _load_json(report, index_path)
                if not isinstance(index, dict):
                    report.error(index_path, "index.json obyekt bo'lishi kerak")
            else:
                report.warn(facts_dir, "index.json yo'q — fakt turlari bo'yicha jamlanma tavsiya etiladi")
            for path in facts_files:
                data = _load_json(report, path)
                if not isinstance(data, dict):
                    report.error(path, "fakt fayli {book, kind, count, items} obyekti bo'lishi kerak")
                    continue
                kind = path.stem
                seen.add(kind)
                if kind not in kinds:
                    report.error(path, f"fakt turi `{kind}` PROFILE.json dagi `fact_kinds` da e'lon qilinmagan")
                if data.get("kind") != kind:
                    report.error(path, f"`kind` ({data.get('kind')!r}) fayl nomi ({kind!r}) bilan mos emas")
                items = data.get("items")
                if not isinstance(items, list):
                    report.error(path, "`items` ro'yxat bo'lishi kerak")
                    continue
                if data.get("count") != len(items):
                    report.error(path, f"`count` ({data.get('count')!r}) items soni ({len(items)}) bilan mos emas")
                if data.get("book") not in (None, book_dir.name):
                    report.error(path, f"`book` ({data.get('book')!r}) papka nomi ({book_dir.name!r}) bilan mos emas")
                kind_required = list((kinds.get(kind) or {}).get("required") or [])
                questionable = (kinds.get(kind) or {}).get("questionable", True)
                for item in items:
                    _validate_record(
                        report, path, kind, item,
                        required + [f for f in kind_required if f not in required],
                        min_evidence, policy=policy, need_page=True, questionable=questionable,
                    )
        else:
            topic_required = contract.get("topic_required") or []
            for path in facts_files:
                data = _load_json(report, path)
                if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
                    report.error(path, "{chapter, topics[]} ko'rinishidagi fayl bo'lishi kerak")
                    continue
                for topic in data["topics"]:
                    if not isinstance(topic, dict):
                        report.error(path, "mavzu obyekt emas")
                        continue
                    for field in topic_required:
                        if not _filled(topic.get(field)):
                            report.error(path, f"mavzu {topic.get('number')!r}: `{field}` bo'sh")
                    items = topic.get("items")
                    if not isinstance(items, list):
                        report.error(path, f"mavzu {topic.get('number')!r}: `items` ro'yxat bo'lishi kerak")
                        continue
                    for item in items:
                        if not isinstance(item, dict):
                            report.error(path, "fakt yozuvi obyekt emas")
                            continue
                        kind = str(item.get("kind"))
                        seen.add(kind)
                        if kind not in kinds:
                            report.error(path, f"fakt turi `{kind}` PROFILE.json da e'lon qilinmagan")
                            continue
                        kind_required = list((kinds.get(kind) or {}).get("required") or [])
                        _validate_record(
                            report, path, kind, item,
                            required + [f for f in kind_required if f not in required],
                            min_evidence, policy=policy, need_page=False,
                            questionable=(kinds.get(kind) or {}).get("questionable", True),
                        )

    for kind in sorted(set(kinds) - seen):
        report.warn(subj / "PROFILE.json", f"fakt turi `{kind}` profilda bor, lekin hech bir kitobda uchramadi")
    return seen

def _validate_seed_line(
    report: Report, where: Path, record: object, templates: set[str],
    blocked_quality: set[str], policy: dict,
) -> str | None:
    if not isinstance(record, dict):
        report.error(where, "seed yozuvi obyekt emas")
        return None
    rule = policy.get("rule", "R1")
    min_evidence = policy.get("min_chars", 0)
    policy_fields = [f for f in (policy.get("seed_fields") or ["evidence", "page"])]
    required = list(SEED_FIELDS) + policy_fields
    missing = [f for f in required if not _filled(record.get(f)) and record.get(f) != 0]
    if missing:
        report.quality(where, f"seed to'liq emas, bo'sh maydonlar {missing} — savol sifatida berilmaydi (R3)")
    options = record.get("options")
    answer = record.get("answer")
    index = record.get("answer_index")
    if isinstance(options, list):
        if len(options) != 4:
            report.quality(where, f"seed `options` 4 ta bo'lishi kerak (hozir {len(options)}) — savol berilmaydi (R4)")
        if len({str(o).strip() for o in options}) != len(options):
            report.quality(where, "seed variantlari takrorlanadi — savol berilmaydi (R4)")
        if isinstance(index, int) and options and 0 <= index < len(options):
            if str(options[index]).strip() != str(answer).strip():
                report.error(where, "seed `answer` variantlar ichidagi javob bilan mos emas")
        elif index is not None and _filled(index):
            report.error(where, "seed `answer_index` chegaradan tashqarida")
    else:
        report.error(where, "seed `options` ro'yxat emas")
    if not isinstance(record.get("explanation"), str) or not record["explanation"].strip():
        report.quality(where, "seed `explanation` yo'q — izohsiz savol chiqmaydi (U2)")
    for field in policy_fields:
        if field == "page":
            if not isinstance(record.get("page"), int):
                report.quality(where, f"seed `page` yo'q — manbasiz savol berilmaydi ({rule})")
            continue
        limit = min_evidence if field == "evidence" else 0
        value = record.get(field)
        if not isinstance(value, str) or len(value.strip()) < limit:
            extra = f" kamida {limit} belgi" if limit else ""
            report.quality(where, f"seed `{field}` majburiy{extra} ({rule})")
    quality = record.get("quality")
    if quality is not None and quality in blocked_quality:
        report.quality(where, f"seed `quality={quality}` — bloklangan sifat (R2)")
    template = record.get("template")
    if isinstance(template, str):
        if templates and template not in templates:
            report.error(where, f"seed shabloni `{template}` PROFILE.json dagi `seed_templates` da yo'q")
        return template
    return None


def _validate_knowledge(
    subj: Path, profile: dict, report: Report, policy: dict,
) -> None:
    knowledge = profile.get("knowledge")
    if not isinstance(knowledge, dict):
        report.error(subj / "PROFILE.json", "`knowledge` obyekt bo'lishi kerak")
        return
    layout = knowledge.get("layout")
    if layout not in KNOWLEDGE_LAYOUTS:
        report.error(subj / "PROFILE.json", f"`knowledge.layout` {KNOWLEDGE_LAYOUTS} dan biri bo'lishi kerak")
        return
    contract = profile.get("record_contract") or {}
    blocked = set(contract.get("blocked_quality") or [])
    base = subj / "knowledge"

    if layout == "none":
        return

    artifacts = knowledge.get("artifacts") or []
    if not artifacts:
        report.error(subj / "PROFILE.json", f"`knowledge.layout={layout}` uchun `artifacts` bo'sh bo'lmasligi kerak")
    artifact_base = subj if layout == "banks" else base
    for name in artifacts:
        if not (artifact_base / name).exists():
            report.error(artifact_base, f"e'lon qilingan artefakt yo'q: {name}")

    if layout == "graph":
        book_artifacts = knowledge.get("book_artifacts") or []
        books_dir = subj / "books"
        books_with_knowledge = [
            p.parent.name for p in books_dir.glob("*/knowledge") if p.is_dir()
        ] if books_dir.is_dir() else []
        for book in books_with_knowledge:
            for name in book_artifacts:
                if not (books_dir / book / "knowledge" / name).exists():
                    report.error(books_dir / book / "knowledge", f"kitob artefakti yo'q: {name}")
        declared_books = profile.get("books") or []
        if books_with_knowledge and len(books_with_knowledge) != len(declared_books):
            missing = sorted(set(declared_books) - set(books_with_knowledge))
            report.warn(base, f"knowledge/ papkasi yo'q kitoblar: {', '.join(missing) or '-'}")

        seeds_path = base / "seeds.jsonl"
        templates = set(knowledge.get("seed_templates") or [])
        if seeds_path.exists():
            seen_templates: set[str] = set()
            count = 0
            with seeds_path.open(encoding="utf-8") as handle:
                for lineno, line in enumerate(handle, start=1):
                    line = line.strip()
                    if not line:
                        continue
                    count += 1
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as exc:
                        report.error(seeds_path, f"{lineno}-qator JSON emas: {exc}")
                        continue
                    template = _validate_seed_line(
                        report, seeds_path, record, templates, blocked, policy,
                    )
                    if template:
                        seen_templates.add(template)
            if count == 0:
                report.warn(seeds_path, "seeds.jsonl bo'sh — savol generatsiyasi hali ishlamagan")
            for template in sorted(templates - seen_templates):
                report.warn(seeds_path, f"shablon `{template}` e'lon qilingan, lekin seeds'da uchramadi")

    if layout == "banks":
        bank_base = subj
        manifest_name = str(knowledge.get("manifest") or "banks/manifest.json")
        manifest_path = bank_base / manifest_name
        if not manifest_path.exists():
            report.error(manifest_path, "bank manifesti yo'q")
            return
        manifest = _load_json(report, manifest_path)
        if not isinstance(manifest, dict):
            report.error(manifest_path, "bank manifesti obyekt emas")
            return
        books = manifest.get("books")
        if not isinstance(books, list) or not books:
            report.error(manifest_path, "`books` ro'yxati bo'sh")
            return
        for entry in books:
            if not isinstance(entry, dict):
                report.error(manifest_path, "bank yozuvi obyekt emas")
                continue
            folder = entry.get("folder")
            if folder not in (profile.get("books") or []):
                report.error(manifest_path, f"bank kitobi `{folder}` PROFILE.json `books` da yo'q")
            archive = entry.get("archive")
            if not isinstance(archive, str) or not (manifest_path.parent / archive).exists():
                report.error(manifest_path, f"arxiv yo'q: {archive!r}")
            if not isinstance(entry.get("count"), int) or entry["count"] <= 0:
                report.error(manifest_path, f"`{folder}` uchun `count` musbat butun son bo'lishi kerak")


def _validate_book_structure(
    subj: Path, profile: dict, profile_path: Path, report: Report,
) -> None:
    """U10: every book must be addressable as structure (manifest + chunks)."""
    spec = profile.get("structure")
    if spec is None:
        return  # subject not migrated yet (RULES.md 7.2 one-time exception)
    if not isinstance(spec, dict):
        report.error(profile_path, "`structure` obyekt bo'lishi kerak (U10, RULES.md 3.8)")
        return

    for key in ("artifact", "chunks", "chunk_unit"):
        if not _filled(spec.get(key)):
            report.error(profile_path, f"`structure.{key}` yo'q (U10, RULES.md 3.8)")
    if not _filled(spec.get("artifact")) or not _filled(spec.get("chunks")):
        return

    books_dir = subj / "books"
    book_dirs = sorted(p for p in books_dir.iterdir() if p.is_dir()) if books_dir.is_dir() else []
    index = spec.get("index")
    if book_dirs and _filled(index) and not (subj / str(index)).exists():
        report.error(subj / str(index), "fan struktura indeksi yo'q (U10)")

    min_coverage = float(spec.get("min_page_coverage") or 0)
    min_kinds = int(spec.get("min_fact_kinds") or 0)

    required = ("id", "book", "subject", "archetype", "grade", "unit", "title",
                "page_start", "page_end", "char_start", "char_end", "facts", "keywords")
    for book_dir in book_dirs:
        artifact = book_dir / str(spec["artifact"])
        if not artifact.exists():
            report.error(artifact, "kitob struktura manifesti yo'q — U10 "
                                   "(build_book_structure.py)")
            continue
        data = _load_json(report, artifact)
        if not isinstance(data, dict):
            continue
        training = data.get("training") or {}
        if isinstance(training, dict) and training.get("blocked"):
            report.warn(artifact, f"kitob bloklangan ({training['blocked']}): "
                                  f"{blocked_note(str(training['blocked']))}")
            continue  # qamrov talablari bloklangan kitobga qo'llanmaydi
        if data.get("book") != book_dir.name:
            report.error(artifact, f"`book` ({data.get('book')!r}) papka nomi "
                                   f"({book_dir.name!r}) bilan mos emas")
        if data.get("subject") != subj.name:
            report.error(artifact, f"`subject` ({data.get('subject')!r}) fan kodi "
                                   f"({subj.name!r}) bilan mos emas")
        if data.get("archetype") != profile.get("archetype"):
            report.error(artifact, f"`archetype` ({data.get('archetype')!r}) profil "
                                   f"({profile.get('archetype')!r}) bilan mos emas")
        coverage = data.get("coverage") or {}
        if not isinstance(coverage, dict):
            report.error(artifact, "`coverage` obyekt bo'lishi kerak")
            coverage = {}
        metrics = {name: coverage.get(name) for name in
                   ("page_coverage", "text_page_coverage", "section_coverage")}
        numbers = [value for value in metrics.values() if isinstance(value, (int, float))]
        best_coverage = max(numbers) if numbers else None
        if not isinstance(best_coverage, (int, float)) or best_coverage < min_coverage:
            shown = ", ".join(f"`{name}` {value!r}" for name, value in metrics.items())
            report.quality(artifact, f"{shown} minimal {min_coverage} dan past (U10)")
        kinds_total = ((data.get("layers") or {}).get("facts") or {}).get("kinds_total")
        if not isinstance(kinds_total, int) or kinds_total < min_kinds:
            report.quality(artifact, f"fakt turi soni ({kinds_total!r}) minimal {min_kinds} "
                                     f"dan kam (U10)")

        chunks_path = book_dir / str(spec["chunks"])
        if not chunks_path.exists():
            report.error(chunks_path, "chunk fayli yo'q — U10")
            continue
        declared = (data.get("chunks") or {}).get("count")
        count = 0
        with chunks_path.open(encoding="utf-8") as handle:
            for lineno, line in enumerate(handle, start=1):
                line = line.strip()
                if not line:
                    continue
                count += 1
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    report.error(chunks_path, f"{lineno}-qator JSON emas: {exc}")
                    continue
                missing = [field for field in required if field not in record]
                if missing:
                    report.error(chunks_path, f"{lineno}-chunk maydonlari yo'q: {missing}")
                    continue
                for field in ("page_start", "page_end", "char_start", "char_end"):
                    if not isinstance(record[field], int):
                        report.error(chunks_path, f"{lineno}-chunk `{field}` butun son emas")
                if not isinstance(record["facts"], dict):
                    report.error(chunks_path, f"{lineno}-chunk `facts` obyekt emas")
                if not isinstance(record["keywords"], list):
                    report.error(chunks_path, f"{lineno}-chunk `keywords` ro'yxat emas")
                if isinstance(record["page_start"], int) and isinstance(record["page_end"], int) \
                        and record["page_end"] < record["page_start"]:
                    report.error(chunks_path, f"{lineno}-chunk sahifa oralig'i teskari")
        if declared != count:
            report.error(chunks_path, f"manifestda {declared!r} chunk, faylda {count} ta")


def _validate_references(subj: Path, profile: dict, report: Report) -> None:
    references = profile.get("references")
    if references is None:
        return
    if not isinstance(references, list):
        report.error(subj / "PROFILE.json", "`references` ro'yxat bo'lishi kerak")
        return
    for entry in references:
        if not isinstance(entry, dict) or not _filled(entry.get("path")):
            report.error(subj / "PROFILE.json", "`references` yozuvida `path` bo'lishi kerak")
            continue
        path = subj / str(entry["path"])
        if not path.exists():
            report.error(path, "ma'lumotnoma fayli yo'q")
        rule = entry.get("rule")
        if rule is not None and str(rule) not in ("R1", "R2", "R3", "R4", "R5", "R6"):
            report.error(subj / "PROFILE.json", f"`references.rule` noma'lum: {rule!r}")


def _validate_sources(subj: Path, profile: dict, profile_path: Path, report: Report) -> None:
    sources = profile.get("sources")
    if not isinstance(sources, dict):
        report.error(profile_path, "`sources` obyekt bo'lishi kerak")
        return
    repo_candidates = [subj.parents[1], CONTENT.parent]
    for key in ("extractor", "graph"):
        value = sources.get(key)
        if value in (None, ""):
            continue
        if not isinstance(value, str):
            report.error(profile_path, f"`sources.{key}` matn bo'lishi kerak")
        elif not any((base / value).exists() for base in repo_candidates):
            report.error(profile_path, f"`sources.{key}` fayli topilmadi: {value}")
    commands = sources.get("commands", [])
    if not isinstance(commands, list) or any(not isinstance(c, str) for c in commands):
        report.error(profile_path, "`sources.commands` matnlar ro'yxati bo'lishi kerak")


def _validate_generators(
    profile: dict, profile_path: Path, report: Report, schema: dict, archetype: dict,
) -> None:
    generators = profile.get("generators")
    if not isinstance(generators, list) or any(not isinstance(code, str) for code in generators):
        report.error(profile_path, "`generators` generator kodlari ro'yxati bo'lishi kerak (RULES.md 3.6)")
        return
    if len(set(generators)) != len(generators):
        report.error(profile_path, "`generators` ichida takrorlangan kod bor")
    registry = schema.get("generators") or {}
    layout = (profile.get("knowledge") or {}).get("layout")
    status = profile.get("status")
    for code in generators:
        spec = registry.get(code)
        if spec is None:
            report.error(
                profile_path,
                f"`generators` da noma'lum kod {code!r} "
                f"(mavjud: {', '.join(sorted(registry)) or '—'})",
            )
            continue
        required_layout = spec.get("layout")
        if required_layout and layout not in (None, "none") and required_layout != layout:
            report.error(
                profile_path,
                f"generator `{code}` `knowledge.layout={required_layout}` talab qiladi, "
                f"profil esa `{layout}`",
            )
        tool = spec.get("tool")
        if tool and not (profile_path.parents[2] / tool).exists():
            report.warn(profile_path, f"generator `{code}` fayli topilmadi: {tool}")
    hints = archetype.get("generators") or []
    for code in hints:
        if code in registry and code not in generators and status in ("questions", "active"):
            if _deviation(profile, "generator", code):
                continue
            report.warn(
                profile_path,
                f"arxetip `{profile.get('archetype')}` uchun `{code}` tavsiya etiladi, lekin `generators` da yo'q "
                f"(ataylab bo'lsa `deviations` ga yozing)",
            )


def _validate_directions(profile: dict, profile_path: Path, report: Report) -> None:
    directions = profile.get("directions")
    if not isinstance(directions, list):
        report.error(profile_path, "`directions` ro'yxat bo'lishi kerak")
        return
    kinds = profile.get("fact_kinds") or {}
    codes: set[str] = set()
    for entry in directions:
        if not isinstance(entry, dict):
            report.error(profile_path, "`directions` yozuvi obyekt bo'lishi kerak")
            continue
        code = entry.get("code")
        if not isinstance(code, str) or not DIRECTION_RE.match(code):
            report.error(profile_path, f"yo'nalish kodi noto'g'ri: {code!r}")
            continue
        if code in codes:
            report.error(profile_path, f"yo'nalish kodi takrorlanadi: {code}")
        codes.add(code)
        if not _filled(entry.get("name")):
            report.error(profile_path, f"yo'nalish `{code}` uchun `name` yo'q")
        source_kinds = entry.get("source_kinds")
        if not isinstance(source_kinds, list):
            report.error(profile_path, f"yo'nalish `{code}` uchun `source_kinds` ro'yxat bo'lishi kerak")
            continue
        for kind in source_kinds:
            if kind not in kinds:
                report.error(profile_path, f"yo'nalish `{code}` e'lon qilinmagan fakt turiga tayanadi: {kind!r}")
        if not source_kinds and profile.get("status") in ("questions", "active"):
            report.error(profile_path, f"yo'nalish `{code}` manbasiz (source_kinds bo'sh)")


# --------------------------------------------------------------------------- #
# certificate profiles
# --------------------------------------------------------------------------- #
def validate_certificate(root: Path, path: Path, report: Report, schema: dict | None = None) -> dict | None:
    schema = schema if schema is not None else load_schema(root)
    families = schema.get("cert_families") or {}
    kinds = schema.get("cert_kinds") or {}
    profile = _load_json(report, path)
    if not isinstance(profile, dict):
        return None
    for key in CERT_PROFILE_KEYS:
        if key not in profile:
            report.error(path, f"`{key}` maydoni yo'q")
    if profile.get("code") != path.stem:
        report.error(path, f"`code` ({profile.get('code')!r}) fayl nomi ({path.stem!r}) bilan mos emas")
    if not VERSION_RE.match(str(profile.get("version", ""))):
        report.error(path, "`version` X.Y.Z ko'rinishida bo'lishi kerak")
    if not DATE_RE.match(str(profile.get("updated", ""))):
        report.error(path, "`updated` YYYY-MM-DD ko'rinishida bo'lishi kerak")
    if profile.get("status") not in CERT_STATUSES:
        report.error(path, f"`status` {CERT_STATUSES} dan biri bo'lishi kerak")

    family = profile.get("family")
    kind = profile.get("kind")
    kind_spec: dict = {}
    if not families:
        report.warn(path, "content/schema/certificate_kinds.json topilmadi — oila tekshiruvi o'tkazib yuborildi")
    else:
        if family not in families:
            report.error(path, f"`family` {tuple(families)} dan biri bo'lishi kerak (registr)")
        else:
            allowed = [code for code, spec in kinds.items() if spec.get("family") == family]
            if kind not in allowed:
                report.error(
                    path,
                    f"`kind={kind!r}` `family={family}` uchun registrda yo'q "
                    f"(mavjud: {', '.join(allowed) or '—'})",
                )
    if isinstance(kind, str) and kind in kinds:
        kind_spec = kinds[kind]
        expected_mode = kind_spec.get("score_mode")
        if expected_mode and profile.get("score_mode") != expected_mode:
            report.error(
                path,
                f"`score_mode={profile.get('score_mode')!r}` registrda `{kind}` uchun `{expected_mode}`",
            )

    subject_code = profile.get("subject")
    subject = subject_profile(root, subject_code) if isinstance(subject_code, str) else None
    family_spec = families.get(family) if isinstance(family, str) else {}
    if family_spec.get("subject_required") and not (isinstance(subject_code, str) and subject_code.strip()):
        report.error(path, f"`family={family}` uchun `subject` (fan kodi) majburiy")
    if subject_code is not None:
        if not isinstance(subject_code, str):
            report.error(path, "`subject` matn yoki null bo'lishi kerak")
        elif subject is None:
            if profile.get("status") == "active":
                report.error(path, f"`subject={subject_code}` uchun content/{subject_code}/PROFILE.json yo'q")
            else:
                report.warn(path, f"`subject={subject_code}` kontenti hali yo'q (status=planned)")

    content = profile.get("content")
    if not isinstance(content, dict):
        report.error(path, "`content` obyekt bo'lishi kerak")
    else:
        if content.get("status") not in ("planned", "ready"):
            report.error(path, "`content.status` `planned` yoki `ready` bo'lishi kerak")
        if content.get("status") == "ready" and str(subject_code or "") == "":
            report.error(path, "`content.status=ready`, lekin `subject` ko'rsatilmagan")
        allowed_policies = family_spec.get("content_policies") or []
        policy = content.get("policy")
        if allowed_policies and policy not in allowed_policies:
            report.error(
                path,
                f"`content.policy={policy!r}` `family={family}` uchun ruxsat etilmagan "
                f"(registr: {', '.join(allowed_policies)})",
            )
        if subject is not None and policy not in (None, ""):
            _, dossier_policy = resolve_evidence_policy(subject, schema)
            if isinstance(policy, str) and policy in (schema.get("policies") or {}) and policy != dossier_policy:
                report.warn(
                    path,
                    f"`content.policy={policy}` fanning `evidence_policy={dossier_policy}` dan farq qiladi — sababini `note` ga yozing",
                )

    sections = profile.get("sections")
    if not isinstance(sections, list) or not sections:
        report.error(path, "`sections` bo'sh bo'lmasligi kerak")
        sections = []
    section_codes: set[str] = set()
    totals = 0
    for section in sections:
        if not isinstance(section, dict):
            report.error(path, "bo'lim obyekt emas")
            continue
        code = section.get("code")
        if not _filled(code) or not isinstance(code, str):
            report.error(path, "bo'limda `code` yo'q")
        elif code in section_codes:
            report.error(path, f"bo'lim kodi takrorlanadi: {code}")
        else:
            section_codes.add(code)
        score = section.get("max_score")
        if not isinstance(score, (int, float)) or score <= 0:
            report.error(path, f"bo'lim `{code}` uchun `max_score` musbat son bo'lishi kerak")
        else:
            totals += score
        count = section.get("question_count")
        if not isinstance(count, int) or count < 0:
            report.error(path, f"bo'lim `{code}` uchun `question_count` butun son bo'lishi kerak")
        source = section.get("source")
        if source is not None:
            if not isinstance(source, dict):
                report.error(path, f"bo'lim `{code}` uchun `source` obyekt bo'lishi kerak")
                continue
            if subject is not None:
                subject_kinds = subject.get("fact_kinds") or {}
                for kind_name in source.get("kinds") or []:
                    if kind_name not in subject_kinds:
                        report.error(path, f"bo'lim `{code}` mavjud bo'lmagan fakt turiga tayanadi: {kind_name!r}")
                codes = {d.get("code") for d in subject.get("directions") or []}
                for direction in source.get("directions") or []:
                    if direction not in codes:
                        report.error(path, f"bo'lim `{code}` e'lon qilinmagan yo'nalishga tayanadi: {direction!r}")

    total = profile.get("total_score")
    mode = profile.get("score_mode")
    if mode not in SCORE_MODES:
        report.error(path, f"`score_mode` {SCORE_MODES} dan biri bo'lishi kerak")
    elif not isinstance(total, (int, float)) or total <= 0:
        report.error(path, "`total_score` musbat son bo'lishi kerak")
    elif mode == "sum" and sections and totals != total:
        report.error(path, f"bo'limlar yig'indisi ({totals}) `total_score` ({total}) bilan mos emas")
    elif mode == "overall_band" and sections:
        odd = [s.get("code") for s in sections if s.get("max_score") != total]
        if odd:
            report.error(path, f"overall_band rejimida har bo'lim `max_score` = {total} bo'lishi kerak: {odd}")

    gates = profile.get("gates")
    if not isinstance(gates, list) or not gates:
        report.error(path, "`gates` bo'sh bo'lmasligi kerak")
    else:
        for gate in gates:
            if not isinstance(gate, str) or not GATE_RE.match(gate):
                report.error(path, f"noma'lum darvoza kodi: {gate!r}")

    change_log = profile.get("change_log")
    if not isinstance(change_log, list) or not change_log:
        report.error(path, "`change_log` bo'sh bo'lmasligi kerak")
    else:
        for entry in change_log:
            if not isinstance(entry, dict) or not _filled(entry.get("change")):
                report.error(path, "`change_log` yozuvida `change` matni bo'lishi kerak")

    if isinstance(subject_code, str) and subject is not None:
        declared = subject.get("certificates") or []
        if isinstance(declared, list) and profile.get("code") not in declared:
            report.warn(path, f"`{subject_code}/PROFILE.json` `certificates` ro'yxatiga {path.stem!r} qo'shilmagan")

    placeholder = any(
        isinstance(section, dict) and section.get("placeholder") for section in profile.get("sections") or []
    )
    if placeholder:
        if profile.get("status") == "active":
            report.error(path, "`status=active`, lekin bo'limlar hali `placeholder` — sxemani to'ldiring")
        else:
            report.warn(path, "bo'limlar `placeholder` — imtihon sxemasi hali kiritilmagan (RULES.md 6.2)")
    return profile


# --------------------------------------------------------------------------- #
# entry points
# --------------------------------------------------------------------------- #
def validate(root: Path = CONTENT, only: str | None = None, with_certificates: bool = True) -> list[Problem]:
    report = Report(root)
    schema = load_schema(root)
    subjects = subject_dirs(root)
    if only:
        subjects = [p for p in subjects if p.name == only]
        if not subjects:
            report.error(root / only, "bunday fan papkasi yo'q")
    for subj in subjects:
        validate_subject(root, subj, report, schema)
    if with_certificates and not only:
        cert_dir = root / "certificates"
        if cert_dir.is_dir():
            cert_files = sorted(cert_dir.glob("*.json"))
            if not cert_files:
                report.warn(cert_dir, "sertifikat profillari yo'q (RULES.md 6.2)")
            for path in cert_files:
                validate_certificate(root, path, report, schema)
        else:
            report.warn(cert_dir, "content/certificates/ papkasi yo'q (RULES.md 6.2)")
    if not only and root.resolve() == CONTENT.resolve():
        known = {subj.name for subj in subjects}
        for code, name in catalog_subjects(CONTENT.parent).items():
            if code not in known:
                report.warn(
                    root / code,
                    f"app katalogida `{name}` ({code}) bor, lekin kontent profili yo'q — RULES.md 5-bo'lim",
                )
    return report.problems


def _today() -> str:
    from datetime import date

    return date.today().isoformat()


def _book_layout(books_dir: Path) -> str:
    for path in sorted(books_dir.glob("*/facts/*.json")):
        if path.name == "index.json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(data, dict) and isinstance(data.get("topics"), list):
            return "chapter_files"
    return "kind_files"


def _infer_kinds(books_dir: Path, layout: str) -> dict[str, dict]:
    common = {"kind", "evidence", "book", "grade", "page", "mentions", "line_count"}
    kinds: dict[str, dict] = {}
    for facts_dir in sorted(books_dir.glob("*/facts")):
        for path in sorted(facts_dir.glob("*.json")):
            if path.name == "index.json":
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            if not isinstance(data, dict):
                continue
            if layout == "chapter_files":
                records = [
                    item
                    for topic in data.get("topics") or []
                    for item in topic.get("items") or []
                    if isinstance(item, dict)
                ]
            else:
                records = [i for i in data.get("items") or [] if isinstance(i, dict)]
            for record in records:
                kind = record.get("kind")
                if not isinstance(kind, str):
                    continue
                spec = kinds.setdefault(kind, {"required": [], "questionable": True})
                for field in record:
                    if field not in common and field not in spec["required"]:
                        spec["required"].append(field)
    return kinds


def _infer_seed_templates(path: Path) -> list[str]:
    templates: list[str] = []
    if not path.exists():
        return templates
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            template = record.get("template") if isinstance(record, dict) else None
            if isinstance(template, str) and template not in templates:
                templates.append(template)
    return templates


def write_profiles(root: Path = CONTENT, only: str | None = None, archetype: str = "fact_extraction") -> list[Path]:
    schema = load_schema(root)
    archetypes = schema.get("archetypes") or {}
    if archetype not in archetypes:
        raise SystemExit(f"noma'lum arxetip: {archetype} (mavjud: {', '.join(sorted(archetypes))})")
    arche = archetypes[archetype]
    written: list[Path] = []
    for subj in subject_dirs(root):
        if only and subj.name != only:
            continue
        profile_path = subj / "PROFILE.json"
        if profile_path.exists():
            continue
        books_dir = subj / "books"
        books = sorted(p.name for p in books_dir.iterdir() if p.is_dir()) if books_dir.is_dir() else []
        layout = _book_layout(books_dir) if books_dir.is_dir() else "kind_files"
        grades = sorted({
            int(re.match(r"(\d+)", book).group(1))
            for book in books if re.match(r"(\d+)", book)
        })
        contract = {
            "required": ["kind", "page", "evidence", "book"] if layout == "kind_files" else ["kind", "evidence"],
            "evidence_min_chars": 12,
            "blocked_quality": ["ocr"],
        }
        if layout == "chapter_files":
            contract["topic_required"] = ["number", "title", "page", "items"]
        knowledge: dict = {"layout": "none"}
        knowledge_dir = subj / "knowledge"
        seeds_path = knowledge_dir / "seeds.jsonl"
        if knowledge_dir.is_dir():
            artifacts = sorted(p.name for p in knowledge_dir.iterdir() if p.is_file())
            book_artifacts: list[str] = []
            for book in books:
                book_knowledge = books_dir / book / "knowledge"
                if book_knowledge.is_dir():
                    for name in sorted(p.name for p in book_knowledge.iterdir() if p.is_file()):
                        if name not in book_artifacts:
                            book_artifacts.append(name)
            knowledge = {
                "layout": "graph",
                "artifacts": artifacts,
                "book_artifacts": book_artifacts,
                "seed_templates": _infer_seed_templates(seeds_path),
            }
        elif (subj / "banks" / "manifest.json").exists():
            knowledge = {
                "layout": "banks",
                "artifacts": ["banks/manifest.json"],
                "manifest": "banks/manifest.json",
                "question_types": [],
            }
        fact_kinds = _infer_kinds(books_dir, layout) if books_dir.is_dir() else {}
        status = "planned"
        if fact_kinds:
            status = "questions" if knowledge["layout"] != "none" else "facts"
        generators: list[str] = []
        for code in arche.get("generators") or []:
            spec = (schema.get("generators") or {}).get(code) or {}
            if not spec.get("layout") or spec["layout"] == knowledge["layout"]:
                generators.append(code)
        topics_missing = [
            book for book in books
            if not (books_dir / book / "source" / "topics.json").exists()
        ]
        ocr_books = [
            book for book in books
            if any((books_dir / book / "source").glob("*.ocr.txt"))
        ]
        profile = {
            "code": subj.name,
            "name": subj.name.title(),
            "version": "1.0.0",
            "updated": _today(),
            "status": status,
            "category": arche.get("default_category", "humanities"),
            "catalog_subject": subj.name,
            "archetype": archetype,
            "evidence_policy": arche.get("evidence_policy", "textbook"),
            "grades": grades,
            "facts_layout": layout,
            "books": books,
            "source_requirements": {
                "text": True,
                "topics": not topics_missing,
                "note": (
                    f"topics.json yo'q: {', '.join(topics_missing)}" if topics_missing else ""
                ),
            },
            "record_contract": contract,
            "fact_kinds": fact_kinds,
            "directions": [],
            "generators": generators,
            "knowledge": knowledge,
            "references": [
                {"path": str(p.relative_to(subj).as_posix()), "rule": "R1"}
                for p in sorted((subj / "reference").rglob("*")) if p.is_file()
            ] if (subj / "reference").is_dir() else [],
            "certificates": [],
            "sources": {"extractor": "", "graph": "", "commands": []},
            "quality": {"ocr_books": ocr_books, "notes": []},
            "change_log": [{"version": "1.0.0", "date": _today(), "change": "Amaliyotdan avtomatik olindi"}],
        }
        profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(profile_path)
        readme = subj / "README.md"
        if not readme.exists():
            readme.write_text(
                f"# {profile['name']} — kontent\n\n"
                f"Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).\n\n"
                f"- Kitoblar: {', '.join(books) or '—'}\n"
                f"- Holat: `{status}`\n"
                f"- Fakt turlari: {', '.join(sorted(profile['fact_kinds'])) or '—'}\n\n"
                f"TODO: fakt turlari izohi, bilim grafi raqamlari va cheklovlar "
                f"(RULES.md 5-bo'lim, 6-qadam).\n",
                encoding="utf-8",
            )
    return written


def new_subject(
    root: Path, code: str, archetype: str, name: str = "", catalog: str = "",
    grades: list[int] | None = None,
) -> Path:
    """Yangi fan uchun profil + README skeletini yaratish (RULES.md 5-bo'lim)."""
    if not SUBJECT_CODE_RE.match(code):
        raise SystemExit(f"fan kodi kebab-case bo'lishi kerak (masalan ona-tili): {code!r}")
    schema = load_schema(root)
    archetypes = schema.get("archetypes") or {}
    arche = archetypes.get(archetype)
    if arche is None:
        raise SystemExit(f"noma'lum arxetip: {archetype} (mavjud: {', '.join(sorted(archetypes)) or '—'})")
    subj = root / code
    profile_path = subj / "PROFILE.json"
    if profile_path.exists():
        raise SystemExit(f"{profile_path} allaqachon mavjud")

    subj.mkdir(parents=True, exist_ok=True)
    (subj / "books").mkdir(exist_ok=True)
    policy_code = arche.get("evidence_policy", "textbook")
    policy = (schema.get("policies") or {}).get(policy_code) or DEFAULT_POLICY["textbook"]
    book_spec = ((schema.get("book_structure") or {}).get("archetypes") or {}).get(archetype) or {}
    structure_block = {
        "required": True,
        "artifact": "structure/structure.json",
        "chunks": "structure/chunks.jsonl",
        "index": "structure/index.json",
        "chunk_unit": book_spec.get("chunk_unit", "section"),
        "min_page_coverage": book_spec.get("min_page_coverage", 0.5),
        "min_fact_kinds": book_spec.get("min_fact_kinds", 3),
    }
    profile = {
        "code": code,
        "name": name or code.replace("-", " ").title(),
        "version": "0.1.0",
        "updated": _today(),
        "status": "planned",
        "category": arche.get("default_category", "humanities"),
        "catalog_subject": catalog or code,
        "archetype": archetype,
        "evidence_policy": policy_code,
        "grades": grades or list(range(5, 12)),
        "facts_layout": arche.get("default_facts_layout", "kind_files"),
        "books": [],
        "source_requirements": {
            "text": True,
            "topics": True,
            "note": "Kontent hali yo'q — G0 (PDF -> matn) bosqichi kutilmoqda.",
        },
        "record_contract": {
            "required": ["kind"] + [f for f in policy.get("fact_fields") or [] if f != "page"],
            "evidence_min_chars": policy.get("min_chars", 12),
            "blocked_quality": ["ocr"],
        },
        "fact_kinds": {},
        "directions": [],
        "generators": list(arche.get("generators") or []),
        "knowledge": {"layout": "none"},
        "references": [],
        "structure": structure_block,
        "certificates": [],
        "sources": {"extractor": "", "graph": "content/tools/build_knowledge_graph.py", "commands": []},
        "quality": {
            "ocr_books": [],
            "notes": [f"Arxetip `{archetype}`: {arche.get('summary', '')}"],
        },
        "change_log": [
            {"version": "0.1.0", "date": _today(),
             "change": f"Skelet yaratildi (arxetip: {archetype})."},
        ],
    }
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hints = ", ".join(arche.get("fact_kinds_hint") or []) or "—"
    checks = ", ".join(arche.get("checks") or []) or "—"
    generators = ", ".join(arche.get("generators") or []) or "—"
    (subj / "README.md").write_text(
        f"# {profile['name']} — kontent\n\n"
        f"Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).\n\n"
        f"## Arxetip\n\n"
        f"`{archetype}` — {arche.get('summary', '')}\n\n"
        f"- Manba siyosati: `{policy_code}` ({policy.get('name', '')}) — {policy.get('summary', '')}\n"
        f"- Tavsiya etilgan fakt turlari: {hints}\n"
        f"- Tavsiya etilgan generatorlar: {generators}\n"
        f"- Sifat tekshiruvlari: {checks}\n\n"
        f"## Holat\n\n"
        f"`status: planned` — kontent hali yo'q. Keyingi qadamlar RULES.md 5-bo'limda:\n"
        f"PDF -> `source/` -> `facts/` -> `knowledge/` -> `structure/` -> `validate_structure.py`.\n",
        encoding="utf-8",
    )
    return profile_path


def new_certificate(
    root: Path, code: str, family: str, kind: str, subject: str | None = None, name: str = "",
) -> Path:
    """Yangi sertifikat profili skeleti (RULES.md 6.2)."""
    schema = load_schema(root)
    families = schema.get("cert_families") or {}
    kinds = schema.get("cert_kinds") or {}
    if family not in families:
        raise SystemExit(f"noma'lum oila: {family} (mavjud: {', '.join(sorted(families)) or '—'})")
    if kind not in kinds:
        raise SystemExit(
            f"noma'lum tur: {kind}. Avval content/schema/certificate_kinds.json ga qo'shing "
            f"(mavjud: {', '.join(sorted(kinds)) or '—'})"
        )
    if kinds[kind].get("family") != family:
        raise SystemExit(f"`{kind}` turi `{kinds[kind].get('family')}` oilasiga tegishli, `{family}` emas")
    if families[family].get("subject_required") and not subject:
        raise SystemExit(f"`{family}` oilasi uchun `--subject <fan kodi>` majburiy")

    cert_dir = root / "certificates"
    cert_dir.mkdir(parents=True, exist_ok=True)
    path = cert_dir / f"{code}.json"
    if path.exists():
        raise SystemExit(f"{path} allaqachon mavjud")
    mode = kinds[kind].get("score_mode", "sum")
    total = 9 if mode == "overall_band" else 100
    profile = {
        "code": code,
        "name": name or code.replace("-", " ").title(),
        "version": "0.1.0",
        "updated": _today(),
        "status": "planned",
        "family": family,
        "kind": kind,
        "subject": subject,
        "grades": [11],
        "duration_minutes": 0,
        "sections": [
            {
                "code": "main",
                "name": "Asosiy bo'lim",
                "max_score": total,
                "question_count": 0,
                "time_limit_minutes": 0,
                "placeholder": True,
                "source": {"kinds": [], "directions": []},
            }
        ],
        "score_mode": mode,
        "total_score": total,
        "content": {
            "status": "planned",
            "policy": (families[family].get("content_policies") or ["textbook"])[0],
            "required_artifacts": [],
            "note": "Imtihon sxemasi hali kiritilmagan — bo'limlar `placeholder`.",
        },
        "gates": ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8"],
        "change_log": [
            {"version": "0.1.0", "date": _today(),
             "change": f"Skelet yaratildi ({family}/{kind})."},
        ],
    }
    path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def coverage_report(root: Path = CONTENT) -> str:
    """Katalog ↔ profil ↔ sertifikat qamrovi (RULES.md 5-6 bo'limlar)."""
    schema = load_schema(root)
    catalog = catalog_subjects(CONTENT.parent) if root.resolve() == CONTENT.resolve() else {}
    profiles = {p.name: subject_profile(root, p.name) for p in subject_dirs(root)}
    lines = ["Fan qamrovi (app katalogi ↔ content/):"]
    if not catalog:
        lines.append("  katalog taqqoslanmadi (repo `content/` emas yoki application/seeds.py topilmadi)")
        for code in sorted(profiles):
            profile = profiles[code] or {}
            lines.append(f"  {code:<14} status={profile.get('status', '?'):<10} "
                         f"archetype={profile.get('archetype', '—')}")
    for code, display in catalog.items():
        profile = profiles.get(code)
        state = profile.get("status") if profile else "YO'Q"
        arche = (profile or {}).get("archetype") or "—"
        lines.append(f"  {code:<14} {display:<16} {state:<10} archetype={arche}")
    extra = sorted(set(profiles) - set(catalog))
    if extra:
        lines.append(f"  katalogda yo'q, kontentda bor: {', '.join(extra)}")

    archetypes: dict[str, list[str]] = {}
    for code, profile in profiles.items():
        if profile:
            archetypes.setdefault(profile.get("archetype") or "—", []).append(code)
    lines.append("\nArxetiplar bo'yicha:")
    for name in sorted(archetypes):
        spec = (schema.get("archetypes") or {}).get(name) or {}
        lines.append(f"  {name:<18} {', '.join(sorted(archetypes[name]))}"
                     + (f"  — {spec.get('name')}" if spec else "  — registrda yo'q"))

    cert_dir = root / "certificates"
    certs = []
    if cert_dir.is_dir():
        for path in sorted(cert_dir.glob("*.json")):
            try:
                certs.append(json.loads(path.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, OSError):
                continue
    lines.append("\nSertifikatlar:")
    for family in ("national", "international"):
        group = [c for c in certs if c.get("family") == family]
        spec = (schema.get("cert_families") or {}).get(family) or {}
        lines.append(f"  {family:<14} ({spec.get('name', '?')}): {len(group)}")
        for cert in group:
            sections = len(cert.get("sections") or [])
            lines.append(f"    {cert.get('code'):<30} {cert.get('kind'):<20} "
                         f"{cert.get('status'):<8} bo'lim={sections} subject={cert.get('subject') or '—'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="content/RULES.md shartnomasini tekshirish")
    parser.add_argument("--content", default=str(CONTENT), help="content papkasi")
    parser.add_argument("--subject", default="", help="faqat bitta fan")
    parser.add_argument("--strict", action="store_true", help="ogohlantirishlar ham xato")
    parser.add_argument("--no-certificates", action="store_true", help="sertifikat profillarini tekshirmaslik")
    parser.add_argument("--write-profiles", action="store_true", help="yo'q PROFILE.json larni yaratish")
    parser.add_argument("--archetype", default="fact_extraction", help="--write-profiles/--new-subject uchun arxetip")
    parser.add_argument("--new-subject", default="", help="yangi fan profili skeletini yaratish (fan kodi)")
    parser.add_argument("--new-certificate", default="", help="yangi sertifikat profili skeletini yaratish (kod)")
    parser.add_argument("--family", default="", help="sertifikat oilasi (national/international)")
    parser.add_argument("--kind", default="", help="sertifikat turi (registrdan)")
    parser.add_argument("--name", default="", help="fan/sertifikat nomi")
    parser.add_argument("--catalog", default="", help="app katalogidagi Subject.code (default: fan kodi)")
    parser.add_argument("--coverage", action="store_true", help="qamrov hisobotini chiqarish")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    root = Path(args.content).resolve()
    if args.new_subject:
        path = new_subject(root, args.new_subject, args.archetype, args.name, args.catalog)
        print(f"yaratildi: {path}")
    if args.new_certificate:
        if not args.family or not args.kind:
            raise SystemExit("--new-certificate uchun --family va --kind majburiy")
        path = new_certificate(root, args.new_certificate, args.family, args.kind,
                               args.subject or None, args.name)
        print(f"yaratildi: {path}")
    if args.write_profiles:
        for path in write_profiles(root, args.subject or None, args.archetype):
            print(f"yaratildi: {path}")
    if args.coverage:
        print(coverage_report(root))
        if not (args.new_subject or args.new_certificate or args.write_profiles):
            return 0

    problems = validate(root, args.subject or None, not args.no_certificates)
    errors = [p for p in problems if p.level == "error"]
    warnings = [p for p in problems if p.level == "warn"]
    for problem in errors:
        print(problem)
    grouped: dict[tuple[str, str], int] = {}
    for problem in warnings:
        key = (problem.where, problem.message)
        grouped[key] = grouped.get(key, 0) + 1
    for (where, message), count in sorted(grouped.items(), key=lambda item: -item[1]):
        print(f"WARN  {where}: {message}" + (f" — {count} marta" if count > 1 else ""))
    print(f"\n{len(errors)} xato, {len(warnings)} ogohlantirish ({len(grouped)} xil)")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
