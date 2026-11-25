<!-- generated: content/tools/sync_readmes.py -->
# Informatika — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `problem_solving` · oila: `problem` · app katalogida

Fan turi: hisoblash fan (formula, masala, teorema, birlik).

**Holat:** `questions` · **Kitoblar:** 7 (6 tayyor) · **Bet:** 1241 · **Chunk:** 131

```
content/informatika/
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
| `10-sinf-informatika` | 2017 | 160 | 20 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `11-sinf-informatika` | 2018 | 376 | 47 | 0.94 | 0.94 | 9 | 2463 | ✅ |
| `5-sinf-informatika` | 2020 | 114 | 15 | 0.89 | 0.89 | 9 | 763 | ✅ |
| `6-sinf-informatika` | 2017 | 276 | 8 | 0.71 | 0.71 | 9 | 612 | ✅ |
| `7-sinf-informatika` | 2017 | 89 | 12 | 0.92 | 0.92 | 9 | 466 | ✅ |
| `8-sinf-informatika` | 2020 | 112 | 14 | 0.70 | 0.70 | 6 | 561 | ✅ |
| `9-sinf-informatika` | 2020 | 114 | 15 | 0.96 | 0.96 | 9 | 1846 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 3276 | number, prompt |
| `command` | 1511 | name, statement |
| `figure` | 865 | caption |
| `formula` | 342 | expression, lhs, rhs |
| `algorithm` | 171 | name, statement |
| `unit` | 158 | unit, value |
| `rule` | 152 | rule, statement |
| `definition` | 125 | definition, term |
| `section` | 111 | number, title |

## Bilim grafi

- entities: 3236
- relations: 3244
- seeds: 165 (definition_term, rule_topic, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `10-sinf-informatika`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject informatika
python content/tools/build_knowledge_graph.py --subject informatika
python content/tools/build_book_structure.py --subject informatika
python content/tools/sync_profiles.py --subject informatika
python content/tools/validate_structure.py --subject informatika
```
