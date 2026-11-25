<!-- generated: content/tools/sync_readmes.py -->
# Matematika — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `problem_solving` · oila: `problem` · app katalogida

Fan turi: hisoblash fan (formula, masala, teorema, birlik).

**Holat:** `questions` · **Kitoblar:** 17 (12 tayyor) · **Bet:** 3073 · **Chunk:** 442

```
content/matematika/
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
| `1-sinf-matematika` | 2019 | 160 | 20 | 0.85 | 0.98 | 8 | 743 | ✅ |
| `1-sinf-matematika-daftari` | 2019 | 72 | 0 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `10-sinf-matematika` | 2015 | 144 | 18 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `11-sinf-matematika-1-qism` | 2017 | 192 | 24 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `11-sinf-matematika-2-qism` | 2018 | 192 | 8 | 0.96 | 0.96 | 8 | 1965 | ✅ |
| `2-sinf-matematika` | 2018 | 208 | 26 | 0.98 | 0.99 | 7 | 1629 | ✅ |
| `3-sinf-matematika` | 2019 | 213 | 27 | 0.96 | 0.97 | 8 | 1462 | ✅ |
| `4-sinf-matematika` | 2020 | 212 | 27 | 0.95 | 0.97 | 7 | 1776 | ✅ |
| `5-sinf-matematika-1-qism` | 2020 | 144 | 34 | 0.97 | 0.97 | 8 | 1888 | ✅ |
| `5-sinf-matematika-2-qism` | 2020 | 144 | 24 | 0.97 | 0.97 | 8 | 1831 | ✅ |
| `6-sinf-matematika` | 2017 | 240 | 30 | 0.70 | 0.70 | 6 | 4092 | ✅ |
| `7-sinf-algebra` | 2017 | 192 | 24 | 0.98 | 0.98 | 8 | 2699 | ✅ |
| `7-sinf-geometriya` | 2017 | 160 | 55 | 0.91 | 0.95 | 8 | 2157 | ✅ |
| `8-sinf-algebra` | 2019 | 240 | 30 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `8-sinf-geometriya` | 2014 | 160 | 20 | 0.99 | 0.99 | 4 | 3219 | ✅ |
| `9-sinf-algebra` | 2019 | 240 | 30 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `9-sinf-geometriya` | 2019 | 160 | 45 | 0.94 | 0.94 | 8 | 1737 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 20006 | number, prompt |
| `unit` | 1929 | unit, value |
| `formula` | 1263 | expression, lhs, rhs |
| `figure` | 1051 | caption |
| `section` | 297 | chapter, number, title |
| `definition` | 270 | definition, term |
| `rule` | 221 | rule, statement |
| `theorem` | 170 | name, statement |

## Bilim grafi

- entities: 0
- relations: 0
- seeds: 0 (definition_term, rule_topic, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-matematika-daftari`
- `10-sinf-matematika`
- `11-sinf-matematika-1-qism`
- `8-sinf-algebra`
- `9-sinf-algebra`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject matematika
python content/tools/build_knowledge_graph.py --subject matematika
python content/tools/build_book_structure.py --subject matematika
python content/tools/sync_profiles.py --subject matematika
python content/tools/validate_structure.py --subject matematika
```
