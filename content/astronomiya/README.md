<!-- generated: content/tools/sync_readmes.py -->
# Astronomiya — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · faqat kontent (app katalogida hali yo'q)

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 1 (1 tayyor) · **Bet:** 176 · **Chunk:** 22

```
content/astronomiya/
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
| `11-sinf-astronomiya` | 2018 | 176 | 22 | 0.94 | 0.94 | 1.00 | 9 | 952 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 243 | number, task |
| `figure` | 224 | caption |
| `process` | 181 | name, statement |
| `quantity` | 107 | name, unit, value |
| `definition` | 102 | definition, term |
| `experiment` | 58 | description, tool |
| `section` | 22 | number, title |
| `law` | 11 | name, statement |
| `table` | 4 | caption |

## Bilim grafi

- entities: 270
- relations: 343
- seeds: 126 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject astronomiya
python content/tools/build_knowledge_graph.py --subject astronomiya
python content/tools/build_book_structure.py --subject astronomiya
python content/tools/sync_profiles.py --subject astronomiya
python content/tools/validate_structure.py --subject astronomiya
```
