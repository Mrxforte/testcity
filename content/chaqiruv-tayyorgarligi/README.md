<!-- generated: content/tools/sync_readmes.py -->
# Chaqiruv-Tayyorgarligi — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 3 (3 tayyor) · **Bet:** 550 · **Chunk:** 69

```
content/chaqiruv-tayyorgarligi/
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
| `10-sinf-chaquvga-qadar-boshlangich-tayyorgarlik` | 2024 | 158 | 20 | 0.74 | 0.75 | 1.00 | 8 | 479 | ✅ |
| `10-sinf-chaquvga-qadar-boshlangich-tayyorgarlik-2017-1nashr` | 2017 | 192 | 24 | 0.92 | 0.92 | 1.00 | 8 | 674 | ✅ |
| `11-sinf-chaquvga-qadar-boshlangich-tayyorgarlik` | 2018 | 200 | 25 | 0.45 | 0.88 | 1.00 | 8 | 257 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 529 | number, task |
| `figure` | 254 | caption |
| `technique` | 220 | name, steps |
| `definition` | 132 | definition, term |
| `safety` | 131 | keyword, rule |
| `section` | 69 | number, title |
| `tool` | 38 | name, purpose |
| `material` | 37 | name, usage |

## Bilim grafi

- entities: 496
- relations: 551
- seeds: 230 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject chaqiruv-tayyorgarligi
python content/tools/build_knowledge_graph.py --subject chaqiruv-tayyorgarligi
python content/tools/build_book_structure.py --subject chaqiruv-tayyorgarligi
python content/tools/sync_profiles.py --subject chaqiruv-tayyorgarligi
python content/tools/validate_structure.py --subject chaqiruv-tayyorgarligi
```
