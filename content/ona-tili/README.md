<!-- generated: content/tools/sync_readmes.py -->
# Ona tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · app katalogida

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `questions` · **Kitoblar:** 21 (15 tayyor) · **Bet:** 3051 · **Chunk:** 787

```
content/ona-tili/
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
| `1-sinf-alifbe` | 2020 | 80 | 2 | 0.01 | 0.01 | 1 | 2 | — |
| `1-sinf-nutq-ostirish-maxsus` | 2019 | 96 | 47 | 0.46 | 0.46 | 2 | 65 | — |
| `1-sinf-ona-tili` | 2019 | 112 | 3 | 0.61 | 0.61 | 5 | 140 | ✅ |
| `1-sinf-oqish` | 2019 | 128 | 22 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `1-sinf-yozuv-daftari` | 2020 | 72 | 12 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `10-sinf-ona-tili` | 2020 | 96 | 42 | 0.91 | 0.91 | 7 | 280 | ✅ |
| `11-sinf-ona-tili-1-qism` | 2018 | 13 | 2 | 0.62 | 0.67 | 4 | 16 | ✅ |
| `11-sinf-ona-tili-2-qism` | 2020 | 96 | 33 | 0.90 | 0.90 | 7 | 269 | ✅ |
| `2-sinf-ona-tili` | 2018 | 144 | 38 | 0.60 | 0.60 | 6 | 175 | ✅ |
| `2-sinf-oqish` | 2018 | 177 | 48 | 0.60 | 0.60 | 3 | 172 | ✅ |
| `3-sinf-ona-tili` | 2019 | 152 | 26 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `3-sinf-oqish` | 2019 | 283 | 48 | 0.33 | 0.33 | 4 | 149 | — |
| `3-sinf-oqish-metodika` | 2016 | 176 | 36 | 0.69 | 0.69 | 5 | 352 | ✅ |
| `4-sinf-ona-tili` | 2017 | 192 | 43 | 0.45 | 0.45 | 5 | 166 | ✅ |
| `4-sinf-oqish` | 2020 | 160 | 39 | 0.49 | 0.50 | 3 | 145 | ✅ |
| `4-sinf-oqish-metodika` | 2017 | 240 | 9 | 0.63 | 0.63 | 5 | 512 | ✅ |
| `5-sinf-ona-tili` | 2020 | 192 | 67 | 0.84 | 0.84 | 7 | 460 | ✅ |
| `6-sinf-ona-tili` | 2017 | 208 | 82 | 0.87 | 0.87 | 7 | 965 | ✅ |
| `7-sinf-ona-tili` | 2017 | 160 | 49 | 0.84 | 0.84 | 7 | 517 | ✅ |
| `8-sinf-ona-tili` | 2019 | 144 | 93 | 0.88 | 0.88 | 7 | 716 | ✅ |
| `9-sinf-ona-tili` | 2014 | 130 | 46 | 0.72 | 0.72 | 7 | 504 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `question` | 1850 | number, question |
| `rule` | 1102 | box, statement |
| `exercise` | 960 | number, task |
| `section` | 680 | chapter, marker, number, title |
| `task` | 667 | number, task |
| `definition` | 228 | definition, term |
| `example` | 118 | marker, text |

## Bilim grafi

- entities: 6193
- relations: 6667
- seeds: 704 (definition_term, rule_topic, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-oqish`
- `1-sinf-yozuv-daftari`
- `3-sinf-ona-tili`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ona-tili
python content/tools/build_knowledge_graph.py --subject ona-tili
python content/tools/build_book_structure.py --subject ona-tili
python content/tools/sync_profiles.py --subject ona-tili
python content/tools/validate_structure.py --subject ona-tili
```
