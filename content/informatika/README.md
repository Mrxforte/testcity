<!-- generated: content/tools/sync_readmes.py -->
# Informatika — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `problem_solving` · oila: `problem` · app katalogida

Fan turi: hisoblash fan (formula, masala, teorema, birlik).

**Holat:** `questions` · **Kitoblar:** 7 (7 tayyor) · **Bet:** 1241 · **Chunk:** 131

```
content/informatika/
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
| `10-sinf-informatika` | 2017 | 160 | 20 | 0.86 | 0.86 | 1.00 | 8 | 531 | ✅ |
| `11-sinf-informatika` | 2018 | 376 | 47 | 0.94 | 0.94 | 1.00 | 9 | 2441 | ✅ |
| `5-sinf-informatika` | 2020 | 114 | 15 | 0.89 | 0.89 | 1.00 | 9 | 761 | ✅ |
| `6-sinf-informatika` | 2017 | 276 | 8 | 0.71 | 0.71 | 1.00 | 9 | 611 | ✅ |
| `7-sinf-informatika` | 2017 | 89 | 12 | 0.92 | 0.92 | 1.00 | 9 | 466 | ✅ |
| `8-sinf-informatika` | 2020 | 112 | 14 | 0.70 | 0.70 | 1.00 | 6 | 558 | ✅ |
| `9-sinf-informatika` | 2020 | 114 | 15 | 0.96 | 0.96 | 1.00 | 9 | 1846 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 3483 | number, prompt |
| `command` | 1604 | name, statement |
| `figure` | 910 | caption |
| `formula` | 407 | expression, lhs, rhs |
| `rule` | 207 | rule, statement |
| `algorithm` | 171 | name, statement |
| `unit` | 170 | unit, value |
| `definition` | 131 | definition, term |
| `section` | 131 | number, title |

## Bilim grafi

- entities: 3555
- relations: 3549
- seeds: 168 (definition_term, rule_topic, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject informatika
python content/tools/build_knowledge_graph.py --subject informatika
python content/tools/build_book_structure.py --subject informatika
python content/tools/sync_profiles.py --subject informatika
python content/tools/validate_structure.py --subject informatika
```
