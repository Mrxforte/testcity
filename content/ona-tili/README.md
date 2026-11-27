<!-- generated: content/tools/sync_readmes.py -->
# Ona tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · app katalogida

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `questions` · **Kitoblar:** 21 (18 tayyor) · **Bet:** 3051 · **Chunk:** 756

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|---|
| `1-sinf-alifbe` | 2020 | 80 | 2 | 0.01 | 0.02 | 1.00 | 1 | 2 | — |
| `1-sinf-nutq-ostirish-maxsus` | 2019 | 96 | 47 | 0.46 | 0.46 | 1.00 | 2 | 65 | — |
| `1-sinf-ona-tili` | 2019 | 112 | 3 | 0.61 | 0.61 | 1.00 | 5 | 140 | ✅ |
| `1-sinf-oqish` | 2019 | 128 | 6 | 0.31 | 0.32 | 1.00 | 3 | 57 | ✅ |
| `1-sinf-yozuv-daftari` | 2020 | 72 | 12 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ image_only_workbook |
| `10-sinf-ona-tili` | 2020 | 96 | 42 | 0.91 | 0.91 | 1.00 | 7 | 280 | ✅ |
| `11-sinf-ona-tili-1-qism` | 2018 | 13 | 2 | 0.62 | 0.67 | 1.00 | 4 | 16 | ✅ |
| `11-sinf-ona-tili-2-qism` | 2020 | 96 | 33 | 0.90 | 0.90 | 1.00 | 7 | 269 | ✅ |
| `2-sinf-ona-tili` | 2018 | 144 | 38 | 0.60 | 0.60 | 1.00 | 6 | 175 | ✅ |
| `2-sinf-oqish` | 2018 | 177 | 48 | 0.60 | 0.60 | 1.00 | 3 | 172 | ✅ |
| `3-sinf-ona-tili` | 2019 | 152 | 11 | 0.61 | 0.61 | 1.00 | 6 | 195 | ✅ |
| `3-sinf-oqish` | 2019 | 283 | 48 | 0.33 | 0.33 | 0.71 | 4 | 149 | ✅ |
| `3-sinf-oqish-metodika` | 2016 | 176 | 36 | 0.69 | 0.69 | 1.00 | 5 | 352 | ✅ |
| `4-sinf-ona-tili` | 2017 | 192 | 43 | 0.45 | 0.45 | 1.00 | 5 | 166 | ✅ |
| `4-sinf-oqish` | 2020 | 160 | 39 | 0.49 | 0.50 | 1.00 | 3 | 145 | ✅ |
| `4-sinf-oqish-metodika` | 2017 | 240 | 9 | 0.63 | 0.63 | 1.00 | 5 | 512 | ✅ |
| `5-sinf-ona-tili` | 2020 | 192 | 67 | 0.84 | 0.84 | 1.00 | 7 | 460 | ✅ |
| `6-sinf-ona-tili` | 2017 | 208 | 82 | 0.87 | 0.87 | 1.00 | 7 | 965 | ✅ |
| `7-sinf-ona-tili` | 2017 | 160 | 49 | 0.84 | 0.84 | 1.00 | 7 | 517 | ✅ |
| `8-sinf-ona-tili` | 2019 | 144 | 93 | 0.88 | 0.88 | 1.00 | 7 | 716 | ✅ |
| `9-sinf-ona-tili` | 2014 | 130 | 46 | 0.72 | 0.72 | 1.00 | 7 | 504 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `question` | 1934 | number, question |
| `rule` | 1111 | box, statement |
| `exercise` | 1043 | number, task |
| `section` | 697 | chapter, marker, number, title |
| `task` | 667 | number, task |
| `definition` | 241 | definition, term |
| `example` | 164 | marker, text |

## Bilim grafi

- entities: 6457
- relations: 6874
- seeds: 732 (definition_term, rule_topic, term_definition)

## Manba emas (o'qiladigan matn yo'q)

Bu kitoblarda faqat rasm, raqam va mashq kataklari bor — OCR ham matn bermaydi, shuning uchun savol manbasi sifatida ishlatilmaydi:

- `1-sinf-yozuv-daftari` — 1-sinf yozuv daftari: harflarni chizish mashqlari, o'qiladigan matn yo'q. 300 dpi OCR ham matn bermadi (34 belgi/bet) — savol manbasi sifatida ishlatilmaydi.

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ona-tili
python content/tools/build_knowledge_graph.py --subject ona-tili
python content/tools/build_book_structure.py --subject ona-tili
python content/tools/sync_profiles.py --subject ona-tili
python content/tools/validate_structure.py --subject ona-tili
```
