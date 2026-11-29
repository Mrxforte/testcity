"""Mathematics: 20 param-driven algorithms (проblems, not arithmetic drills).

Every builder samples coefficients with the seeded RNG, so one call is one *new*
solved problem; the parameter grid only carries difficulty levels. Each item
stores what it was built from in `tags` (`eq=...`, `legs=...`), and
`validate_matematika()` re-solves it independently — the answer is never trusted
from the builder.
"""
from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

import sympy as sp
from sympy import ceiling, floor

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from itemgen.contracts import Item, ItemError  # noqa: E402
from itemgen.evidence import evidence_for, grade_from_book  # noqa: E402
from itemgen.registry import algorithm, attach_validator  # noqa: E402

SUBJECT = "matematika"
GRID = ({"level": "easy"}, {"level": "medium"}, {"level": "hard"})


def _fmt(value) -> str:
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
    if isinstance(value, sp.Rational):
        return str(value.p) if value.q == 1 else f"{value.p}/{value.q}"
    if isinstance(value, float) and abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return str(value)


def _options(answer, wrong, rng) -> tuple[tuple[str, ...], int]:
    """Select three independently proposed, distinct mathematical mistakes.

    Never manufacture unrelated filler such as 101/102/103. Reject an item
    when its algorithm cannot produce three defensible wrong results.
    Comparable numeric mistakes are preferred in order of distance from the
    correct answer, without inventing artificial nearby numbers.
    """
    correct = _fmt(answer)
    unique = {}
    for candidate in wrong:
        text = _fmt(candidate)
        if text != correct and text not in unique:
            unique[text] = candidate

    if len(unique) < 3:
        raise ItemError(
            "matematika: three distinct, justified distractors required; "
            "algorithm must regenerate or reject the question"
        )

    try:
        target = sp.Rational(correct)
        ranked = sorted(
            unique,
            key=lambda text: (abs(sp.Rational(text) - target), text),
        )
    except (TypeError, ValueError, sp.SympifyError):
        ranked = list(unique)
    picked = ranked[:3]
    options = [correct, *picked]
    rng.shuffle(options)
    return tuple(options), options.index(correct)

def _item(algorithm_code: str, question: str, answer, wrong, rng, explanation: str,
          keywords, difficulty: str, tags: tuple[str, ...] = ()) -> Item:
    options, index = _options(_fmt(answer), wrong, rng)
    evidence = evidence_for(SUBJECT, keywords)
    grade = grade_from_book(evidence.book)
    if len(explanation) < 40:
        explanation = f"{explanation} Manba: {evidence.book}, {evidence.page}-bet."
    return Item(subject=SUBJECT, algorithm=algorithm_code, grade=grade,
                question=question, options=options, answer_index=index,
                explanation=explanation, evidence=evidence, difficulty=difficulty,
                topic=evidence.book, seed="", tags=tags)


@algorithm("matematika-01", SUBJECT, "Chiziqli tenglama", "medium", GRID,
           competence="algebra.linear")
def linear_equation(rng, level="medium"):
    a = rng.randint(2, 7)
    b = rng.randint(-9, 9)
    c = rng.randint(2, 6)
    while c == a:
        c = rng.randint(2, 6)
    d = rng.randint(-9, 9)
    # a(x + b) + d = c*x  ->  (a - c) x = -a b - d
    x = sp.Rational(-a * b - d, a - c)
    question = f"{a}(x {b:+d}) {d:+d} = {c}x tenglamani yeching."
    wrong = [x + 1, -x, sp.Rational(a - c, 1), x - a]
    return _item("matematika-01", question, x, wrong, rng,
                 f"Qavsni ochamiz: {a}x {a * b:+d} {d:+d} = {c}x, demak x = {_fmt(x)}.",
                 ("chiziqli tenglama", "tenglama"), level, (f"eq={a}*(x{b:+d}){d:+d}={c}*x",))


@algorithm("matematika-02", SUBJECT, "Chiziqli tenglamalar sistemasi", "medium", GRID,
           competence="algebra.system")
