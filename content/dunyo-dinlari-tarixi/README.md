<!-- generated: content/tools/sync_readmes.py -->
# Dunyo-Dinlari-Tarixi — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 2 (2 tayyor) · **Bet:** 288 · **Chunk:** 36

```
content/dunyo-dinlari-tarixi/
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

| Kitob | Nashr | Bet | Chunk | Qamrov | Matn qamrovi | Fakt turi | Yozuv | Tayyor |
|---|---|---|---|---|---|---|---|---|
| `10-sinf-dunyo-dinlari-tarixi` | 2017 | 144 | 18 | 0.92 | 0.92 | 8 | 643 | ✅ |
| `11-sinf-dunyo-dinlari-tarixi` | 2018 | 144 | 18 | 0.92 | 0.92 | 8 | 560 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 398 | number, task |
| `date` | 379 | statement, year |
| `concept` | 155 | name, statement |
| `definition` | 109 | definition, term |
| `rule` | 100 | name, statement |
| `section` | 36 | number, title |
| `event` | 16 | statement, year |
| `person` | 10 | born, died, name, statement |

## Bilim grafi

- entities: 105
- relations: 76
- seeds: 5 (term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject dunyo-dinlari-tarixi
python content/tools/build_knowledge_graph.py --subject dunyo-dinlari-tarixi
python content/tools/build_book_structure.py --subject dunyo-dinlari-tarixi
python content/tools/sync_profiles.py --subject dunyo-dinlari-tarixi
python content/tools/validate_structure.py --subject dunyo-dinlari-tarixi
```
