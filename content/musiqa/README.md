<!-- generated: content/tools/sync_readmes.py -->
# Musiqa — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 7 (2 tayyor) · **Bet:** 703 · **Chunk:** 89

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `1-sinf-musiqa` | 2019 | 64 | 8 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-musiqa` | 2018 | 72 | 9 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-musiqa` | 2019 | 108 | 14 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `4-sinf-musiqa` | 2020 | 115 | 15 | 0.78 | 0.79 | 7 | 278 | ✅ |
| `5-sinf-musiqa` | 2020 | 96 | 12 | 0.67 | 0.68 | 7 | 212 | ✅ |
| `6-sinf-musiqa` | 2017 | 88 | 11 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `7-sinf-musiqa` | 2017 | 160 | 20 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 237 | number, task |
| `definition` | 146 | definition, term |
| `tool` | 35 | name, purpose |
| `technique` | 32 | name, steps |
| `section` | 27 | number, title |
| `material` | 10 | name, usage |
| `figure` | 2 | caption |
| `safety` | 1 | keyword, rule |

## Bilim grafi

- entities: 39
- relations: 22
- seeds: 2 (term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-musiqa`
- `2-sinf-musiqa`
- `3-sinf-musiqa`
- `6-sinf-musiqa`
- `7-sinf-musiqa`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject musiqa
python content/tools/build_knowledge_graph.py --subject musiqa
python content/tools/build_book_structure.py --subject musiqa
python content/tools/sync_profiles.py --subject musiqa
python content/tools/validate_structure.py --subject musiqa
```
