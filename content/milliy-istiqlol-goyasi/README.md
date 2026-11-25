<!-- generated: content/tools/sync_readmes.py -->
# Milliy-Istiqlol-Goyasi — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · faqat kontent (app katalogida hali yo'q)

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 3 (3 tayyor) · **Bet:** 376 · **Chunk:** 47

```
content/milliy-istiqlol-goyasi/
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
| `7-sinf-milliy-istiqlol-goyasi` | 2015 | 120 | 15 | 0.85 | 0.85 | 1.00 | 7 | 399 | ✅ |
| `8-sinf-milliy-istiqlol-goyasi` | 2015 | 128 | 16 | 0.77 | 0.77 | 1.00 | 7 | 404 | ✅ |
| `9-sinf-milliy-istiqlol-goyasi` | 2015 | 128 | 16 | 0.86 | 0.86 | 1.00 | 6 | 384 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 394 | number, task |
| `concept` | 266 | name, statement |
| `date` | 244 | statement, year |
| `rule` | 123 | name, statement |
| `definition` | 110 | definition, term |
| `section` | 47 | number, title |
| `event` | 3 | statement, year |

## Bilim grafi

- entities: 250
- relations: 304
- seeds: 138 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject milliy-istiqlol-goyasi
python content/tools/build_knowledge_graph.py --subject milliy-istiqlol-goyasi
python content/tools/build_book_structure.py --subject milliy-istiqlol-goyasi
python content/tools/sync_profiles.py --subject milliy-istiqlol-goyasi
python content/tools/validate_structure.py --subject milliy-istiqlol-goyasi
```