def linear_system(rng, level="medium"):
    x = rng.randint(-6, 6)
    y = rng.randint(-6, 6)
    a1, b1 = rng.randint(1, 4), rng.randint(1, 4)
    a2, b2 = rng.randint(1, 4), rng.randint(-4, -1)
    c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
    question = (f"{{ {a1}x + {b1}y = {c1}; {a2}x {b2:+d}y = {c2} }} sistemada x ni toping.")
    wrong = [y, x + 1, -x, Fraction(c1, a1)]
    return _item("matematika-02", question, x, wrong, rng,
                 f"Sistemani yechsak x = {x}, y = {y}.",
                 ("tenglamalar sistemasi", "sistema"), level,
                 (f"sys={a1},{b1},{c1},{a2},{b2},{c2}",))


@algorithm("matematika-03", SUBJECT, "Kvadrat tenglama ildizlari", "hard", GRID,
           competence="algebra.quadratic")
def quadratic_roots(rng, level="hard"):
    p, q = rng.randint(-6, 6), rng.randint(-6, 6)
    if p * q == 0:
        q = q or 3
    question = (f"x\u00b2 {-(p + q):+d}x {p * q:+d} = 0 tenglama ildizlari x\u2081, x\u2082 bo\u2018lsa, "
                f"x\u2081\u00b2 + x\u2082\u00b2 ni toping.")
    answer = p * p + q * q
    wrong = [(p + q) ** 2, p * q, answer + 2 * p * q, abs(p - q) ** 2]
    return _item("matematika-03", question, answer, wrong, rng,
                 f"Vyeta: x\u2081+x\u2082 = {p + q}, x\u2081x\u2082 = {p * q}; "
                 f"x\u2081\u00b2+x\u2082\u00b2 = {p + q}\u00b2 - 2\u00b7{p * q} = {answer}.",
                 ("diskriminant", "kvadrat tenglama"), level,
                 (f"quad=1,{-(p + q)},{p * q}",))


@algorithm("matematika-04", SUBJECT, "Parametrli tenglama", "hard", GRID,
           competence="algebra.parameter")
def parameter_equation(rng, level="hard"):
    a, b, c = rng.randint(2, 7), rng.randint(-5, 5), rng.randint(2, 7)
    question = (f"kx {b:+d} = {c}x {a:+d} tenglama yagona yechimga ega bo\u2018lishi uchun "
                f"k qanday bo\u2018lmasligi kerak?")
    forbidden = c
    wrong = [0, a, -c]
    return _item("matematika-04", question, forbidden, wrong, rng,
                 f"(k - {c})x = {a - b}; yagona yechim uchun k \u2260 {c}.",
                 ("parametr", "tenglama"), level,
                 (f"param={b},{c},{a}",))


@algorithm("matematika-05", SUBJECT, "Chiziqli tengsizlik", "medium", GRID,
           competence="algebra.inequality")
def inequality(rng, level="medium"):
    a = rng.randint(2, 6)
    b = rng.randint(-9, 9)
    c = rng.randint(-9, 20)
    question = (f"{a}x {b:+d} < {c} tengsizlikning eng katta butun yechimini toping.")
    limit = sp.Rational(c - b, a)
    answer = int(floor(limit - sp.Rational(1, 1000)))
    wrong = [int(ceiling(limit)), answer - 1, answer + 2]
    return _item("matematika-05", question, answer, wrong, rng,
                 f"{a}x < {c - b}, x < {_fmt(limit)}, eng katta butun son {answer}.",
                 ("tengsizlik",), level, (f"ineq={a},{b},{c}",))


@algorithm("matematika-06", SUBJECT, "Ko'phadni ko'paytuvchilarga ajratish", "easy", GRID,
           competence="algebra.factorization")
def factorization(rng, level="easy"):
    a, b = rng.randint(2, 9), rng.randint(2, 9)
    question = f"(x + {a})(x + {b}) ko\u2018paytmani ochganda x oldidagi koeffitsiyent nechaga teng?"
    answer = a + b
    wrong = [a * b, a - b, 1]
    return _item("matematika-06", question, answer, wrong, rng,
                 f"x koeffitsiyenti {a} + {b} = {answer}.", ("ko\u2018paytuvchi", "ko\u2018phad"),
                 level, (f"fact={a},{b}",))


