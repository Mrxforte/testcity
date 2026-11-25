<!-- generated: content/tools/sync_readmes.py -->
# Vatan-Tuygusi — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 2 (2 tayyor) · **Bet:** 232 · **Chunk:** 29

```
content/vatan-tuygusi/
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
| `5-sinf-vatan-tuygusi` | 2015 | 112 | 14 | 0.87 | 0.87 | 1.00 | 6 | 410 | ✅ |
| `6-sinf-vatan-tuygusi` | 2015 | 120 | 15 | 0.88 | 0.88 | 1.00 | 7 | 545 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 512 | number, task |
| `date` | 260 | statement, year |
| `concept` | 58 | name, statement |
| `rule` | 47 | name, statement |
| `definition` | 45 | definition, term |
| `section` | 29 | number, title |
| `event` | 4 | statement, year |

## Bilim grafi

- entities: 127
- relations: 139
- seeds: 48 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject vatan-tuygusi
python content/tools/build_knowledge_graph.py --subject vatan-tuygusi
python content/tools/build_book_structure.py --subject vatan-tuygusi
python content/tools/sync_profiles.py --subject vatan-tuygusi
python content/tools/validate_structure.py --subject vatan-tuygusi
```
