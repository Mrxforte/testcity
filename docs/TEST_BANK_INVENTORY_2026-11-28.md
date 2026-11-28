# TestCity question-bank inventory — 2026-11-28

This report describes **repository files**, not production PostgreSQL data.

## A. Actual item-bank files (excluding History)

- `content/matematika/banks/g5-object-pilot-v1.jsonl`: **123** rows, Grade 5, 10 algorithm families, review status `CANDIDATE`.
- `content/matematika/banks/pilot-5-11-candidates.jsonl`: **60** rows, Grades 5, 7, 9, 10, 11, not `VERIFIED`.
- **183 total rows; 183 distinct `subject|grade|normalized question text` keys** across these two files.
- **0 independently approved VERIFIED items** established by the inspected bank manifests.
- The archives `content/tarix/banks/*.ndjson.xz` belong to the old 1.1M History archive and are **excluded** from this 3M target.

## B. Generator reports are not released bank inventory

- There are **22** `content/<subject>/generated/report.json` files.
- Sum of their `produced` metadata fields: **67,271**.
- The repository tree does **not** include corresponding full `generated/items.jsonl` data for those subject reports; it includes sample files.
- These metadata counts are **not proof** that 67,271 distinct, valid, persisted or independently verified questions are available.
- Reports may count generated attempts before post-generation grade-budget filtering or cite an earlier local run. Never add them to the 183 bank records without inspecting full output and cross-deduplicating.

## C. Source representations are NOT tests

- 219 `books/*/knowledge/quiz_items.jsonl` files and 250 `knowledge/seeds.jsonl` files were discovered in the repo tree. They contain both raw textbook problems and generated candidate seeds; many textbook problems have an empty answer.
- Source facts, knowledge graph entities, and draft seed templates do not enter verified test totals.
- GitHub cannot establish how many questions currently exist in the deployed database, because no live database count was queried.

## D. 30 production rounds

- Target: **3,000,000 unique VERIFIED tasks** across school and certificate tracks; History excluded.
- **30 rounds** of **100,000 verified items**, each in 20 independent **5,000-item** compressed shards.
- School (non-History): 23 rounds = **2,300,000**.
- Certification/test preparation: 7 rounds = **700,000** across IELTS, CEFR-aligned, TOEFL, SAT, national certificate, DTM, attestation (some mixed-track rounds).
- All rounds remain `PLANNED`. Round 01 contains no reviewed 100k bank yet.
- **Outstanding verified goal: 3,000,000**.

## E. Nonnegotiable quality/release gates

1. Every question has an evidence-linked source object, correct grade/book, actual chapter/topic and subject-specific registered direction code (filters).
2. Concrete worked answer and source excerpt: exact textbook page, authentic rule/formula/definition, why correct and why the selected alternative fails.
3. No superficial `darslikda berilgan` explanations or prompts, no broken OCR fragments, no near-duplicate question paraphrases.
4. Four choices in the same units/semantic class and comparable language length; no one-word answer against three paragraph alternatives.
5. Wrong numeric/year choices follow subject-specific documented misconceptions and historically/quantitatively plausible ranges; never blanket `±3 years` or `±15 numbers` across every topic.
6. Matching `1-C, 2-A, ...`, chronology, claim combinations and cause/effect are general reasoning formats, **not foreign-certificate-only**.
7. Independent symbolic/factual checking, de-duplication, complete topic/direction coverage audit and editorial review before `VERIFIED`.
8. Writing/speaking assessment tasks have original passages/audio and rubrics, not fake MCQ answer keys.

Tools:
- `content/tools/itemgen/premium_quality.py`
- `content/tools/itemgen/source_integrity.py`
- `content/tools/audit_premium_bank.py`
- `content/tools/audit_question_coverage.py`
- `content/tools/build_question_bank.py --premium-release`
- `content/tools/validate_bank_schedule.py`

The 100k-batch release cannot be certified until all checks pass. Quality takes precedence over claimed quantity.