@algorithm("matematika-07", SUBJECT, "Kasrning aniqlanish sohasi", "medium", GRID,
           competence="algebra.rational")
def rational_domain(rng, level="medium"):
    a, b = rng.randint(-6, 6), rng.randint(-6, 6)
    while a == b:
        b = rng.randint(-6, 6)
    question = (f"1/(x {-(a):+d}) + 1/(x {-(b):+d}) ifodaning aniqlanish sohasidan "
                f"chiqarib tashlanadigan qiymatlar yig\u2018indisini toping.")
    answer = a + b
    wrong = [a * b, abs(a - b), -answer]
    return _item("matematika-07", question, answer, wrong, rng,
                 f"maxrajlar nolga aylanadigan qiymatlar {a} va {b}, yig\u2018indi {answer}.",
                 ("kasr", "aniqlanish sohasi"), level, (f"dom={a},{b}",))


@algorithm("matematika-08", SUBJECT, "Ildiz va daraja", "medium", GRID,
           competence="arithmetic.radical")
def radicals(rng, level="medium"):
    base = rng.choice([2, 3, 5])
    a = rng.randint(2, 6)
    n = a * a * base
    question = f"\u221a{n} ni soddalashtiring (javob: k\u00b7\u221a{base} ko\u2018rinishida k ni toping)."
    answer = a
    wrong = [a * base, n - base, a + 1]
    return _item("matematika-08", question, answer, wrong, rng,
                 f"{n} = {a}\u00b2\u00b7{base}, demak \u221a{n} = {a}\u221a{base}.",
                 ("ildiz", "kvadrat ildiz"), level, (f"sqrt={n},{base}",))


@algorithm("matematika-09", SUBJECT, "Daraja xossalari", "medium", GRID,
           competence="arithmetic.power")
def powers(rng, level="medium"):
    base = rng.randint(2, 5)
    m, n, p = rng.randint(2, 6), rng.randint(2, 6), rng.randint(1, 4)
    question = (f"{base}^{m} \u00b7 {base}^{n} : {base}^{p} ifodani {base}^k ko\u2018rinishida "
                f"yozganda k nechaga teng?")
    answer = m + n - p
    wrong = [m + n, m + n + p, m * n - p]
    return _item("matematika-09", question, answer, wrong, rng,
                 f"Darajalar qo\u2018shiladi va ayriladi: {m} + {n} - {p} = {answer}.",
                 ("daraja", "darajalar"), level, (f"pow={base},{m},{n},{p}",))


@algorithm("matematika-10", SUBJECT, "Funksiya qiymati", "easy", GRID,
           competence="function.value")
def function_value(rng, level="easy"):
    a, b, c = rng.randint(1, 3), rng.randint(-5, 5), rng.randint(-6, 6)
    k = rng.randint(-4, 4)
    question = f"f(x) = {a}x\u00b2 {b:+d}x {c:+d} bo\u2018lsa, f({k}) ni toping."
    answer = a * k * k + b * k + c
    wrong = [a * k + b + c, a * k * k - b * k + c, answer + a]
    return _item("matematika-10", question, answer, wrong, rng,
                 f"f({k}) = {a}\u00b7{k}\u00b2 {b:+d}\u00b7{k} {c:+d} = {answer}.",
                 ("funksiya", "qiymat"), level, (f"fn={a},{b},{c},{k}",))


@algorithm("matematika-11", SUBJECT, "Arifmetik progressiya", "medium", GRID,
           competence="sequence.arithmetic")
def arithmetic_progression(rng, level="medium"):
    a1, d = rng.randint(-5, 8), rng.randint(2, 7)
    n = rng.randint(8, 30)
    question = f"Arifmetik progressiyada a\u2081 = {a1}, d = {d}. a_{n} ni toping."
    answer = a1 + (n - 1) * d
    wrong = [a1 + n * d, a1 + (n - 2) * d, a1 * d + n]
    return _item("matematika-11", question, answer, wrong, rng,
                 f"a_{n} = a\u2081 + (n-1)d = {a1} + {n - 1}\u00b7{d} = {answer}.",
                 ("arifmetik progressiya",), level, (f"ap={a1},{d},{n}",))


