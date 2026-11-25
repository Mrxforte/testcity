<!-- generated: content/tools/sync_readmes.py -->
# Tarbiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 7 (7 tayyor) · **Bet:** 730 · **Chunk:** 92

```
content/tarbiya/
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
| `1-sinf-tarbiya` | 2020 | 64 | 8 | 0.44 | 0.43 | 1.00 | 5 | 74 | ✅ |
| `10-sinf-tarbiya` | 2021 | 128 | 16 | 0.94 | 0.94 | 1.00 | 7 | 655 | ✅ |
| `2-sinf-tarbiya` | 2020 | 80 | 10 | 0.88 | 0.89 | 1.00 | 6 | 265 | ✅ |
| `3-sinf-tarbiya` | 2013 | 96 | 12 | 0.88 | 0.88 | 1.00 | 5 | 379 | ✅ |
| `7-sinf-tarbiya` | 2020 | 120 | 15 | 0.91 | 0.91 | 1.00 | 6 | 459 | ✅ |
| `8-sinf-tarbiya` | 2020 | 114 | 15 | 0.89 | 0.90 | 1.00 | 7 | 467 | ✅ |
| `9-sinf-tarbiya` | 2020 | 128 | 16 | 0.77 | 0.77 | 1.00 | 7 | 433 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 1991 | number, task |
| `date` | 275 | statement, year |
| `rule` | 184 | name, statement |
| `definition` | 120 | definition, term |
| `section` | 92 | number, title |
| `concept` | 64 | name, statement |
| `event` | 6 | statement, year |

## Bilim grafi

- entities: 350
- relations: 360
- seeds: 160 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tarbiya
python content/tools/build_knowledge_graph.py --subject tarbiya
python content/tools/build_book_structure.py --subject tarbiya
python content/tools/sync_profiles.py --subject tarbiya
python content/tools/validate_structure.py --subject tarbiya
```
