<!-- generated: content/tools/sync_readmes.py -->
# Texnologiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 9 (9 tayyor) · **Bet:** 1385 · **Chunk:** 174

```
content/texnologiya/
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
| `1-sinf-texnologiya` | 2019 | 80 | 10 | 0.38 | 0.55 | 1.00 | 7 | 51 | ✅ |
| `2-sinf-texnologiya` | 2018 | 81 | 11 | 0.42 | 0.57 | 1.00 | 8 | 75 | ✅ |
| `3-sinf-texnologiya` | 2019 | 80 | 10 | 0.41 | 0.53 | 1.00 | 8 | 55 | ✅ |
| `4-sinf-texnologiya` | 2017 | 112 | 14 | 0.75 | 0.83 | 1.00 | 8 | 289 | ✅ |
| `5-sinf-texnologiya` | 2015 | 240 | 30 | 0.99 | 0.99 | 1.00 | 8 | 2128 | ✅ |
| `6-sinf-texnologiya` | 2017 | 240 | 30 | 0.92 | 0.92 | 1.00 | 8 | 1664 | ✅ |
| `7-sinf-texnologiya` | 2017 | 240 | 30 | 0.95 | 0.95 | 1.00 | 8 | 1623 | ✅ |
| `8-sinf-texnologiya` | 2019 | 152 | 19 | 0.17 | 0.55 | 1.00 | 6 | 44 | ✅ |
| `9-sinf-texnologiya` | 2019 | 160 | 20 | 0.95 | 0.95 | 1.00 | 8 | 1337 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 2866 | number, task |
| `technique` | 1155 | name, steps |
| `material` | 1075 | name, usage |
| `figure` | 925 | caption |
| `tool` | 503 | name, purpose |
| `definition` | 394 | definition, term |
| `safety` | 174 | keyword, rule |
| `section` | 174 | number, title |

## Bilim grafi

- entities: 1224
- relations: 1431
- seeds: 696 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject texnologiya
python content/tools/build_knowledge_graph.py --subject texnologiya
python content/tools/build_book_structure.py --subject texnologiya
python content/tools/sync_profiles.py --subject texnologiya
python content/tools/validate_structure.py --subject texnologiya
```
