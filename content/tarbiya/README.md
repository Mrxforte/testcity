<!-- generated: content/tools/sync_readmes.py -->
# Tarbiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `graph` · **Kitoblar:** 7 (5 tayyor) · **Bet:** 730 · **Chunk:** 92

```
content/tarbiya/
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
| `1-sinf-tarbiya` | 2020 | 64 | 8 | 0.44 | 0.43 | 5 | 80 | — |
| `10-sinf-tarbiya` | 2021 | 128 | 16 | 0.94 | 0.94 | 7 | 661 | ✅ |
| `2-sinf-tarbiya` | 2020 | 80 | 10 | 0.88 | 0.89 | 6 | 271 | ✅ |
| `3-sinf-tarbiya` | 2013 | 96 | 12 | 0.88 | 0.88 | 5 | 382 | ✅ |
| `7-sinf-tarbiya` | 2020 | 120 | 15 | 0.91 | 0.91 | 6 | 464 | ✅ |
| `8-sinf-tarbiya` | 2020 | 114 | 15 | 0.90 | 0.91 | 7 | 471 | ✅ |
| `9-sinf-tarbiya` | 2020 | 128 | 16 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 1711 | number, task |
| `date` | 220 | statement, year |
| `rule` | 161 | name, statement |
| `definition` | 118 | definition, term |
| `section` | 76 | number, title |
| `concept` | 40 | name, statement |
| `event` | 3 | statement, year |

## Bilim grafi

- entities: 92
- relations: 58
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `9-sinf-tarbiya`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tarbiya
python content/tools/build_knowledge_graph.py --subject tarbiya
python content/tools/build_book_structure.py --subject tarbiya
python content/tools/sync_profiles.py --subject tarbiya
python content/tools/validate_structure.py --subject tarbiya
```
