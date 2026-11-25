<!-- generated: content/tools/sync_readmes.py -->
# Chizmachilik — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 2 (1 tayyor) · **Bet:** 201 · **Chunk:** 26

```
content/chizmachilik/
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
| `8-sinf-chizmachilik` | 2019 | 96 | 12 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `9-sinf-chizmachilik` | 2019 | 105 | 14 | 0.86 | 0.95 | 8 | 818 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `figure` | 329 | caption |
| `exercise` | 310 | number, task |
| `technique` | 107 | name, steps |
| `definition` | 43 | definition, term |
| `section` | 14 | number, title |
| `material` | 9 | name, usage |
| `safety` | 3 | keyword, rule |
| `tool` | 3 | name, purpose |

## Bilim grafi

- entities: 49
- relations: 37
- seeds: 38 (definition_term, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `8-sinf-chizmachilik`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject chizmachilik
python content/tools/build_knowledge_graph.py --subject chizmachilik
python content/tools/build_book_structure.py --subject chizmachilik
python content/tools/sync_profiles.py --subject chizmachilik
python content/tools/validate_structure.py --subject chizmachilik
```
