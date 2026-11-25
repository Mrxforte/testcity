<!-- generated: content/tools/sync_readmes.py -->
# Ingliz tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · app katalogida

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 16 (9 tayyor) · **Bet:** 2285 · **Chunk:** 326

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `1-sinf-ingliz-tili` | 2019 | 104 | 13 | 1.00 | 1.00 | 7 | 766 | ✅ |
| `10-sinf-ingliz-tili` | 2017 | 224 | 28 | 0.96 | 0.96 | 9 | 3619 | ✅ |
| `11-sinf-ingliz-tili` | 2018 | 224 | 38 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-ingliz-tili` | 2018 | 121 | 21 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-ingliz-tili-daftar` | 2019 | 80 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-ingliz-tili` | 2017 | 120 | 20 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-ingliz-tili-daftar` | 2020 | 81 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `4-sinf-ingliz-tili` | 2018 | 82 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `4-sinf-ingliz-tili-daftar` | 2020 | 81 | 11 | 1.00 | 1.00 | 6 | 857 | ✅ |
| `5-sinf-ingliz-tili` | 2017 | 160 | 27 | 0.00 | 0.00 | 0 | 0 | ⛔ glyph_cipher |
| `5-sinf-ingliz-tili-metodika` | 2017 | 160 | 20 | 1.00 | 1.00 | 8 | 5225 | ✅ |
| `6-sinf-ingliz-tili` | 2018 | 160 | 20 | 0.95 | 1.00 | 9 | 3070 | ✅ |
| `6-sinf-ingliz-tili-metodika` | 2018 | 192 | 24 | 0.98 | 0.98 | 8 | 6882 | ✅ |
| `7-sinf-ingliz-tili` | 2019 | 160 | 20 | 1.00 | 1.00 | 9 | 3024 | ✅ |
| `8-sinf-ingliz-tili` | 2020 | 160 | 20 | 1.00 | 1.00 | 8 | 4593 | ✅ |
| `9-sinf-ingliz-tili` | 2014 | 176 | 22 | 0.99 | 0.99 | 8 | 3217 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 11910 | number, task |
| `caption` | 10571 | text |
| `vocabulary` | 4513 | translation, word |
| `figure` | 2483 | caption |
| `grammar_rule` | 834 | rule, statement |
| `phrase` | 510 | phrase |
| `passage` | 232 | prompt |
| `section` | 178 | number, title |
| `dialogue` | 22 | line |

## Bilim grafi

- entities: 23076
- relations: 24242
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `11-sinf-ingliz-tili`
- `2-sinf-ingliz-tili`
- `2-sinf-ingliz-tili-daftar`
- `3-sinf-ingliz-tili`
- `3-sinf-ingliz-tili-daftar`
- `4-sinf-ingliz-tili`
- `5-sinf-ingliz-tili`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ingliz-tili
python content/tools/build_knowledge_graph.py --subject ingliz-tili
python content/tools/build_book_structure.py --subject ingliz-tili
python content/tools/sync_profiles.py --subject ingliz-tili
python content/tools/validate_structure.py --subject ingliz-tili
```
