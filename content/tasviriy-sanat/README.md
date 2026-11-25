<!-- generated: content/tools/sync_readmes.py -->
# Tasviriy-Sanat — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 7 (3 tayyor) · **Bet:** 771 · **Chunk:** 100

```
content/tasviriy-sanat/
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
| `1-sinf-tasviriy-sanat` | 2019 | 56 | 7 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-tasviriy-sanat` | 2018 | 128 | 16 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-tasviriy-sanat` | 2016 | 144 | 21 | 0.78 | 0.82 | 7 | 304 | ✅ |
| `4-sinf-tasviriy-sanat` | 2020 | 115 | 15 | 0.92 | 0.94 | 7 | 392 | ✅ |
| `5-sinf-tasviriy-sanat` | 2015 | 128 | 16 | 0.77 | 0.78 | 7 | 395 | ✅ |
| `6-sinf-tasviriy-sanat` | 2017 | 120 | 15 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `7-sinf-tasviriy-sanat` | 2017 | 80 | 10 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 465 | number, task |
| `figure` | 240 | caption |
| `technique` | 156 | name, steps |
| `material` | 100 | name, usage |
| `definition` | 55 | definition, term |
| `section` | 52 | number, title |
| `tool` | 23 | name, purpose |

## Bilim grafi

- entities: 120
- relations: 83
- seeds: 16 (definition_term, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-tasviriy-sanat`
- `2-sinf-tasviriy-sanat`
- `6-sinf-tasviriy-sanat`
- `7-sinf-tasviriy-sanat`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tasviriy-sanat
python content/tools/build_knowledge_graph.py --subject tasviriy-sanat
python content/tools/build_book_structure.py --subject tasviriy-sanat
python content/tools/sync_profiles.py --subject tasviriy-sanat
python content/tools/validate_structure.py --subject tasviriy-sanat
```
