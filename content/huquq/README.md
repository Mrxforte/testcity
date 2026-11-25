<!-- generated: content/tools/sync_readmes.py -->
# Huquq — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 4 (4 tayyor) · **Bet:** 681 · **Chunk:** 86

```
content/huquq/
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
| `10-sinf-davlat-va-huquq` | 2017 | 144 | 18 | 0.89 | 0.89 | 1.00 | 7 | 697 | ✅ |
| `11-sinf-davlat-va-huquq` | 2018 | 144 | 18 | 0.92 | 0.92 | 1.00 | 7 | 560 | ✅ |
| `8-sinf-ozbekiston-davlati-va-huquqi-asoslari` | 2019 | 192 | 24 | 0.97 | 0.97 | 1.00 | 7 | 1573 | ✅ |
| `9-sinf-konstitutsiyaviy-huquq-asoslari` | 2019 | 201 | 26 | 0.98 | 0.98 | 1.00 | 7 | 1528 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 1912 | number, task |
| `rule` | 1569 | name, statement |
| `date` | 385 | statement, year |
| `definition` | 328 | definition, term |
| `section` | 86 | number, title |
| `concept` | 69 | name, statement |
| `event` | 9 | statement, year |

## Bilim grafi

- entities: 545
- relations: 758
- seeds: 552 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject huquq
python content/tools/build_knowledge_graph.py --subject huquq
python content/tools/build_book_structure.py --subject huquq
python content/tools/sync_profiles.py --subject huquq
python content/tools/validate_structure.py --subject huquq
```
