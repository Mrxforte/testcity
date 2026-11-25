<!-- generated: content/tools/sync_readmes.py -->
# Jismoniy-Tarbiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 8 (7 tayyor) · **Bet:** 1168 · **Chunk:** 148

```
content/jismoniy-tarbiya/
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
| `1-sinf-jismoniy-tarbiya` | 2018 | 64 | 8 | 0.00 | 0.00 | 0 | 0 | ⛔ no_text_layer |
| `2-sinf-jismoniy-tarbiya` | 2018 | 136 | 17 | 0.80 | 0.83 | 7 | 393 | ✅ |
| `3-sinf-jismoniy-tarbiya` | 2016 | 168 | 23 | 0.90 | 0.90 | 7 | 731 | ✅ |
| `4-sinf-jismoniy-tarbiya` | 2017 | 176 | 22 | 0.83 | 0.87 | 7 | 660 | ✅ |
| `5-sinf-jismoniy-tarbiya-5-6` | 2015 | 160 | 20 | 0.87 | 0.87 | 8 | 950 | ✅ |
| `6-sinf-jismoniy-tarbiya` | 2015 | 160 | 20 | 0.87 | 0.87 | 8 | 950 | ✅ |
| `7-sinf-jismoniy-tarbiya` | 2017 | 152 | 19 | 0.87 | 0.89 | 8 | 711 | ✅ |
| `8-sinf-jismoniy-tarbiya` | 2017 | 152 | 19 | 0.87 | 0.89 | 8 | 711 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 2204 | number, task |
| `technique` | 986 | name, steps |
| `tool` | 787 | name, purpose |
| `figure` | 782 | caption |
| `section` | 140 | number, title |
| `definition` | 131 | definition, term |
| `safety` | 68 | keyword, rule |
| `material` | 8 | name, usage |

## Bilim grafi

- entities: 276
- relations: 197
- seeds: 39 (definition_term, term_definition)

## OCR kerak

Quyidagi kitoblarda matn qatlami yo'q yoki glif kodlari bilan chiqqan:

- `1-sinf-jismoniy-tarbiya`

Tiklash: `python content/tools/ocr_pdf_book.py --pdf <pdf> --out <txt>` (RULES.md G1).

## Buyruqlar

```bash
python content/tools/sync_content.py --subject jismoniy-tarbiya
python content/tools/build_knowledge_graph.py --subject jismoniy-tarbiya
python content/tools/build_book_structure.py --subject jismoniy-tarbiya
python content/tools/sync_profiles.py --subject jismoniy-tarbiya
python content/tools/validate_structure.py --subject jismoniy-tarbiya
```
