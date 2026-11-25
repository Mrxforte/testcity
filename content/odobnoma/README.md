<!-- generated: content/tools/sync_readmes.py -->
# Odobnoma — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 4 (3 tayyor) · **Bet:** 336 · **Chunk:** 42

```
content/odobnoma/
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
| `1-sinf-odobnoma` | 2019 | 64 | 8 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-odobnoma` | 2018 | 80 | 10 | 0.59 | 0.59 | 6 | 128 | ✅ |
| `3-sinf-odobnoma` | 2019 | 96 | 12 | 0.68 | 0.68 | 6 | 226 | ✅ |
| `4-sinf-odobnoma` | 2017 | 96 | 12 | 0.76 | 0.78 | 7 | 301 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 387 | number, task |
| `rule` | 80 | name, statement |
| `definition` | 76 | definition, term |
| `date` | 63 | statement, year |
| `section` | 34 | number, title |
| `concept` | 9 | name, statement |
| `event` | 6 | statement, year |

## Bilim grafi

- entities: 57
- relations: 36
- seeds: 8 (definition_term, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-odobnoma`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject odobnoma
python content/tools/build_knowledge_graph.py --subject odobnoma
python content/tools/build_book_structure.py --subject odobnoma
python content/tools/sync_profiles.py --subject odobnoma
python content/tools/validate_structure.py --subject odobnoma
```
