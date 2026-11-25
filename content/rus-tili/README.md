<!-- generated: content/tools/sync_readmes.py -->
# Rus tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · app katalogida

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `questions` · **Kitoblar:** 10 (10 tayyor) · **Bet:** 1697 · **Chunk:** 221

```
content/rus-tili/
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
| `10-sinf-rus-tili` | 2017 | 192 | 24 | 0.97 | 0.97 | 7 | 1651 | ✅ |
| `11-sinf-rus-tili` | 2018 | 192 | 24 | 0.95 | 0.95 | 8 | 1236 | ✅ |
| `2-sinf-rus-tili` | 2018 | 128 | 16 | 0.67 | 0.70 | 6 | 366 | ✅ |
| `3-sinf-rus-tili` | 2019 | 144 | 24 | 0.99 | 0.99 | 7 | 815 | ✅ |
| `4-sinf-rus-tili` | 2016 | 160 | 20 | 0.96 | 0.97 | 7 | 1454 | ✅ |
| `5-sinf-rus-tili` | 2020 | 225 | 34 | 0.96 | 0.96 | 8 | 1371 | ✅ |
| `6-sinf-rus-tili` | 2017 | 176 | 19 | 0.94 | 0.95 | 8 | 1024 | ✅ |
| `7-sinf-rus-tili` | 2017 | 176 | 22 | 0.97 | 0.97 | 7 | 1341 | ✅ |
| `8-sinf-rus-tili-uz` | 2022 | 144 | 18 | 0.82 | 0.82 | 5 | 1188 | ✅ |
| `9-sinf-rus-tili` | 2019 | 160 | 20 | 0.99 | 0.99 | 8 | 1215 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 5232 | number, task |
| `vocabulary` | 3673 | translation, word |
| `caption` | 1340 | text |
| `dialogue` | 573 | line |
| `passage` | 539 | prompt |
| `section` | 221 | number, title |
| `grammar_rule` | 63 | rule, statement |
| `figure` | 20 | caption |

## Bilim grafi

- entities: 10430
- relations: 12827
- seeds: 9 (rule_topic)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject rus-tili
python content/tools/build_knowledge_graph.py --subject rus-tili
python content/tools/build_book_structure.py --subject rus-tili
python content/tools/sync_profiles.py --subject rus-tili
python content/tools/validate_structure.py --subject rus-tili
```
