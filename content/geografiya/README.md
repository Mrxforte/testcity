<!-- generated: content/tools/sync_readmes.py -->
# Geografiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `data_interpretation` · oila: `science` · app katalogida

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 6 (6 tayyor) · **Bet:** 962 · **Chunk:** 313

```
content/geografiya/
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
| `10-sinf-geografiya` | 2017 | 160 | 36 | 0.84 | 0.84 | 13 | 563 | ✅ |
| `5-sinf-geografiya` | 2020 | 113 | 29 | 0.82 | 0.82 | 10 | 327 | ✅ |
| `6-sinf-geografiya` | 2017 | 160 | 70 | 0.93 | 0.94 | 14 | 565 | ✅ |
| `7-sinf-geografiya` | 2017 | 176 | 75 | 0.85 | 0.87 | 12 | 576 | ✅ |
| `8-sinf-ijtimoiy-iqtisodiy-geografiya` | 2019 | 176 | 42 | 0.95 | 0.95 | 10 | 561 | ✅ |
| `9-sinf-jahon-ijtimoiy-iqtisodiy-geografiyasi` | 2019 | 177 | 61 | 0.94 | 0.94 | 13 | 1179 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `statistic` | 904 | subject, unit, value |
| `task` | 619 | number, task |
| `key_term` | 501 | term, topic_terms |
| `definition` | 380 | definition, term |
| `history` | 336 | statement, year |
| `section` | 318 | chapter, marker, number, title |
| `figure` | 246 | caption, number |
| `application` | 144 | statement |
| `table_row` | 127 | caption, headers, row_label, table, values |
| `region` | 95 | name, statement |
| `process` | 46 | name, statement |
| `climate` | 30 | statement, zone |
| `table` | 19 | caption, number |
| `map` | 6 | caption, number |

## Bilim grafi

- entities: 3807
- relations: 3869
- seeds: 1805 (climate_zone, figure_caption, history_year, process_name, section_title, statistic_value, table_caption, table_row_value, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject geografiya
python content/tools/build_knowledge_graph.py --subject geografiya
python content/tools/build_book_structure.py --subject geografiya
python content/tools/sync_profiles.py --subject geografiya
python content/tools/validate_structure.py --subject geografiya
```
