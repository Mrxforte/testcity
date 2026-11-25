<!-- generated: content/tools/sync_readmes.py -->
# Tabiiy-Fanlar — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · faqat kontent (app katalogida hali yo'q)

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 1 (1 tayyor) · **Bet:** 166 · **Chunk:** 21

```
content/tabiiy-fanlar/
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
| `5-sinf-tabiiy-fanlar` | 2024 | 166 | 21 | 0.73 | 0.74 | 1.00 | 9 | 532 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 301 | number, task |
| `process` | 76 | name, statement |
| `experiment` | 74 | description, tool |
| `definition` | 26 | definition, term |
| `section` | 21 | number, title |
| `table` | 17 | caption |
| `figure` | 13 | caption |
| `quantity` | 3 | name, unit, value |
| `law` | 1 | name, statement |

## Bilim grafi

- entities: 141
- relations: 145
- seeds: 42 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tabiiy-fanlar
python content/tools/build_knowledge_graph.py --subject tabiiy-fanlar
python content/tools/build_book_structure.py --subject tabiiy-fanlar
python content/tools/sync_profiles.py --subject tabiiy-fanlar
python content/tools/validate_structure.py --subject tabiiy-fanlar
```
