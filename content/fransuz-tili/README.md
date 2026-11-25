<!-- generated: content/tools/sync_readmes.py -->
# Fransuz-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 15 (11 tayyor) · **Bet:** 2226 · **Chunk:** 314

```
content/fransuz-tili/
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
| `1-sinf-fransuz-tili` | 2019 | 104 | 13 | 0.38 | 0.43 | 0.85 | 5 | 97 | ✅ |
| `10-sinf-fransuz-tili` | 2017 | 224 | 38 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `11-sinf-fransuz-tili` | 2016 | 224 | 38 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-fransuz-tili-daftar` | 2019 | 80 | 10 | 0.89 | 0.88 | 1.00 | 6 | 256 | ✅ |
| `3-sinf-fransuz-tili` | 2020 | 120 | 15 | 0.98 | 0.98 | 1.00 | 8 | 671 | ✅ |
| `3-sinf-fransuz-tili-daftar` | 2019 | 80 | 10 | 0.99 | 0.99 | 1.00 | 6 | 338 | ✅ |
| `4-sinf-fransuz-tili` | 2019 | 81 | 11 | 0.99 | 0.99 | 1.00 | 5 | 549 | ✅ |
| `5-sinf-fransuz-tili` | 2017 | 160 | 20 | 0.28 | 0.83 | 1.00 | 5 | 227 | ✅ |
| `5-sinf-fransuz-tili-daftar` | 2017 | 160 | 20 | 0.28 | 0.84 | 1.00 | 6 | 240 | ✅ |
| `5-sinf-fransuz-tili-metodika` | 2017 | 160 | 20 | 0.99 | 0.99 | 1.00 | 8 | 2329 | ✅ |
| `6-sinf-fransuz-tili` | 2018 | 161 | 27 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `6-sinf-fransuz-tili-metodika` | 2018 | 192 | 32 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `7-sinf-fransuz-tili` | 2019 | 160 | 20 | 0.94 | 0.94 | 1.00 | 8 | 2243 | ✅ |
| `8-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.98 | 0.98 | 1.00 | 8 | 1959 | ✅ |
| `9-sinf-fransuz-tili` | 2014 | 160 | 20 | 0.98 | 0.99 | 1.00 | 8 | 2714 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 4826 | text |
| `exercise` | 3452 | number, task |
| `vocabulary` | 2570 | translation, word |
| `dialogue` | 261 | line |
| `passage` | 177 | prompt |
| `section` | 145 | number, title |
| `figure` | 135 | caption |
| `grammar_rule` | 57 | rule, statement |

## Bilim grafi

- entities: 8410
- relations: 8278
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `10-sinf-fransuz-tili` (no_text_layer)
- `11-sinf-fransuz-tili` (no_text_layer)
- `6-sinf-fransuz-tili` (no_text_layer)
- `6-sinf-fransuz-tili-metodika` (no_text_layer)

Tiklash: `python content/tools/ocr_blocked_books.py --subject fransuz-tili --install --dpi 150` (RULES.md 7.2).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject fransuz-tili
python content/tools/build_knowledge_graph.py --subject fransuz-tili
python content/tools/build_book_structure.py --subject fransuz-tili
python content/tools/sync_profiles.py --subject fransuz-tili
python content/tools/validate_structure.py --subject fransuz-tili
```
