<!-- generated: content/tools/sync_readmes.py -->
# Ozbek-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 4 (3 tayyor) · **Bet:** 595 · **Chunk:** 81

```
content/ozbek-tili/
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
| `5-sinf-ozbek-tili` | 2024 | 163 | 21 | 0.91 | 0.94 | 8 | 1270 | ✅ |
| `6-sinf-ozbek-tili` | 2022 | 176 | 22 | 0.98 | 0.99 | 8 | 1869 | ✅ |
| `8-sinf-ozbek-tili` | 2019 | 128 | 22 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `9-sinf-ozbek-tili` | 2019 | 128 | 16 | 0.98 | 0.98 | 8 | 2099 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 1961 | number, task |
| `caption` | 1659 | text |
| `vocabulary` | 1155 | translation, word |
| `passage` | 244 | prompt |
| `dialogue` | 108 | line |
| `section` | 59 | number, title |
| `figure` | 27 | caption |
| `grammar_rule` | 25 | rule, statement |

## Bilim grafi

- entities: 4398
- relations: 4339
- seeds: 0

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `8-sinf-ozbek-tili`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ozbek-tili
python content/tools/build_knowledge_graph.py --subject ozbek-tili
python content/tools/build_book_structure.py --subject ozbek-tili
python content/tools/sync_profiles.py --subject ozbek-tili
python content/tools/validate_structure.py --subject ozbek-tili
```
