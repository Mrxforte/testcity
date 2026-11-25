<!-- generated: content/tools/sync_readmes.py -->
# Musiqa — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 7 (5 tayyor) · **Bet:** 703 · **Chunk:** 89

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|---|
| `1-sinf-musiqa` | 2019 | 64 | 8 | 0.11 | 0.15 | 0.38 | 2 | 17 | — |
| `2-sinf-musiqa` | 2018 | 72 | 9 | 0.21 | 0.24 | 0.89 | 6 | 51 | ✅ |
| `3-sinf-musiqa` | 2019 | 108 | 14 | 0.33 | 0.40 | 1.00 | 7 | 109 | ✅ |
| `4-sinf-musiqa` | 2020 | 115 | 15 | 0.78 | 0.79 | 1.00 | 7 | 278 | ✅ |
| `5-sinf-musiqa` | 2020 | 96 | 12 | 0.67 | 0.68 | 1.00 | 7 | 212 | ✅ |
| `6-sinf-musiqa` | 2017 | 88 | 11 | 0.62 | 0.63 | 1.00 | 6 | 235 | ✅ |
| `7-sinf-musiqa` | 2017 | 160 | 20 | 0.00 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 557 | number, task |
| `definition` | 163 | definition, term |
| `tool` | 75 | name, purpose |
| `technique` | 56 | name, steps |
| `section` | 27 | number, title |
| `material` | 14 | name, usage |
| `figure` | 7 | caption |
| `safety` | 3 | keyword, rule |

## Bilim grafi

- entities: 39
- relations: 22
- seeds: 2 (term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `7-sinf-musiqa` (no_text_layer)

Tiklash: `python content/tools/ocr_blocked_books.py --subject musiqa --install --dpi 150` (RULES.md 7.2).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject musiqa
python content/tools/build_knowledge_graph.py --subject musiqa
python content/tools/build_book_structure.py --subject musiqa
python content/tools/sync_profiles.py --subject musiqa
python content/tools/validate_structure.py --subject musiqa
```
