<!-- generated: content/tools/sync_readmes.py -->
# Texnologiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 9 (8 tayyor) · **Bet:** 1385 · **Chunk:** 174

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `1-sinf-texnologiya` | 2019 | 80 | 10 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-texnologiya` | 2018 | 81 | 11 | 0.42 | 0.57 | 8 | 75 | ✅ |
| `3-sinf-texnologiya` | 2019 | 80 | 10 | 0.41 | 0.53 | 8 | 55 | ✅ |
| `4-sinf-texnologiya` | 2017 | 112 | 14 | 0.75 | 0.83 | 8 | 290 | ✅ |
| `5-sinf-texnologiya` | 2015 | 240 | 30 | 0.99 | 0.99 | 8 | 2128 | ✅ |
| `6-sinf-texnologiya` | 2017 | 240 | 30 | 0.92 | 0.92 | 8 | 1664 | ✅ |
| `7-sinf-texnologiya` | 2017 | 240 | 30 | 0.95 | 0.95 | 8 | 1623 | ✅ |
| `8-sinf-texnologiya` | 2019 | 152 | 19 | 0.17 | 0.55 | 6 | 44 | ✅ |
| `9-sinf-texnologiya` | 2019 | 160 | 20 | 0.95 | 0.95 | 8 | 1338 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 2865 | number, task |
| `technique` | 1146 | name, steps |
| `material` | 1060 | name, usage |
| `figure` | 925 | caption |
| `tool` | 493 | name, purpose |
| `definition` | 391 | definition, term |
| `safety` | 173 | keyword, rule |
| `section` | 164 | number, title |

## Bilim grafi

- entities: 490
- relations: 383
- seeds: 96 (definition_term, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-texnologiya`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject texnologiya
python content/tools/build_knowledge_graph.py --subject texnologiya
python content/tools/build_book_structure.py --subject texnologiya
python content/tools/sync_profiles.py --subject texnologiya
python content/tools/validate_structure.py --subject texnologiya
```