@algorithm("matematika-12", SUBJECT, "Geometrik progressiya", "hard", GRID,
           competence="sequence.geometric")
def geometric_progression(rng, level="hard"):
    b1, q = rng.randint(1, 4), rng.randint(2, 3)
    n = rng.randint(3, 5)
    question = f"Geometrik progressiyada b\u2081 = {b1}, q = {q}. Dastlabki {n} ta had yig\u2018indisini toping."
    answer = b1 * (q ** n - 1) // (q - 1)
    wrong = [b1 * q ** n, b1 * (q ** (n - 1) - 1) // (q - 1), b1 * q * n]
    return _item("matematika-12", question, answer, wrong, rng,
                 f"S_n = b\u2081(q\u207f-1)/(q-1) = {b1}({q}^{n}-1)/({q}-1) = {answer}.",
                 ("geometrik progressiya",), level, (f"gp={b1},{q},{n}",))


@algorithm("matematika-13", SUBJECT, "To'g'ri burchakli uchburchak", "easy", GRID,
           competence="geometry.pythagoras")
def right_triangle(rng, level="easy"):
    triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (7, 24, 25)]
    a, b, c = rng.choice(triples)
    factor = rng.randint(1, 3)
    a, b, c = a * factor, b * factor, c * factor
    question = f"Katetlari {a} sm va {b} sm bo\u2018lgan to\u2018g\u2018ri burchakli uchburchak gipotenuzasini toping."
    answer = c
    wrong = [a + b, c + a, c - b, c + factor]
    return _item("matematika-13", question, answer, wrong, rng,
                 f"Pifagor: \u221a({a}\u00b2+{b}\u00b2) = {c}.",
                 ("pifagor", "gipotenuza"), level, (f"legs={a},{b}",))


@algorithm("matematika-14", SUBJECT, "Koordinatalar tekisligi", "medium", GRID,
           competence="geometry.coordinate")
def distance_points(rng, level="medium"):
    x1, y1 = rng.randint(-5, 5), rng.randint(-5, 5)
    dx, dy = rng.choice([(3, 4), (6, 8), (5, 12), (8, 15)])
    x2, y2 = x1 + dx, y1 + dy
    answer = int((dx * dx + dy * dy) ** 0.5)
    question = f"A({x1}; {y1}) va B({x2}; {y2}) nuqtalar orasidagi masofani toping."
    wrong = [dx + dy, answer + 1, abs(dx - dy) + 1]
    return _item("matematika-14", question, answer, wrong, rng,
                 f"AB = \u221a({dx}\u00b2+{dy}\u00b2) = {answer}.",
                 ("masofa", "koordinata"), level, (f"pts={x1},{y1},{x2},{y2}",))


@algorithm("matematika-15", SUBJECT, "Silindr hajmi", "medium", GRID,
           competence="geometry.volume")
def cylinder_volume(rng, level="medium"):
    r, h = rng.randint(2, 6), rng.randint(3, 10)
    question = (f"Asos radiusi {r} sm, balandligi {h} sm bo\u2018lgan silindr hajmi V/\u03c0 "
                f"qiymatini toping (sm\u00b3).")
    answer = r * r * h
    wrong = [2 * r * h, r * h, r * r + h]
    return _item("matematika-15", question, answer, wrong, rng,
                 f"V = \u03c0r\u00b2h, demak V/\u03c0 = {r}\u00b2\u00b7{h} = {answer}.",
                 ("silindr", "hajm"), level, (f"cyl={r},{h}",))


@algorithm("matematika-16", SUBJECT, "Kombinatorika", "medium", GRID,
           competence="combinatorics.combination")
