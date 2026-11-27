<!-- generated: content/tools/sync_readmes.py -->
# Matematika — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `problem_solving` · oila: `problem` · app katalogida

Fan turi: hisoblash fan (formula, masala, teorema, birlik).

**Holat:** `questions` · **Kitoblar:** 17 (16 tayyor) · **Bet:** 3073 · **Chunk:** 451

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|---|
| `1-sinf-matematika` | 2019 | 160 | 20 | 0.85 | 0.98 | 1.00 | 8 | 743 | ✅ |
| `1-sinf-matematika-daftari` | 2019 | 72 | 9 | 0.12 | 0.00 | 1.00 | 1 | 9 | ⛔ image_only_workbook |
| `10-sinf-matematika` | 2015 | 144 | 18 | 0.94 | 0.95 | 1.00 | 8 | 1079 | ✅ |
| `11-sinf-matematika-1-qism` | 2017 | 192 | 24 | 0.97 | 0.97 | 1.00 | 8 | 2499 | ✅ |
| `11-sinf-matematika-2-qism` | 2018 | 192 | 8 | 0.96 | 0.96 | 1.00 | 8 | 1965 | ✅ |
| `2-sinf-matematika` | 2018 | 208 | 26 | 0.98 | 0.99 | 1.00 | 7 | 1629 | ✅ |
| `3-sinf-matematika` | 2019 | 213 | 27 | 0.96 | 0.97 | 1.00 | 8 | 1462 | ✅ |
| `4-sinf-matematika` | 2020 | 212 | 27 | 0.95 | 0.97 | 1.00 | 7 | 1776 | ✅ |
| `5-sinf-matematika-1-qism` | 2020 | 144 | 34 | 0.97 | 0.97 | 1.00 | 8 | 1888 | ✅ |
| `5-sinf-matematika-2-qism` | 2020 | 144 | 24 | 0.97 | 0.97 | 1.00 | 8 | 1831 | ✅ |
| `6-sinf-matematika` | 2017 | 240 | 30 | 0.70 | 0.70 | 1.00 | 6 | 4092 | ✅ |
| `7-sinf-algebra` | 2017 | 192 | 24 | 0.97 | 0.97 | 1.00 | 8 | 2698 | ✅ |
| `7-sinf-geometriya` | 2017 | 160 | 55 | 0.91 | 0.95 | 1.00 | 8 | 2157 | ✅ |
| `8-sinf-algebra` | 2019 | 240 | 30 | 0.97 | 0.97 | 1.00 | 8 | 2301 | ✅ |
| `8-sinf-geometriya` | 2014 | 160 | 20 | 0.99 | 0.99 | 1.00 | 4 | 3219 | ✅ |
| `9-sinf-algebra` | 2019 | 240 | 30 | 0.98 | 0.98 | 1.00 | 8 | 2748 | ✅ |
| `9-sinf-geometriya` | 2019 | 160 | 45 | 0.94 | 0.94 | 1.00 | 8 | 1736 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 25589 | number, prompt |
| `formula` | 3171 | expression, lhs, rhs |
| `unit` | 2256 | unit, value |
| `figure` | 1391 | caption |
| `definition` | 481 | definition, term |
| `section` | 399 | chapter, number, title |
| `rule` | 317 | rule, statement |
| `theorem` | 228 | name, statement |

## Bilim grafi

- entities: 7407
- relations: 7104
- seeds: 828 (definition_term, rule_topic, term_definition)

## Manba emas (o'qiladigan matn yo'q)

Bu kitoblarda faqat rasm, raqam va mashq kataklari bor — OCR ham matn bermaydi, shuning uchun savol manbasi sifatida ishlatilmaydi:

- `1-sinf-matematika-daftari` — 1-sinf matematika daftari: sahifalarda faqat raqam, amal belgilari va mashq kataklari bor. 300 dpi OCR ham matn bermadi (48 belgi/bet) — savol manbasi sifatida ishlatilmaydi.

## Buyruqlar

```bash
python content/tools/sync_content.py --subject matematika
python content/tools/build_knowledge_graph.py --subject matematika
python content/tools/build_book_structure.py --subject matematika
python content/tools/sync_profiles.py --subject matematika
python content/tools/validate_structure.py --subject matematika
```
