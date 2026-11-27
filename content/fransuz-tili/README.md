<!-- generated: content/tools/sync_readmes.py -->
# Fransuz-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 15 (15 tayyor) · **Bet:** 2226 · **Chunk:** 280

```
content/fransuz-tili/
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
| `1-sinf-fransuz-tili` | 2019 | 104 | 13 | 0.43 | 0.49 | 1.00 | 6 | 94 | ✅ |
| `10-sinf-fransuz-tili` | 2017 | 224 | 28 | 0.92 | 0.94 | 1.00 | 8 | 1747 | ✅ |
| `11-sinf-fransuz-tili` | 2016 | 224 | 28 | 0.96 | 0.96 | 1.00 | 8 | 1789 | ✅ |
| `2-sinf-fransuz-tili-daftar` | 2019 | 80 | 10 | 0.88 | 0.87 | 1.00 | 7 | 231 | ✅ |
| `3-sinf-fransuz-tili` | 2020 | 120 | 15 | 0.98 | 0.98 | 1.00 | 8 | 543 | ✅ |
| `3-sinf-fransuz-tili-daftar` | 2019 | 80 | 10 | 0.99 | 0.99 | 1.00 | 6 | 312 | ✅ |
| `4-sinf-fransuz-tili` | 2019 | 81 | 11 | 0.98 | 0.97 | 1.00 | 6 | 424 | ✅ |
| `5-sinf-fransuz-tili` | 2017 | 160 | 20 | 0.27 | 0.81 | 1.00 | 4 | 216 | ✅ |
| `5-sinf-fransuz-tili-daftar` | 2017 | 160 | 20 | 0.28 | 0.81 | 1.00 | 5 | 219 | ✅ |
| `5-sinf-fransuz-tili-metodika` | 2017 | 160 | 20 | 0.99 | 0.99 | 1.00 | 8 | 2107 | ✅ |
| `6-sinf-fransuz-tili` | 2018 | 161 | 21 | 0.96 | 0.97 | 1.00 | 8 | 1448 | ✅ |
| `6-sinf-fransuz-tili-metodika` | 2018 | 192 | 24 | 0.98 | 0.98 | 1.00 | 8 | 1064 | ✅ |
| `7-sinf-fransuz-tili` | 2019 | 160 | 20 | 0.94 | 0.94 | 1.00 | 8 | 2057 | ✅ |
| `8-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.97 | 0.97 | 1.00 | 8 | 1755 | ✅ |
| `9-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.96 | 0.97 | 1.00 | 8 | 2535 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 8064 | text |
| `exercise` | 4776 | number, task |
| `vocabulary` | 2129 | translation, word |
| `dialogue` | 559 | line |
| `passage` | 461 | prompt |
| `section` | 280 | number, title |
| `figure` | 172 | caption |
| `grammar_rule` | 100 | rule, statement |

## Bilim grafi

- entities: 14073
- relations: 14562
- seeds: 0

## Buyruqlar

```bash
python content/tools/sync_content.py --subject fransuz-tili
python content/tools/build_knowledge_graph.py --subject fransuz-tili
python content/tools/build_book_structure.py --subject fransuz-tili
python content/tools/sync_profiles.py --subject fransuz-tili
python content/tools/validate_structure.py --subject fransuz-tili
```
