# TestCity structured-book audit before 3-million question bank generation

## Actual dataflow reviewed

The TestCity repository contains a *four-layer* representation per textbook:

1. `source/Matematika.txt` + `source/topics.json` + `source/metadata.json` — text, TOC sections and bibliographic metadata.
2. `facts/{definition,formula,problem,rule,theorem,unit,figure,section}.json` — typed source extracts with book, grade, page and evidence.
3. `knowledge/{entities,relations,seeds,quiz_items}.jsonl` and `knowledge/stats.json` — derived graph, raw practice items and candidate seeds.
4. `structure/{structure.json,chunks.jsonl}` — chunks with section and page ranges, counts and source excerpts.

**Do not treat all records in these layers as verified assessments.**

### Direct inspection: 5-sinf Matematika, 1-qism

- `facts/index.json` lists **1,888 extracted raw facts**.
- `knowledge/stats.json` lists **499 entities, 513 relations, 67 seeds, 1,457 quiz_items**.
- `source/topics.json` lists **34 topics**, of which **11 have empty text**.
- `structure/structure.json` lists **34 chunks** and **96.53% reported page coverage**.

The source itself reveals substantive alignment/quality problems:

- `source/topics.json` entry 1, *Natural sonlar va nol*, has **empty text**, while entry 2, *Sodda geometrik shakllar*, contains text about **natural numbers**. This makes several automatically linked seeds topically incorrect even if their answer is arithmetically true.
- `knowledge/seeds.jsonl` includes a natural-number definition assigned to topic 2 (geometry). The `definition_term` example asks which term a definition belongs to while **revealing the term verbatim inside the definition**.
- `facts/definition.json` includes OCR-fragment terms like `deyiladi. 4` and `lagi kesma`.
- `facts/theorem.json` includes records labeled theorem whose `name` is `natija` and whose evidence is an elementary arithmetic check; these are not genuine mathematical theorems.
- `facts/formula.json` includes OCR-garbled expressions as well as genuine solvable equations. Each must be parsed before reuse.
- `knowledge/quiz_items.jsonl` includes textbook `problem` records with `answer: ""`. These are unsolved prompts, **not verified ready-to-use tests**.

**Reported page coverage only measures extraction coverage, not correctness.**

## Policy for the 3M goal

1. Work in Grades 5–11 only and exclude the History subject from this target.
2. For every candidate, attach `subject, grade, book, page, chapter, topic, object_kind, object_id, source_quote, solver_version`.
3. If the text spans wrong topic boundaries or the citation does not match the source, quarantine the candidate.
4. Use `facts` as evidence, `knowledge` as a semantic graph, `structure` for topic/chunk boundary and source proof, and `source` as the final authority.
5. For mathematics, prove numeric answers with a separate symbolic or arithmetic solver; verify every distractor is wrong and originates from a credible misconception.
6. Accept simple calculation items as practice, **not** automatically as hard DTM or national-certificate items. Hardness requires multistep reasoning with educational validity.
7. Use matching/permutation, assertions, sequences and error analysis only where the object graph supports them.
8. Never fill missing volume with duplicates or cosmetic paraphrases.
9. Generate offline candidate JSONL; only after independent QA and editorial checks package compressed XZ manifests; SQL/server use is a later phase.

## Offline auditing

```sh
python content/tools/audit_structured_books.py --subject matematika --grades 5 6 7 8 9 10 11 --output content/matematika/banks/structured-audit.json
python content/tools/audit_math_object_bank.py --input content/matematika/banks/g5-object-pilot-v1.jsonl
```

The first command audits the existing source/facts/knowledge/structure files and
produces a report. It does not modify source textbooks or use SQL.

### What has *not* been completed

- No claim of 1,000 completed, verified Matematika tests; the 123-item pilot remains `CANDIDATE`.
- Not every textbook's OCR and topic boundaries have been reviewed manually.
- No full 3-million-question build has run.
- The 3M target depends on sound subject-specific generators, independently verified evidence, and automated and expert review; it is **not** a guaranteed output of raw extracted fact counts.
