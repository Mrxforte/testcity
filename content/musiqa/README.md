<!-- generated: content/tools/sync_readmes.py -->
# Musiqa — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 7 (6 tayyor) · **Bet:** 703 · **Chunk:** 89

```
content/musiqa/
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
| `1-sinf-musiqa` | 2019 | 64 | 8 | 0.22 | 0.28 | 1.00 | 3 | 25 | — |
| `2-sinf-musiqa` | 2018 | 72 | 9 | 0.33 | 0.39 | 1.00 | 7 | 60 | ✅ |
| `3-sinf-musiqa` | 2019 | 108 | 14 | 0.44 | 0.52 | 1.00 | 8 | 123 | ✅ |
| `4-sinf-musiqa` | 2020 | 115 | 15 | 0.78 | 0.79 | 1.00 | 7 | 278 | ✅ |
| `5-sinf-musiqa` | 2020 | 96 | 12 | 0.67 | 0.68 | 1.00 | 7 | 212 | ✅ |
| `6-sinf-musiqa` | 2017 | 88 | 11 | 0.66 | 0.67 | 1.00 | 7 | 246 | ✅ |
| `7-sinf-musiqa` | 2017 | 160 | 20 | 0.51 | 0.52 | 1.00 | 6 | 330 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 733 | number, task |
| `definition` | 168 | definition, term |
| `tool` | 146 | name, purpose |
| `technique` | 112 | name, steps |
| `section` | 89 | number, title |
| `material` | 16 | name, usage |
| `figure` | 7 | caption |
| `safety` | 3 | keyword, rule |

## Bilim grafi

- entities: 388
- relations: 431
- seeds: 186 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject musiqa
python content/tools/build_knowledge_graph.py --subject musiqa
python content/tools/build_book_structure.py --subject musiqa
python content/tools/sync_profiles.py --subject musiqa
python content/tools/validate_structure.py --subject musiqa
```
