<!-- generated: content/tools/sync_readmes.py -->
# Fransuz-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 15 (8 tayyor) · **Bet:** 2226 · **Chunk:** 326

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `1-sinf-fransuz-tili` | 2019 | 104 | 18 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `10-sinf-fransuz-tili` | 2017 | 224 | 38 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `11-sinf-fransuz-tili` | 2016 | 224 | 38 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-fransuz-tili-daftar` | 2019 | 80 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-fransuz-tili` | 2020 | 120 | 15 | 0.98 | 0.98 | 8 | 671 | ✅ |
| `3-sinf-fransuz-tili-daftar` | 2019 | 80 | 10 | 0.99 | 0.99 | 6 | 338 | ✅ |
| `4-sinf-fransuz-tili` | 2019 | 81 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `5-sinf-fransuz-tili` | 2017 | 160 | 20 | 0.28 | 0.83 | 5 | 227 | ✅ |
| `5-sinf-fransuz-tili-daftar` | 2017 | 160 | 20 | 0.28 | 0.84 | 6 | 240 | ✅ |
| `5-sinf-fransuz-tili-metodika` | 2017 | 160 | 20 | 0.99 | 0.99 | 8 | 2329 | ✅ |
| `6-sinf-fransuz-tili` | 2018 | 161 | 27 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `6-sinf-fransuz-tili-metodika` | 2018 | 192 | 32 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `7-sinf-fransuz-tili` | 2019 | 160 | 20 | 0.94 | 0.94 | 8 | 2243 | ✅ |
| `8-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.98 | 0.98 | 8 | 1959 | ✅ |
| `9-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.98 | 0.99 | 8 | 2714 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 4382 | text |
| `exercise` | 3236 | number, task |
| `vocabulary` | 2354 | translation, word |
| `dialogue` | 253 | line |
| `passage` | 169 | prompt |
| `section` | 145 | number, title |
| `figure` | 131 | caption |
| `grammar_rule` | 51 | rule, statement |

## Bilim grafi

- entities: 8410
- relations: 8278
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-fransuz-tili`
- `10-sinf-fransuz-tili`
- `11-sinf-fransuz-tili`
- `2-sinf-fransuz-tili-daftar`
- `4-sinf-fransuz-tili`
- `6-sinf-fransuz-tili`
- `6-sinf-fransuz-tili-metodika`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject fransuz-tili
python content/tools/build_knowledge_graph.py --subject fransuz-tili
python content/tools/build_book_structure.py --subject fransuz-tili
python content/tools/sync_profiles.py --subject fransuz-tili
python content/tools/validate_structure.py --subject fransuz-tili
```
