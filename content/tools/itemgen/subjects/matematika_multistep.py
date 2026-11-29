"""Multi-step matematika: word problems that need two or three decisions.

The single-step builders (`matematika-01..30`) each apply one rule, so a bank made
only of them reads like a drill. These algorithms keep the same contract — the
answer is recomputed from the tags, three declared misconception paths, real
textbook evidence — but the solution takes several steps before the final number.

Covered competencies:

    matematika-31  o'rtacha tezlik (ikki qismli yo'l, vaqt bo'yicha o'rtacha)
    matematika-32  ketma-ket ikki chegirma (foiz ustiga foiz)
    matematika-33  birgalikdagi ish (koshiy unumdorlik)
"""
from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.contracts import Item, ItemError  # noqa: E402
from itemgen.evidence import evidence_for, grade_from_book  # noqa: E402
from itemgen.registry import algorithm, attach_validator  # noqa: E402

SUBJECT = "matematika"
GRID = ({"level": "medium"}, {"level": "hard"})


def _fmt(value) -> str:
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
    return str(value)


def _options(answer: str, wrong: list[str], rng) -> tuple[tuple[str, ...], int]:
    unique: dict[str, None] = {}
    for candidate in wrong:
        if candidate != answer and candidate not in unique:
            unique[candidate] = None
    if len(unique) < 3:
        raise ItemError("matematika-multistep: uchta mustaqil xato variant kerak")
    target = Fraction(answer)
    ranked = sorted(unique, key=lambda text: (abs(Fraction(text) - target), text))
    picked = ranked[:3]
    options = [answer, *picked]
    rng.shuffle(options)
    return tuple(options), options.index(answer)


def _item(code: str, question: str, answer: str, wrong: list[str], rng, explanation: str,
          keywords, tags: tuple[str, ...], difficulty: str = "hard") -> Item:
    options, index = _options(answer, wrong, rng)
    evidence = evidence_for(SUBJECT, keywords, allow_fallback=True)
    if len(explanation) < 40:
        explanation = f"{explanation} Manba: {evidence.book}, {evidence.page}-bet."
    return Item(subject=SUBJECT, algorithm=code, grade=grade_from_book(evidence.book),
                question=question, options=options, answer_index=index,
                explanation=explanation, evidence=evidence, difficulty=difficulty,
                topic=evidence.book, seed="", tags=tags)


@algorithm("matematika-31", SUBJECT, "O'rtacha tezlik (ikki qismli yo'l)", "hard", GRID,
           competence="algebra.average_speed")
def average_speed(rng, level="hard"):
    for _ in range(12):
        v1 = rng.choice((40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100))
        t1 = rng.choice((2, 3, 4))
        v2 = rng.choice((25, 30, 35, 40, 45, 50, 60, 75, 90, 100, 110))
        t2 = rng.choice((2, 3, 6))
        distance = v1 * t1 + v2 * t2
        total_time = t1 + t2
        answer = Fraction(distance, total_time)
        if answer.denominator == 1:
            break
    question = (f"Avtomobil {v1} km/soat tezlik bilan {t1} soat, so'ngra {v2} km/soat "
                f"tezlik bilan {t2} soat yurdi. Uning butun yo'ldagi o'rtacha tezligini toping.")
    wrong = [
        str(v1 + v2),
        str(v1),
        str(v2),
        str(abs(v1 - v2) or 1),
    ]
    return _item("matematika-31", question, _fmt(answer), wrong, rng,
                 f"Umumiy yo'l {v1}·{t1} + {v2}·{t2} = {distance} km, umumiy vaqt "
                 f"{t1}+{t2} = {total_time} soat, o'rtacha tezlik {distance}/{total_time}.",
                 ("o'rtacha tezlik", "tezlik"), (f"avg={v1},{t1},{v2},{t2}",))


@algorithm("matematika-32", SUBJECT, "Ketma-ket ikki chegirma (foiz)", "hard", GRID,
           competence="algebra.chained_percent")
def chained_discount(rng, level="hard"):
    first, second = rng.choice((
        (10, 20), (20, 10), (15, 20), (25, 20), (30, 10), (5, 15), (10, 10),
        (20, 25), (40, 10), (35, 20), (12, 25), (15, 30), (25, 12), (8, 22),
        (18, 15), (22, 18), (45, 20), (50, 10), (30, 30), (5, 25),
    ))
    for _ in range(40):
        price = rng.randrange(50_000, 900_001, 10_000)
        after_first = price * (100 - first) // 100
        if after_first * (100 - second) % 100 == 0:
            break
    answer = after_first * (100 - second) // 100
    question = (f"Telefon narxi {price} so'm edi. Avval {first}%, so'ngra qolgan narxdan "
                f"{second}% chegirma qilindi. Telefonning oxirgi narxi qancha?")
    wrong = [
        str(price * (100 - first - second) // 100),
        str(after_first),
        str(price * (100 - second) // 100),
        str(after_first * (100 - first) // 100),
    ]
    return _item("matematika-32", question, str(answer), wrong, rng,
                 f"Birinchi chegirmadan keyin {price}·{100 - first}/100 = {after_first} so'm, "
                 f"ikkinchisidan keyin {after_first}·{100 - second}/100 = {answer} so'm. "
                 f"Foizlarni qo'shib bo'lmaydi.",
                 ("chegirma", "foiz"), (f"disc={price},{first},{second}",))


@algorithm("matematika-33", SUBJECT, "Birgalikdagi ish", "hard", GRID,
           competence="algebra.work_together")
def work_together(rng, level="hard"):
    pairs = [(a, b) for a in range(2, 61) for b in range(2, 61)
             if a != b and (a * b) % (a + b) == 0]
    days_a, days_b = rng.choice(pairs)
    answer = Fraction(days_a * days_b, days_a + days_b)
    question = (f"Birinchi ishchi ishni {days_a} kunda, ikkinchisi {days_b} kunda bajaradi. "
                f"Ikkalasi birgalikda bu ishni necha kunda bajaradi?")
    wrong = [
        str(days_a + days_b),
        str(days_a * days_b),
        str(max(days_a, days_b)),
        str(min(days_a, days_b)),
    ]
    return _item("matematika-33", question, _fmt(answer), wrong, rng,
                 f"Bir kunda ikkalasi 1/{days_a} + 1/{days_b} ish bajaradi, demak butun ish "
                 f"{days_a}·{days_b}/({days_a}+{days_b}) kunda tugaydi.",
                 ("birgalikda", "ish"), (f"work={days_a},{days_b}",))


@attach_validator("matematika-31", "matematika-32", "matematika-33")
def validate_multistep(item: Item) -> str:
    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    if item.algorithm == "matematika-31":
        v1, t1, v2, t2 = (int(part) for part in tags["avg"].split(","))
        return _fmt(Fraction(v1 * t1 + v2 * t2, t1 + t2))
    if item.algorithm == "matematika-32":
        price, first, second = (int(part) for part in tags["disc"].split(","))
        return str(price * (100 - first) // 100 * (100 - second) // 100)
    if item.algorithm == "matematika-33":
        days_a, days_b = (int(part) for part in tags["work"].split(","))
        return _fmt(Fraction(days_a * days_b, days_a + days_b))
    raise ItemError(f"{item.algorithm}: validator yo'q")


__all__ = ["average_speed", "chained_discount", "work_together", "validate_multistep"]
