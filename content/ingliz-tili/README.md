<!-- generated: content/tools/sync_readmes.py -->
# Ingliz tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · app katalogida

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 16 (16 tayyor) · **Bet:** 2285 · **Chunk:** 289

```
content/ingliz-tili/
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
| `1-sinf-ingliz-tili` | 2019 | 104 | 13 | 1.00 | 1.00 | 1.00 | 7 | 720 | ✅ |
| `10-sinf-ingliz-tili` | 2017 | 224 | 28 | 0.96 | 0.96 | 1.00 | 9 | 3531 | ✅ |
| `11-sinf-ingliz-tili` | 2018 | 224 | 28 | 1.00 | 1.00 | 1.00 | 9 | 3452 | ✅ |
| `2-sinf-ingliz-tili` | 2018 | 121 | 16 | 0.74 | 0.74 | 1.00 | 8 | 320 | ✅ |
| `2-sinf-ingliz-tili-daftar` | 2019 | 80 | 10 | 0.56 | 0.58 | 1.00 | 7 | 108 | ✅ |
| `3-sinf-ingliz-tili` | 2017 | 120 | 15 | 0.97 | 0.97 | 1.00 | 8 | 881 | ✅ |
| `3-sinf-ingliz-tili-daftar` | 2020 | 81 | 11 | 0.99 | 1.00 | 1.00 | 7 | 483 | ✅ |
| `4-sinf-ingliz-tili` | 2018 | 82 | 11 | 0.99 | 1.00 | 1.00 | 6 | 617 | ✅ |
| `4-sinf-ingliz-tili-daftar` | 2020 | 81 | 11 | 1.00 | 1.00 | 1.00 | 6 | 827 | ✅ |
| `5-sinf-ingliz-tili` | 2017 | 160 | 20 | 1.00 | 1.00 | 1.00 | 9 | 1990 | ✅ |
| `5-sinf-ingliz-tili-metodika` | 2017 | 160 | 20 | 1.00 | 1.00 | 1.00 | 8 | 4992 | ✅ |
| `6-sinf-ingliz-tili` | 2018 | 160 | 20 | 0.95 | 1.00 | 1.00 | 9 | 2994 | ✅ |
| `6-sinf-ingliz-tili-metodika` | 2018 | 192 | 24 | 0.98 | 0.98 | 1.00 | 8 | 6078 | ✅ |
| `7-sinf-ingliz-tili` | 2019 | 160 | 20 | 1.00 | 1.00 | 1.00 | 9 | 2878 | ✅ |
| `8-sinf-ingliz-tili` | 2020 | 160 | 20 | 1.00 | 1.00 | 1.00 | 8 | 4439 | ✅ |
| `9-sinf-ingliz-tili` | 2014 | 176 | 22 | 0.99 | 0.99 | 1.00 | 8 | 3077 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 15170 | number, task |
| `caption` | 13959 | text |
| `vocabulary` | 3067 | translation, word |
| `figure` | 2946 | caption |
| `grammar_rule` | 1009 | rule, statement |
| `phrase` | 608 | phrase |
| `passage` | 305 | prompt |
| `section` | 289 | number, title |
| `dialogue` | 34 | line |

## Bilim grafi

- entities: 29330
- relations: 29962
- seeds: 0

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ingliz-tili
python content/tools/build_knowledge_graph.py --subject ingliz-tili
python content/tools/build_book_structure.py --subject ingliz-tili
python content/tools/sync_profiles.py --subject ingliz-tili
python content/tools/validate_structure.py --subject ingliz-tili
```
