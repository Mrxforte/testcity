# TestCity non-History subject-by-subject production plan (2026-11-29)

History is explicitly OUT OF SCOPE: never mutate its existing question archive, imports,
verified records, or category logic during this program.

> **Scope correction (2026-11-29):** `content/README.md` lists **31**
> subject directories (219 textbooks): **30 non-History subjects**.
> The ten subjects below are the **currently app-catalog-visible first wave**,
> not all content subjects. The full list lives in
> `content/non_history_subject_inventory.json`. The minimum target is
> **20 genuinely distinct implemented algorithms per subject, i.e. 600
> across 30 subjects**. These are planned counts, not achieved counts.
> The previous 200 `SPEC_ONLY` rows are first-wave specifications;
> the other 20 content subjects require their own domain-specific designs.
> History remains excluded and untouched.

## First-wave order of work

1. matematika
2. ona-tili
3. adabiyot
4. ingliz-tili
5. rus-tili
6. fizika
7. kimyo
8. biologiya
9. geografiya
10. informatika

This is a **work order**, not a claim that all ten banks have already been built.

## Mandatory delivery contract, repeated independently for every subject

1. Audit textbook inventory and grade coverage; use actual book/chapter/topic/page
   identifiers. Never infer the topic solely from a keyword or use another grade's evidence.
2. Audit existing algorithm registry. Require at least 20 **implemented, independently
   meaningfully distinct** competencies per subject, not merely 20 names or paraphrases.
   Create builders, not TODO placeholders, for missing competencies.
3. Give every algorithm its own rules for wrong options: 3 independent,
   subject-appropriate misconception paths and independent correctness checking.
   No arbitrary filler options. When three wrong options cannot be proven,
   reject/regenerate instead of silently relaxing quality.
4. Text alternatives must be parallel in grammar, semantic class and approximate
   length. Numeric alternatives must use compatible units, precision and
   convincing close misconceptions; dates must use historically plausible nearby
   years *only when those years are demonstrably wrong for this question*.
   Never apply a universal fixed ±N rule.
5. Save source object, textbook, chapter, topic, page, direction, algorithm,
   difficulty, correct answer, worked explanation and verification provenance.
   Record CANDIDATE until independent QA passes. CANDIDATE is not VERIFIED.
6. Deduplicate exact and near-duplicate questions, audit topic and competency
   coverage, and quarantine ambiguous, misleading, unsupported or double-correct
   items.
7. Bank must support **topic**, **book**, **subject direction**, **mixed**,
   **DTM**, **national certificate**, **teacher attestation**, and appropriate
   international exam variants, without copying the same item into several banks.
8. Build versioned ticket snapshots with fixed seed, 10/20/30 and configurable
   count where allowed; enforce minimum VERIFIED supply per section, algorithm
   diversity and difficulty targets. Do not replace missing subjects with
   unrelated questions. Score by the current, verified blueprint for that exam.
9. Publish counts separately: generated attempts, CANDIDATE, rejected,
   independently VERIFIED, bank-persisted, and tickets actually assembleable.
10. Before a release, run unit, source integrity, independent answer, filter,
    direction, bank import and ticket-builder tests; examine sampled human QA.

## Specializations

- matematika: algebraic transformations, functions, geometry, combinatorics,
  word problems; symbolic solver and original question substitution.
- ona-tili: pronunciation/orthography, morphology, syntax, punctuation, text
  semantics; errors must be authentic grammatical misconceptions.
- adabiyot: author/work attribution, genre, narrative voice, passage analysis,
  literary devices; cite text passage and keep competing interpretations out.
- ingliz-tili: lexical collocations, morphosyntax, discourse, reading,
  listening; audio/transcripts for listening, rubrics for written responses.
- rus-tili: орфография, морфология, синтаксис, лексика, текст; authentic
  distractor errors and exact grammatical interpretation.
- fizika: mechanics, heat, electromagnetism, optics; unit/dimensional checks,
  multiple physical misconception pathways and meaningful rounding.
- kimyo: stoichiometry, reaction balance, oxidation, solutions, organic
  transformations; chemical equation validity and conservation constraints.
- biologiya: cell, genetics, organism, ecology, experiment interpretation;
  verify facts, inheritance ratios and diagram labels.
- geografiya: coordinates, climate, mapping, regional data, population;
  use geographically correct units and verifiable chart/map data.
- informatika: algorithms, coding, binary logic, structures, networking,
  computational complexity; run or independently reason through code outputs.

## Stage 1 — mathematics started

- Updated `content/tools/itemgen/subjects/matematika.py` to refuse synthetic
  filler choices and prefer closer *already proposed* misconception values.
- Updated `catalog/tests/test_itemgen.py` with focused distractor tests.
- This is a **first quality patch**, not completion of the mathematics bank.
- Existing TestCity repo targets non-History 3M VERIFIED items; that target
  remains unachieved and is not a current database count.

## Acceptance gate before proceeding to next subject

Do not mark a subject complete until its algorithm registry, sample bank,
source-grade-topic mapping, option plausibility, verified QA reports, and
all relevant ticket/filter modes are exercised successfully. Track open
issues explicitly and continue with the next subject only with a known,
auditable handoff.
