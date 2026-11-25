<!-- generated: content/tools/sync_readmes.py -->
# Chizmachilik — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 2 (2 tayyor) · **Bet:** 201 · **Chunk:** 26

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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Bo'lim qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|---|
| `8-sinf-chizmachilik` | 2019 | 96 | 12 | 0.99 | 0.99 | 1.00 | 8 | 1031 | ✅ |
| `9-sinf-chizmachilik` | 2019 | 105 | 14 | 0.86 | 0.95 | 1.00 | 8 | 817 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `figure` | 763 | caption |
| `exercise` | 619 | number, task |
| `technique` | 277 | name, steps |
| `definition` | 97 | definition, term |
| `tool` | 36 | name, purpose |
| `section` | 26 | number, title |
| `material` | 19 | name, usage |
| `safety` | 11 | keyword, rule |

## Bilim grafi

- entities: 209
- relations: 273
- seeds: 138 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject chizmachilik
python content/tools/build_knowledge_graph.py --subject chizmachilik
python content/tools/build_book_structure.py --subject chizmachilik
python content/tools/sync_profiles.py --subject chizmachilik
python content/tools/validate_structure.py --subject chizmachilik
```
