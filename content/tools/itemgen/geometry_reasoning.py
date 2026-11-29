"""Geometry and technical-drawing reasoning families, inspired by Tarix Ustoz.

These are exact synthetic geometry problems, NOT fake textbook citations.
The caller must provide real chapter/topic/page evidence (from the same grade).
Each family supports several genuine reasoning operations rather than just
rewording a single MCQ. Numeric distractors are mathematical misconceptions.

Generates CANDIDATE Item records only; independent editorial and source QA
is required before promotion to VERIFIED or production tickets.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from random import Random

from itemgen.contracts import Evidence, Item, ItemError, validate_item

SUBJECTS = ("matematika", "chizmachilik")
GEOMETRY_FAMILIES = (
    "RECTANGLE_AREA", "RECTANGLE_PERIMETER", "RECTANGLE_MISSING_SIDE",
    "RECTANGLE_COMPARISON",
    "PRISM_VOLUME", "PRISM_SURFACE_AREA", "PRISM_MISSING_HEIGHT",
    "ORTHOGRAPHIC_FRONT", "ORTHOGRAPHIC_TOP", "ORTHOGRAPHIC_SIDE",
    "PRISM_PROJECTION_REASONING",
)
SHAPES = ("rectangle", "rectangular_prism")


@dataclass(frozen=True)
class Rectangle:
    width: int
    height: int

    def __post_init__(self):
        if min(self.width, self.height) <= 0 or self.width == self.height:
            raise ValueError("Use a non-square rectangle with positive sides")

    @property
    def area(self) -> int:
        return self.width * self.height

    @property
    def perimeter(self) -> int:
        return 2 * (self.width + self.height)


@dataclass(frozen=True)
class Prism:
    width: int
    depth: int
    height: int

    def __post_init__(self):
        if len({self.width, self.depth, self.height}) != 3 or min(
            self.width, self.depth, self.height
        ) <= 0:
            raise ValueError("Use three positive, distinct edge lengths")

    @property
    def volume(self) -> int:
        return self.width * self.depth * self.height

    @property
    def surface(self) -> int:
        return 2 * (self.width * self.depth + self.width * self.height
                    + self.depth * self.height)

    def view(self, direction: str) -> tuple[int, int]:
        if direction == "front":
            return self.width, self.height
        if direction == "top":
            return self.width, self.depth
        if direction == "side":
            return self.depth, self.height
        raise ValueError("Unsupported view")


def _options(correct: int | str, wrong: list[int | str], rng: Random):
    right = str(correct)
    unique: list[str] = []
    for value in wrong:
        value = str(value)
        if value != right and value not in unique:
            unique.append(value)
    if len(unique) < 3:
        raise ItemError("At least 3 distinct, justified misconceptions required")
    alternatives = [right, *unique[:3]]
    rng.shuffle(alternatives)
    return tuple(alternatives), alternatives.index(right)


def _create(subject: str, family: str, question: str, answer: int | str,
            wrong: list[int | str], explanation: str, evidence: Evidence,
            topic: str, grade: int, rng: Random, tags: tuple[str, ...]) -> Item:
    if subject not in SUBJECTS:
        raise ValueError("Geometry generator is limited to mathematics and drawing")
    if not topic.strip() or grade not in range(5, 12):
        raise ItemError("Actual grade 5..11 and textbook topic are required")
    if not evidence.book or evidence.page < 1 or len(evidence.quote.strip()) < 12:
        raise ItemError("Actual textbook page and quote are required")
    options, index = _options(answer, wrong, rng)
    item = Item(
        subject=subject, algorithm=f"{subject}-geometry-{family.lower()}",
        grade=grade, question=question, options=options, answer_index=index,
        explanation=explanation, evidence=evidence, difficulty="medium",
        topic=topic, competency=f"geometry.{family.lower()}",
        tags=tags,
    )
    validate_item(item, recompute=verify_geometry_item)
    return item


def rectangle_item(
    family: str, rectangle: Rectangle, *,
    subject: str, evidence: Evidence, topic: str, grade: int, seed: int = 0,
) -> Item:
    w, h, a, p = rectangle.width, rectangle.height, rectangle.area, rectangle.perimeter
    rng = Random(seed)
    specs = {
        "RECTANGLE_AREA": (f"Tomonlari {w} sm va {h} sm bo'lgan to'g'ri to'rtburchak yuzini toping.",
                           a, [a+w, a-h, a+h],
                           f"S = {w} × {h} = {a} sm²."),
        "RECTANGLE_PERIMETER": (
            f"Tomonlari {w} sm va {h} sm bo'lgan to'g'ri to'rtburchak perimetrini toping.",
            p, [p+2, p-2, p+4], f"P = 2({w}+{h}) = {p} sm."),
        "RECTANGLE_MISSING_SIDE": (
            f"Yuzi {a} sm² va bir tomoni {w} sm bo'lgan to'g'ri to'rtburchakning ikkinchi tomonini toping.",
            h, [h+1, h-1 if h>1 else h+2, h+3],
            f"Ikkinchi tomon = {a}/{w} = {h} sm."),
        "RECTANGLE_COMPARISON": (
            f"Tomonlari {w} va {h} sm bo'lgan to'g'ri to'rtburchakning yuzi va perimetri son qiymatlari orasidagi farqni toping.",
            abs(a-p), [abs(a-p)+1, abs(a-p)+2, abs(a-p)+3],
            f"S={a}, P={p}; son qiymatlari farqi |S-P|={abs(a-p)}."),
    }
    if family not in specs:
        raise ValueError("Unsupported rectangle family")
    q, right, wrong, explanation = specs[family]
    return _create(subject, family, q, right, wrong, explanation,
                   evidence, topic, grade, rng, (f"rect={w},{h}",))


def prism_item(
    family: str, prism: Prism, *,
    subject: str, evidence: Evidence, topic: str, grade: int, seed: int = 0,
) -> Item:
    w, d, h = prism.width, prism.depth, prism.height
    rng = Random(seed)
    view_label = {"ORTHOGRAPHIC_FRONT": ("front", "old"),
                  "ORTHOGRAPHIC_TOP": ("top", "ust"),
                  "ORTHOGRAPHIC_SIDE": ("side", "yon")}
    if family in view_label:
        direction, label = view_label[family]
        pair = prism.view(direction)
        right = f"{pair[0]} × {pair[1]}"
        others = [prism.view(other) for other in ("front", "top", "side")
                  if other != direction]
        wrong = [f"{a} × {b}" for a, b in others]
        wrong.extend([f"{pair[1]} × {pair[0]}", f"{w+d} × {h}"])
        q = (f"Eni {w} sm, chuqurligi {d} sm, balandligi {h} sm bo'lgan "
             f"to'g'ri burchakli parallelepipedning {label}dan ko'rinadigan "
             f"to'rtburchak o'lchamlari qanday?")
        explanation = f"{label} proyeksiyadagi tomonlar {right} sm."
    elif family == "PRISM_VOLUME":
        right = prism.volume
        wrong = [right+w, right-d, right+h]
        q = f"O'lchamlari {w}, {d}, {h} sm bo'lgan parallelepipedning hajmini toping."
        explanation = f"V={w}×{d}×{h}={right} sm³."
    elif family == "PRISM_SURFACE_AREA":
        right = prism.surface
        wrong = [right+2*w, right-2*d, right+2*h]
        q = f"O'lchamlari {w}, {d}, {h} sm bo'lgan parallelepipedning to'la sirt yuzini toping."
        explanation = f"S=2({w}×{d}+{w}×{h}+{d}×{h})={right} sm²."
    elif family == "PRISM_MISSING_HEIGHT":
        right = h
        wrong = [h+1, h+2, h+3]
        q = f"Hajmi {prism.volume} sm³, asos tomonlari {w} va {d} sm bo'lgan prizmaning balandligini toping."
        explanation = f"h={prism.volume}/({w}×{d})={h} sm."
    elif family == "PRISM_PROJECTION_REASONING":
        right = f"{w} × {d}"
        wrong = [f"{w} × {h}", f"{d} × {h}", f"{w+d} × {h}"]
        q = (f"Parallelepipedning eni {w}, chuqurligi {d}, balandligi {h} sm. "
             "Yuqoridan qaralganda qaysi ikkita o'lcham ko'rinadi?")
        explanation = f"Ustdan qaralganda en va chuqurlik ko'rinadi: {right}."
    else:
        raise ValueError("Unsupported prism family")
    return _create(subject, family, q, right, wrong, explanation,
                   evidence, topic, grade, rng, (f"prism={w},{d},{h}",))


def verify_geometry_item(item: Item) -> str:
    """Recompute the mathematical answer from raw dimensions, independently."""
    tag = dict(t.split("=", 1) for t in item.tags if "=" in t)
    family = item.algorithm.rsplit("-geometry-", 1)[-1].upper()
    if "rect" in tag:
        w, h = map(int, tag["rect"].split(","))
        r = Rectangle(w, h)
        answer = {
            "RECTANGLE_AREA": r.area,
            "RECTANGLE_PERIMETER": r.perimeter,
            "RECTANGLE_MISSING_SIDE": r.height,
            "RECTANGLE_COMPARISON": abs(r.area-r.perimeter),
        }.get(family)
    elif "prism" in tag:
        w, d, h = map(int, tag["prism"].split(","))
        p = Prism(w, d, h)
        answer = {
            "PRISM_VOLUME": p.volume,
            "PRISM_SURFACE_AREA": p.surface,
            "PRISM_MISSING_HEIGHT": h,
            "ORTHOGRAPHIC_FRONT": f"{w} × {h}",
            "ORTHOGRAPHIC_TOP": f"{w} × {d}",
            "ORTHOGRAPHIC_SIDE": f"{d} × {h}",
            "PRISM_PROJECTION_REASONING": f"{w} × {d}",
        }.get(family)
    else:
        raise ItemError("Missing geometric dimensions")
    if answer is None:
        raise ItemError(f"No independent validator for {family}")
    return str(answer)

# History's MATCHING is adapted to independently derived geometry relationships.
# All four options are complete permutations of the same four mathematical pairs.
def geometry_matching_item(
    *, subject: str, evidence: Evidence, topic: str, grade: int, seed: int = 0
) -> Item:
    import itertools
    rng = Random(seed)
    w, d, h = rng.sample(range(3, 13), 3)
    p = Prism(w, d, h)
    labels = [
        "Old proyeksiyaning yuzi",
        "Ust proyeksiyaning yuzi",
        "Yon proyeksiyaning yuzi",
        "Jismning hajmi",
    ]
    values = [w*h, w*d, d*h, p.volume]
    if len(set(values)) != 4:
        raise ItemError("Projection matching requires four distinct results")
    order = rng.sample(range(4), 4)
    shown = [values[i] for i in order]
    right = tuple(order.index(i) for i in range(4))
    candidates = [x for x in itertools.permutations(range(4)) if x != right]
    # Prefer close matching distractors: only swap two linked pairs.
    candidates.sort(key=lambda x: (sum(a != b for a,b in zip(x, right)), x))
    wrong = [", ".join(f"{j+1}-{chr(65+x[j])}" for j in range(4))
             for x in candidates[:3]]
    answer = ", ".join(f"{j+1}-{chr(65+right[j])}" for j in range(4))
    described = "\\n".join(f"{i+1}) {label}" for i, label in enumerate(labels))
    marked = "\\n".join(f"{chr(65+i)}) {value}" for i, value in enumerate(shown))
    return _create(
        subject, "GEOMETRY_MATCHING",
        f"Eni {w}, chuqurligi {d}, balandligi {h} sm. "
        "Proyeksiya va geometrik qiymatlarni moslashtiring:\\n"
        f"{described}\\n{marked}",
        answer, wrong,
        f"Old={w*h}, ust={w*d}, yon={d*h}, hajm={p.volume}. "
        f"To'g'ri juftlash: {answer}.",
        evidence, topic, grade, rng,
        (f"prism={w},{d},{h}", f"matching_order={','.join(map(str, order))}"),
    )


_previous_verify_geometry_item = verify_geometry_item


def verify_geometry_item(item: Item) -> str:
    if item.algorithm.endswith("-geometry-geometry_matching"):
        tags = dict(t.split("=", 1) for t in item.tags if "=" in t)
        w, d, h = map(int, tags["prism"].split(","))
        values = [w*h, w*d, d*h, w*d*h]
        order = list(map(int, tags["matching_order"].split(",")))
        if sorted(order) != [0, 1, 2, 3] or len(set(values)) != 4:
            raise ItemError("Invalid geometry matching inputs")
        mapping = [order.index(i) for i in range(4)]
        return ", ".join(f"{j+1}-{chr(65+mapping[j])}" for j in range(4))
    return _previous_verify_geometry_item(item)
