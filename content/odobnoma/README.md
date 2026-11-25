<!-- generated: content/tools/sync_readmes.py -->
# Odobnoma — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 4 (4 tayyor) · **Bet:** 336 · **Chunk:** 42

```
content/odobnoma/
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
| `1-sinf-odobnoma` | 2019 | 64 | 8 | 0.42 | 0.43 | 1.00 | 5 | 56 | ✅ |
| `2-sinf-odobnoma` | 2018 | 80 | 10 | 0.59 | 0.59 | 1.00 | 6 | 121 | ✅ |
| `3-sinf-odobnoma` | 2019 | 96 | 12 | 0.68 | 0.68 | 1.00 | 6 | 220 | ✅ |
| `4-sinf-odobnoma` | 2017 | 96 | 12 | 0.76 | 0.78 | 1.00 | 7 | 291 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 418 | number, task |
| `rule` | 90 | name, statement |
| `definition` | 70 | definition, term |
| `date` | 53 | statement, year |
| `section` | 42 | number, title |
| `concept` | 9 | name, statement |
| `event` | 6 | statement, year |

## Bilim grafi

- entities: 178
- relations: 197
- seeds: 84 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject odobnoma
python content/tools/build_knowledge_graph.py --subject odobnoma
python content/tools/build_book_structure.py --subject odobnoma
python content/tools/sync_profiles.py --subject odobnoma
python content/tools/validate_structure.py --subject odobnoma
```
