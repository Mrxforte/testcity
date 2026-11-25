<!-- generated: content/tools/sync_readmes.py -->
# Tabiatshunoslik — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · faqat kontent (app katalogida hali yo'q)

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 4 (4 tayyor) · **Bet:** 415 · **Chunk:** 75

```
content/tabiatshunoslik/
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
| `1-sinf-atrofimizdagi-olam` | 2019 | 63 | 31 | 0.68 | 0.70 | 1.00 | 5 | 67 | ✅ |
| `2-sinf-atrofimizdagi-olam` | 2018 | 104 | 13 | 0.94 | 0.94 | 1.00 | 8 | 284 | ✅ |
| `3-sinf-tabiatshunoslik` | 2019 | 128 | 16 | 0.92 | 0.92 | 1.00 | 8 | 459 | ✅ |
| `4-sinf-tabiatshunoslik` | 2020 | 120 | 15 | 0.83 | 0.83 | 1.00 | 8 | 331 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 516 | number, task |
| `figure` | 414 | caption |
| `section` | 75 | number, title |
| `definition` | 57 | definition, term |
| `quantity` | 29 | name, unit, value |
| `process` | 24 | name, statement |
| `experiment` | 19 | description, tool |
| `table` | 7 | caption |

## Bilim grafi

- entities: 244
- relations: 222
- seeds: 82 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tabiatshunoslik
python content/tools/build_knowledge_graph.py --subject tabiatshunoslik
python content/tools/build_book_structure.py --subject tabiatshunoslik
python content/tools/sync_profiles.py --subject tabiatshunoslik
python content/tools/validate_structure.py --subject tabiatshunoslik
```
