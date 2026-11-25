<!-- generated: content/tools/sync_readmes.py -->
# Nemis-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 14 (12 tayyor) · **Bet:** 1922 · **Chunk:** 254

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
| `1-sinf-nemis-tili` | 2019 | 104 | 13 | 0.62 | 0.91 | 1.00 | 4 | 249 | ✅ |
| `11-sinf-nemis-tili` | 2018 | 224 | 28 | 0.99 | 0.99 | 1.00 | 8 | 3969 | ✅ |
| `2-sinf-nemis-tili` | 2018 | 120 | 15 | 0.92 | 0.92 | 1.00 | 4 | 594 | ✅ |
| `2-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.99 | 0.99 | 1.00 | 6 | 404 | ✅ |
| `3-sinf-nemis-tili` | 2020 | 120 | 15 | 0.93 | 0.93 | 1.00 | 7 | 909 | ✅ |
| `3-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.97 | 0.97 | 1.00 | 5 | 515 | ✅ |
| `4-sinf-nemis-tili` | 2020 | 120 | 15 | 0.91 | 0.91 | 1.00 | 7 | 1005 | ✅ |
| `4-sinf-nemis-tili-daftar` | 2020 | 80 | 10 | 0.97 | 0.97 | 1.00 | 6 | 594 | ✅ |
| `5-sinf-nemis-tili` | 2017 | 160 | 20 | 0.97 | 0.97 | 1.00 | 8 | 2262 | ✅ |
| `5-sinf-nemis-tili-metodika` | 2019 | 192 | 24 | 0.99 | 0.99 | 1.00 | 7 | 2748 | ✅ |
| `6-sinf-nemis-tili` | 2018 | 160 | 20 | 0.93 | 0.93 | 1.00 | 7 | 1190 | ✅ |
| `7-sinf-nemis-tili` | 2019 | 162 | 27 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `8-sinf-nemis-tili` | 2020 | 160 | 27 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `9-sinf-nemis-tili` | 2014 | 160 | 20 | 0.96 | 0.96 | 1.00 | 7 | 1917 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 7105 | text |
| `exercise` | 6245 | number, task |
| `vocabulary` | 2516 | translation, word |
| `section` | 172 | number, title |
| `passage` | 136 | prompt |
| `grammar_rule` | 104 | rule, statement |
| `dialogue` | 63 | line |
| `figure` | 15 | caption |

## Bilim grafi

- entities: 12056
- relations: 11884
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `7-sinf-nemis-tili` (no_text_layer)
- `8-sinf-nemis-tili` (no_text_layer)

Tiklash: `python content/tools/ocr_blocked_books.py --subject nemis-tili --install --dpi 150` (RULES.md 7.2).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject nemis-tili
python content/tools/build_knowledge_graph.py --subject nemis-tili
python content/tools/build_book_structure.py --subject nemis-tili
python content/tools/sync_profiles.py --subject nemis-tili
python content/tools/validate_structure.py --subject nemis-tili
```
