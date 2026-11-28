# TestCity — 3 million high-quality, SQL-free question bank plan

**Scope:** all eligible non-History subjects, Grades **5–11 only**. The
TarixUstoz 1.1-million History archive is separate and not included.

## Stage 1 — build banks, not databases

The source of truth is `content/<subject>/books/<book>/source` plus the
subject's `PROFILE.json`. Candidate questions live in versioned JSONL files.
Final bank files are compressed `*.ndjson.xz` with integrity manifests and
are imported to the backend only in a *later* server-side phase.

Do not use SQL, SQLite, PostgreSQL or live backend access while producing banks.
Do not commit three million uncompressed questions to Git: archive in reasonable
partitions and retain a small manifest and QA samples.

### Phased targets

1. Pilot: mathematics, one real textbook topic per covered grade (5–11),
   small batches with independent correct-answer checks and manual sample review.
2. Mathematics 5–11: progressively expand topic coverage. Add other disciplines
   only after quality gates prove effective.
3. Extend all eligible subjects with their own 20+ meaningful competency
   algorithms. Aim for **1M** eligible non-History questions.
4. Increase to **2M**, then **3M** only when content diversity, proof/evidence
   and answer checks justify the unique items.
5. Later: import bank archives to TestCity's backend on the deployed server.

**Numbers represent accepted distinct items, not generation attempts.**
Shortfalls must be reported rather than filled with superficial paraphrases.

## Question families

Use the existing history bank as a **quality reference**, not as a generic
algorithm cloned into every discipline. Source implementation:
`Mrxforte/TarixUstoz/testcity/content/tools/generate_questions.py`.

- Single correct-answer MCQ (concept, calculation, applied reasoning).
- **Moslashtirish / matching**: pair 1–4 with A–D and choose the correct
  full permutation. Example:
  A) 1–C, 2–A, 3–D, 4–B
  B) 1–B, 2–C, 3–A, 4–D
  C) 1–D, 2–B, 3–C, 4–A
  D) 1–A, 2–D, 3–B, 4–C
  Only one complete permutation can match the evidence. A visually different
  permutation is *not* enough; each relationship must be source-verifiable.
- Chronological/ordered sequence: choose event/step order, or the ordering
  of a chemical, biological or computational process.
- Cause and effect, assertion/reason, multiple statements (I, II, III),
  classification and comparison.
- Multi-step problem solving and interpretation of original graphs,
  diagrams and tables; package real assets where the stimulus is visual.

### High-quality distractor standards

1. **Choose alternatives from the same semantic class**, chapter and context,
   preferring authentic misconceptions. Not arbitrary unrelated terms.
2. **Year/date options:** use close plausible dates from the relevant period;
   prefer other documented events within the chapter where they are *wrong*
   for the question. Preserve BCE/CE and year/decade/century precision.
   Do not assume that every year within ±5 is automatically false.
3. **Numerical options:** derive near wrong values from identifiable error
   paths (sign mistake, wrong coefficient, rounding, wrong unit, swapped
   variables). Exact mathematical verification must prove each is wrong.
4. **Intervals/date ranges:** use competing ranges of comparable width and
   precision; preserve chronology and period labels. For formulas, ensure
   interval alternatives differ in mathematically meaningful ways.
5. **Option length:** balance syntactic structure and length, avoiding obvious
   clues. Include concise questions and longer passage/case-based questions;
   difficulty is cognitive, not simply text length.
6. **Hard questions** need multiple reasoning steps; do not substitute huge
   numbers, obscure trivia, or excessive verbosity.
7. **Explanations** show why the correct answer is right, and why the nearest
   distractor is wrong. Cite genuine book/topic/page evidence.
8. If two choices are correct, the date is contested, or source data is too
   weak, **reject/quarantine** the question.
9. **Never** assign Grade 5 text to Grade 11 or mix chapters just to inflate
   the question count.
10. Follow the verified specification of applicable school, DTM, national
    certificate or teacher-attestation tasks. Do not label questions as
    official exam questions or reproduce protected material.

## Current working code

- `content/tools/generate_items.py`: subject algorithms and validated
  candidate generation. `--resume` now appends, rather than truncating.
- `content/tools/itemgen/matching.py`: matching/permutation generator.
- `content/tools/itemgen/bank_quality.py`: additional offline gates for
  matching format, date/number plausibility, and excessive option-length clues.
- `content/tools/build_question_bank.py`: partitions existing JSONL into
  5–11 grade, per-book compressed archives, including digest/count manifests.
- `content/matematika/banks/pilot-5-11-candidates.jsonl`: first 60
  **candidate** questions from a prior generated sample; NOT editorially
  verified and NOT the full grade coverage.
- `content/matematika/banks/pilot-manifest.json`: source, grade distribution
  and honest verification status.

### Commands (local/offline)

```bash
# Generate candidate questions; do not use SQL.
python content/tools/generate_items.py --subject matematika --per-algorithm 100

# A NEW output directory per batch ensures old accepted archives are not overwritten.
python content/tools/build_question_bank.py \
  --subject matematika \
  --input content/matematika/generated/items.jsonl \
  --output content/matematika/banks/batch-0001 \
  --batch-size 5000

# Repeat with new output directories for subsequent batches.
python content/tools/generate_items.py --subject matematika --per-algorithm 100 --resume
```

**Known limitations**:
- Source evidence in existing generators is not always proof that a newly
  parameterized problem is textbook-specific; independent solvers and teacher
  review remain necessary.
- Current generator capacity and topic breadth cannot yet justify a claim of
  3M validated questions.
- A normalized structural deduplication pass across *all* batches is still
  required before global totals can be certified.
- The first pilot lacks Grade 6 and Grade 8 items; subsequent pilots must fill
  those curricular gaps.
- The numeric plausibility gates are heuristics and must never replace an
  independent answer solver or a subject expert.

## Promotion rule

Only promote `CANDIDATE -> VERIFIED` after all of: exact-answer validation,
three demonstrably wrong distractors, evidence fit, accurate book/grade/topic
assignment, deduplication, and manual/independent sample QA.
