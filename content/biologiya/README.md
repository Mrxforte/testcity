<!-- generated: content/tools/sync_readmes.py -->
# Biologiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · app katalogida

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 7 (7 tayyor) · **Bet:** 1313 · **Chunk:** 558

```
content/biologiya/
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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|---|
| `10-sinf-biologiya` | 2017 | 240 | 61 | 0.89 | 0.89 | 1.00 | 20 | 1190 | ✅ |
| `11-sinf-biologiya` | 2018 | 240 | 46 | 0.66 | 0.66 | 1.00 | 15 | 272 | ✅ |
| `5-sinf-biologiya` | 2020 | 97 | 17 | 0.75 | 0.75 | 1.00 | 15 | 163 | ✅ |
| `6-sinf-botanika` | 2017 | 144 | 118 | 0.81 | 0.81 | 1.00 | 14 | 285 | ✅ |
| `8-sinf-odam-va-uning-salomatligi` | 2019 | 192 | 140 | 0.74 | 0.74 | 1.00 | 16 | 405 | ✅ |
| `9-sinf-biologiya` | 2019 | 192 | 83 | 0.87 | 0.87 | 1.00 | 19 | 520 | ✅ |
| `biologiya-7-sinf` | 2017 | 208 | 93 | 0.76 | 0.76 | 1.00 | 13 | 300 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `section` | 558 | number, title |
| `biomolecule` | 550 | name, statement |
| `figure` | 322 | caption, number |
| `task` | 280 | number, task |
| `key_term` | 272 | term, topic_terms |
| `definition` | 267 | definition, term |
| `application` | 178 | statement |
| `experiment` | 121 | description |
| `feeding` | 83 | prey, statement |
| `role` | 82 | subject, value |
| `process` | 80 | name, statement |
| `history` | 78 | statement, year |
| `organelle` | 75 | name, statement |
| `scientist` | 58 | name, statement |
| `disease` | 49 | name, statement |
| `law` | 19 | name, statement |
| `genetics_problem` | 17 | cross, left, number, right, statement |
| `vitamin` | 15 | letter, statement |
| `enzyme` | 12 | name, statement |
| `function` | 9 | subject, value |
| `hormone` | 8 | name, statement |
| `table` | 1 | caption, number |
| `lab_work` | 1 | title |

## Bilim grafi

- entities: 2062
- relations: 1758
- seeds: 1092 (figure_caption, law_scientist, section_title, term_definition, vitamin_deficiency, vitamin_name)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject biologiya
python content/tools/build_knowledge_graph.py --subject biologiya
python content/tools/build_book_structure.py --subject biologiya
python content/tools/sync_profiles.py --subject biologiya
python content/tools/validate_structure.py --subject biologiya
```
