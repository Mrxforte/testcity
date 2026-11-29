"""Algorithm catalog: each subject registers its own generators.

An `Algorithm` is a name + a builder. The builder receives `(rng, params)` and
returns an `Item`. `params` comes from a per-algorithm parameter grid, which is
what makes "little text, many combinations" work: the same textbook fact yields
dozens of *different* solved problems, each still anchored to its source page.

`planned(...)` keeps the not-yet-implemented algorithms visible (audit trail),
so the 20-algorithms-per-subject target is tracked instead of forgotten.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from itemgen.contracts import Item

Builder = Callable[..., Item]

_CATALOG: dict[str, dict[str, "Algorithm"]] = {}
_PLANNED: dict[str, list[str]] = {}
_LOADED: set[str] = set()


@dataclass(frozen=True)
class Algorithm:
    """One subject-specific question algorithm."""

    code: str
    subject: str
    name: str
    difficulty: str
    builder: Builder
    param_grid: tuple[dict, ...] = field(default_factory=tuple)
    validator: Callable[[Item], str] | None = None
    competence: str = ""
    formats: tuple[str, ...] = ("mcq4",)

    def params(self) -> tuple[dict, ...]:
        return self.param_grid or ({},)


def algorithm(code: str, subject: str, name: str, difficulty: str = "medium",
              param_grid: Iterable[dict] = (), competence: str = "",
              formats: tuple[str, ...] = ("mcq4",)):
    """Register a builder as `code` for `subject`."""

    def decorate(builder: Builder) -> Builder:
        if code in _CATALOG.setdefault(subject, {}):
            raise ValueError(f"algoritm allaqachon ro'yxatda: {code}")
        _CATALOG[subject][code] = Algorithm(
            code=code, subject=subject, name=name, difficulty=difficulty,
            builder=builder, param_grid=tuple(param_grid), competence=competence,
            formats=formats,
            validator=getattr(builder, "validator", None),
        )
        return builder

    return decorate


def attach_validator(*algorithm_codes: str):
    """Declare the independent answer checker for already registered algorithms."""

    def decorate(validator: Callable[[Item], str]) -> Callable[[Item], str]:
        for subject, entries in _CATALOG.items():
            for code in algorithm_codes:
                if code in entries:
                    current = entries[code]
                    entries[code] = Algorithm(
                        code=current.code, subject=current.subject, name=current.name,
                        difficulty=current.difficulty, builder=current.builder,
                        param_grid=current.param_grid, validator=validator,
                        competence=current.competence, formats=current.formats)
        return validator

    return decorate


def planned(subject: str, *names: str) -> None:
    """Algorithms promised for the subject but not implemented yet."""
    _PLANNED.setdefault(subject, []).extend(names)


def algorithms_for(subject: str) -> list[Algorithm]:
    return [entry for _code, entry in sorted(_CATALOG.get(subject, {}).items())]


def all_algorithms() -> dict[str, list[Algorithm]]:
    return {subject: algorithms_for(subject) for subject in sorted(_CATALOG)}


def planned_for(subject: str) -> list[str]:
    return list(_PLANNED.get(subject, []))


def load_all() -> None:
    """Import every subject module in `itemgen/subjects/` (catalog `--list`)."""
    import importlib
    import pkgutil

    import itemgen.subjects as subjects_pkg

    for module in pkgutil.iter_modules(subjects_pkg.__path__):
        if module.name.startswith("_"):
            continue
        importlib.import_module(f"itemgen.subjects.{module.name}")


def load_subject(subject: str) -> None:
    """Import the subject module (if any) and always add the structure shapes.

    Memoised: the structure layers (topic/matching/facts) scan every topic of the
    subject, which costs seconds; a production run calls this once per unit.
    """
    import importlib

    if subject in _LOADED:
        return
    module = f"itemgen.subjects.{subject.replace('-', '_')}"
    try:
        importlib.import_module(module)
    except ModuleNotFoundError:
        pass

    from itemgen import facts, matching, topics
    from itemgen.matching import Pair

    if topics.register_subject(subject):
        facts.register_subject(subject)
        # Facts carry a real book/page; topic sentences are the fallback for
        # subjects without a facts layer.
        fact_pairs = [Pair(name=fact.name, statement=fact.statement, book=fact.book,
                           page=fact.page, grade=fact.grade)
                      for fact in facts.facts_for(subject)]
        topic_pairs = [Pair(name=term, statement=sentence, book=book, page=page, grade=grade)
                       for term, sentence, book, page, grade in topics.name_pairs(subject)]
        matching.register_subject(subject, pairs=(fact_pairs + topic_pairs) or None)
    elif not facts.register_subject(subject) and not algorithms_for(subject):
        raise ValueError(
            f"{subject}: na algoritm moduli, na mavzu/fakt topildi ? "
            f"content/{subject} strukturasini tekshiring")
    _LOADED.add(subject)
