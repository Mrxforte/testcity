<!-- generated: content/tools/sync_readmes.py -->
# Nemis-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 14 (14 tayyor) · **Bet:** 1922 · **Chunk:** 241

```
content/nemis-tili/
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
| `1-sinf-nemis-tili` | 2019 | 104 | 13 | 0.67 | 0.91 | 1.00 | 5 | 184 | ✅ |
| `11-sinf-nemis-tili` | 2018 | 224 | 28 | 0.99 | 0.99 | 1.00 | 8 | 3813 | ✅ |
| `2-sinf-nemis-tili` | 2018 | 120 | 15 | 0.93 | 0.93 | 1.00 | 5 | 576 | ✅ |
| `2-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.99 | 0.99 | 1.00 | 6 | 398 | ✅ |
| `3-sinf-nemis-tili` | 2020 | 120 | 15 | 0.93 | 0.93 | 1.00 | 7 | 874 | ✅ |
| `3-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.97 | 0.97 | 1.00 | 5 | 503 | ✅ |
| `4-sinf-nemis-tili` | 2020 | 120 | 15 | 0.91 | 0.91 | 1.00 | 7 | 965 | ✅ |
| `4-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.97 | 0.97 | 1.00 | 6 | 586 | ✅ |
| `5-sinf-nemis-tili` | 2017 | 160 | 20 | 0.96 | 0.96 | 1.00 | 8 | 2188 | ✅ |
| `5-sinf-nemis-tili-metodika` | 2019 | 192 | 24 | 0.99 | 0.99 | 1.00 | 7 | 2674 | ✅ |
| `6-sinf-nemis-tili` | 2018 | 160 | 20 | 0.92 | 0.92 | 1.00 | 7 | 1105 | ✅ |
| `7-sinf-nemis-tili` | 2019 | 162 | 21 | 0.94 | 0.96 | 1.00 | 8 | 1267 | ✅ |
| `8-sinf-nemis-tili` | 2020 | 160 | 20 | 0.91 | 0.91 | 1.00 | 8 | 1462 | ✅ |
| `9-sinf-nemis-tili` | 2014 | 160 | 20 | 0.96 | 0.96 | 1.00 | 7 | 1838 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 8721 | text |
| `exercise` | 7004 | number, task |
| `vocabulary` | 2121 | translation, word |
| `section` | 241 | number, title |
| `passage` | 141 | prompt |
| `grammar_rule` | 109 | rule, statement |
| `dialogue` | 73 | line |
| `figure` | 23 | caption |

## Bilim grafi

- entities: 15005
- relations: 15646
- seeds: 0

## Buyruqlar

```bash
python content/tools/sync_content.py --subject nemis-tili
python content/tools/build_knowledge_graph.py --subject nemis-tili
python content/tools/build_book_structure.py --subject nemis-tili
python content/tools/sync_profiles.py --subject nemis-tili
python content/tools/validate_structure.py --subject nemis-tili
```