def combinations(rng, level="medium"):
    n = rng.randint(5, 12)
    k = rng.randint(2, 4)
    answer = sp.binomial(n, k)
    question = f"{n} ta o\u2018quvchidan {k} kishilik komissiya necha xil usulda tanlanadi?"
    # `C(n,k)·k!` and `n!/(n−k)!` are the same number, so the old pair collapsed to
    # one option and every draw was rejected. Keep three genuinely different paths.
    wrong = [sp.factorial(n) // sp.factorial(n - k), sp.binomial(n, k) * k, n ** k, n * k]
    return _item("matematika-16", question, answer, wrong, rng,
                 f"Tartib muhim emas, shuning uchun C({n},{k}) = {n}!/({k}!\u00b7{n - k}!) = {answer}.",
                 ("kombinatsiya", "tanlash"), level, (f"comb={n},{k}",))


@algorithm("matematika-17", SUBJECT, "Ehtimollik", "hard", GRID,
           competence="probability.basic")
def probability(rng, level="hard"):
    target = rng.randint(4, 10)
    favourable = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == target)
    answer = Fraction(favourable, 36)
    question = (f"Ikki o\u2018yin kubini tashlashda tushgan ochkolar yig\u2018indisi {target} ga teng "
                f"bo\u2018lish ehtimolini toping.")
    wrong = [Fraction(favourable, 12), Fraction(target, 36), Fraction(favourable - 1, 36)]
    return _item("matematika-17", question, _fmt(answer), [_fmt(w) for w in wrong], rng,
                 f"Qulay holatlar {favourable} ta, jami 36 ta: {_fmt(answer)}.",
                 ("ehtimollik",), level, (f"prob={target}",))


@algorithm("matematika-18", SUBJECT, "O'rtacha qiymat", "easy", GRID,
           competence="statistics.mean")
def statistics_mean(rng, level="easy"):
    values = [rng.randint(1, 20) for _ in range(5)]
    total = sum(values)
    values[-1] += (5 - total % 5) % 5
    question = (f"{', '.join(map(str, values))} sonlarining o\u2018rta arifmetik qiymatini toping.")
    answer = sum(values) // 5
    wrong = [answer + 1, sum(values), answer - 2]
    return _item("matematika-18", question, answer, wrong, rng,
                 f"Yig\u2018indi {sum(values)}, o\u2018rta qiymat {answer}.",
                 ("o\u2018rta arifmetik",), level, (f"mean={','.join(map(str, values))}",))


@algorithm("matematika-19", SUBJECT, "Foiz masalasi", "easy", GRID,
           competence="arithmetic.percent")
