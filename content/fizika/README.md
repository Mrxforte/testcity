<!-- generated: content/tools/sync_readmes.py -->
# Fizika — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · app katalogida

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 7 (7 tayyor) · **Bet:** 1281 · **Chunk:** 350

```
content/fizika/
  books/<kitob>/
    source/<Nomi>.txt         matn (<<<PAGE n>>>) + topics.json + metadata.json
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/*.jsonl          entities / relations / seeds / quiz_items + stats.json
    structure/structure.json   arxetip, qamrov, chunk statistikasi (U10)
    structure/chunks.jsonl     AI uchun bo'laklar
  knowledge/*.jsonl            fan darajasidagi birlashma
  structure/index.json         fan bo'yicha barcha kitoblar qamrovi
```

## Kitoblar

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `10-sinf_Fizika` | 2017 | 178 | 45 | 0.86 | 0.87 | 18 | 441 | ✅ |
| `11-sinf_Fizika` | 2018 | 193 | 45 | 0.90 | 0.91 | 17 | 628 | ✅ |
| `6-sinf-fizika-afudm` | 2019 | 194 | 64 | 0.78 | 0.79 | 19 | 496 | ✅ |
| `6-sinf_Fizika` | 2017 | 194 | 53 | 0.74 | 0.74 | 19 | 417 | ✅ |
| `7-sinf_Fizika` | 2017 | 170 | 35 | 0.81 | 0.81 | 16 | 388 | ✅ |
| `8-sinf_Fizika` | 2019 | 176 | 54 | 0.93 | 0.93 | 19 | 583 | ✅ |
| `9-sinf_Fizika` | 2019 | 176 | 54 | 0.89 | 0.89 | 17 | 587 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `definition` | 704 | definition, term |
| `figure` | 685 | caption, number |
| `formula` | 475 | expression, lhs, rhs |
| `scientist` | 448 | name, statement |
| `history` | 196 | statement, year |
| `law` | 177 | name, statement |
| `mcq` | 154 | number, options, question |
| `problem` | 86 | answer, number, statement |
| `device` | 85 | name, usage |
| `constant` | 83 | symbol, unit, value |
| `application` | 82 | statement |
| `unit` | 76 | equivalence, name, symbol |
| `experiment` | 70 | description |
| `phenomenon` | 67 | description, name |
| `quantity` | 62 | description, name, unit |
| `task` | 42 | task |
| `table` | 18 | number |
| `lab_work` | 17 | title |
| `relationship` | 8 | formula, law |
| `classification` | 5 | concept, items |

## Bilim grafi

- entities: 2166
- relations: 3019
- seeds: 609 (book_mcq, constant_value, law_scientist, quantity_unit, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject fizika
python content/tools/build_knowledge_graph.py --subject fizika
python content/tools/build_book_structure.py --subject fizika
python content/tools/sync_profiles.py --subject fizika
python content/tools/validate_structure.py --subject fizika
```
