<!-- generated: content/tools/sync_readmes.py -->
# Manaviyat-Asoslari — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 2 (2 tayyor) · **Bet:** 288 · **Chunk:** 36

```
content/manaviyat-asoslari/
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
| `10-sinf-manaviyat-asoslari` | 2018 | 144 | 18 | 0.93 | 0.94 | 1.00 | 6 | 533 | ✅ |
| `11-sinf-manaviyat-asoslari` | 2018 | 144 | 18 | 0.93 | 0.94 | 1.00 | 6 | 533 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 628 | number, task |
| `rule` | 144 | name, statement |
| `concept` | 106 | name, statement |
| `date` | 92 | statement, year |
| `definition` | 60 | definition, term |
| `section` | 36 | number, title |

## Bilim grafi

- entities: 156
- relations: 174
- seeds: 88 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject manaviyat-asoslari
python content/tools/build_knowledge_graph.py --subject manaviyat-asoslari
python content/tools/build_book_structure.py --subject manaviyat-asoslari
python content/tools/sync_profiles.py --subject manaviyat-asoslari
python content/tools/validate_structure.py --subject manaviyat-asoslari
```