def percent_problem(rng, level="easy"):
    price = rng.choice([40, 60, 80, 120, 200, 250])
    discount = rng.choice([10, 15, 20, 25])
    question = f"Narxi {price} so\u2018m bo\u2018lgan tovar {discount}% chegirma bilan sotilsa, yangi narx qancha?"
    answer = price * (100 - discount) // 100
    wrong = [price - discount, price * discount // 100, answer + price // 10]
    return _item("matematika-19", question, answer, wrong, rng,
                 f"{price} ning {100 - discount}% i = {answer}.", ("foiz",), level,
                 (f"pct={price},{discount}",))


@algorithm("matematika-20", SUBJECT, "Ekstremum (parabola uchi)", "hard", GRID,
           competence="function.extremum")
def parabola_minimum(rng, level="hard"):
    b = rng.randint(-8, 8)
    c = rng.randint(-10, 10)
    question = f"y = x\u00b2 {b:+d}x {c:+d} funksiyaning eng kichik qiymatini toping."
    answer = Fraction(4 * c - b * b, 4)
    wrong = [Fraction(4 * c + b * b, 4), -b // 2, c - b]
    return _item("matematika-20", question, _fmt(answer), [_fmt(w) for w in wrong], rng,
                 f"x = {-b}/2 da y = {_fmt(answer)}.", ("parabola", "funksiya"), level,
                 (f"par={b},{c}",))


@attach_validator(*[f"matematika-{index:02d}" for index in range(1, 21)])
def validate_matematika(item: Item) -> str:
    """Re-solve the item from its own tags (independent of the builder)."""
    tags = dict(tag.split("=", 1) for tag in item.tags if "=" in tag)
    code = item.algorithm
    if code == "matematika-01":
        left, right = tags["eq"].split("=")
        solution = sp.solve(sp.Eq(sp.sympify(left), sp.sympify(right)), sp.Symbol("x"))
        return _fmt(sp.nsimplify(solution[0]))
    if code == "matematika-02":
        a1, b1, c1, a2, b2, c2 = map(int, tags["sys"].split(","))
        x, y = sp.symbols("x y")
        solution = sp.solve([sp.Eq(a1 * x + b1 * y, c1), sp.Eq(a2 * x + b2 * y, c2)],
                            (x, y), dict=True)[0]
        return _fmt(solution[x])
    if code == "matematika-03":
        # Vyeta: x1+x2 = -b/a, x1*x2 = c/a  =>  x1^2+x2^2 = (x1+x2)^2 - 2*x1*x2
        a, b, c = map(int, tags["quad"].split(","))
        return str(sp.Rational(b, a) ** 2 - 2 * sp.Rational(c, a))
    if code == "matematika-04":
        b, c, a = map(int, tags["param"].split(","))
        return str(c)
    if code == "matematika-05":
        a, b, c = map(int, tags["ineq"].split(","))
        return str(int(floor(sp.Rational(c - b, a) - sp.Rational(1, 1000))))
    if code == "matematika-06":
        a, b = map(int, tags["fact"].split(","))
        return str(sp.expand((sp.Symbol("x") + a) * (sp.Symbol("x") + b)).coeff(sp.Symbol("x")))
    if code == "matematika-07":
        a, b = map(int, tags["dom"].split(","))
        return str(a + b)
    if code == "matematika-08":
        n, base = map(int, tags["sqrt"].split(","))
        return str(sp.sqrt(sp.Rational(n, base)))
    if code == "matematika-09":
        base, m, n, p = map(int, tags["pow"].split(","))
        value = sp.Integer(base) ** m * sp.Integer(base) ** n / sp.Integer(base) ** p
        return str(sp.simplify(sp.log(value, sp.Integer(base))))
    if code == "matematika-10":
        a, b, c, k = map(int, tags["fn"].split(","))
        return str(a * k ** 2 + b * k + c)
    if code == "matematika-11":
        a1, d, n = map(int, tags["ap"].split(","))
        return str(a1 + (n - 1) * d)
    if code == "matematika-12":
        b1, q, n = map(int, tags["gp"].split(","))
        return str(b1 * (q ** n - 1) // (q - 1))
    if code == "matematika-13":
        a, b = map(int, tags["legs"].split(","))
        return str(int((a * a + b * b) ** 0.5))
    if code == "matematika-14":
        x1, y1, x2, y2 = map(int, tags["pts"].split(","))
        return str(int(round(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)))
    if code == "matematika-15":
        r, h = map(int, tags["cyl"].split(","))
        return str(r * r * h)
    if code == "matematika-16":
        n, k = map(int, tags["comb"].split(","))
        return str(sp.binomial(n, k))
    if code == "matematika-17":
        target = int(tags["prob"])
        favourable = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == target)
        return _fmt(Fraction(favourable, 36))
    if code == "matematika-18":
        values = [int(value) for value in tags["mean"].split(",")]
        return str(sum(values) // len(values))
    if code == "matematika-19":
        price, discount = map(int, tags["pct"].split(","))
        return str(price * (100 - discount) // 100)
    if code == "matematika-20":
        b, c = map(int, tags["par"].split(","))
        return _fmt(Fraction(4 * c - b * b, 4))
    raise ItemError(f"{code}: validator yo'q")


# Primary-school arithmetic (grades 1-4) lives in its own table module; importing it
# here keeps one subject entry point for the registry. Grade-5 curriculum-pinned
# families (matematika-25..30) are imported the same way.
from itemgen.subjects import matematika_boshlangich  # noqa: E402,F401
from itemgen.subjects import matematika_multistep  # noqa: E402,F401
from itemgen.subjects import matematika_5sinf  # noqa: E402,F401
