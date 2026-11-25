<!-- generated: content/tools/sync_readmes.py -->
# Iqtisod — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `economics` · faqat kontent (app katalogida hali yo'q)

Fan turi: iqtisodiy fan (ko'rsatkich, qonun, jarayon).

**Holat:** `questions` · **Kitoblar:** 3 (3 tayyor) · **Bet:** 464 · **Chunk:** 58

```
content/iqtisod/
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
| `11-sinf-tadbirkorlik` | 2018 | 144 | 18 | 0.96 | 0.96 | 1.00 | 7 | 817 | ✅ |
| `8-sinf-iqtisodiy-bilim-asoslari` | 2019 | 160 | 20 | 0.95 | 0.95 | 1.00 | 7 | 1358 | ✅ |
| `9-sinf-iqtisodiy-bilimlar` | 2019 | 160 | 20 | 0.93 | 0.93 | 1.00 | 7 | 1183 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 1631 | number, task |
| `process` | 993 | name, statement |
| `definition` | 490 | definition, term |
| `law` | 118 | name, statement |
| `section` | 58 | number, title |
| `indicator` | 34 | name, unit, value |
| `statistic` | 34 | subject, unit, value |

## Bilim grafi

- entities: 629
- relations: 1003
- seeds: 810 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject iqtisod
python content/tools/build_knowledge_graph.py --subject iqtisod
python content/tools/build_book_structure.py --subject iqtisod
python content/tools/sync_profiles.py --subject iqtisod
python content/tools/validate_structure.py --subject iqtisod
```
