<!-- generated: content/tools/sync_readmes.py -->
# Tasviriy-Sanat — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `arts` · faqat kontent (app katalogida hali yo'q)

Fan turi: amaliy-san'at fan (asbob, material, usul, xavfsizlik).

**Holat:** `questions` · **Kitoblar:** 7 (7 tayyor) · **Bet:** 771 · **Chunk:** 100

```
content/tasviriy-sanat/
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
| `1-sinf-tasviriy-sanat` | 2019 | 56 | 7 | 0.39 | 0.53 | 1.00 | 6 | 35 | ✅ |
| `2-sinf-tasviriy-sanat` | 2018 | 128 | 16 | 0.77 | 0.80 | 1.00 | 7 | 241 | ✅ |
| `3-sinf-tasviriy-sanat` | 2016 | 144 | 21 | 0.78 | 0.82 | 1.00 | 7 | 302 | ✅ |
| `4-sinf-tasviriy-sanat` | 2020 | 115 | 15 | 0.92 | 0.94 | 1.00 | 7 | 392 | ✅ |
| `5-sinf-tasviriy-sanat` | 2015 | 128 | 16 | 0.77 | 0.78 | 1.00 | 7 | 394 | ✅ |
| `6-sinf-tasviriy-sanat` | 2017 | 120 | 15 | 0.96 | 0.97 | 1.00 | 7 | 460 | ✅ |
| `7-sinf-tasviriy-sanat` | 2017 | 80 | 10 | 0.96 | 0.96 | 1.00 | 7 | 253 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 899 | number, task |
| `figure` | 520 | caption |
| `technique` | 301 | name, steps |
| `material` | 156 | name, usage |
| `section` | 100 | number, title |
| `definition` | 66 | definition, term |
| `tool` | 35 | name, purpose |

## Bilim grafi

- entities: 414
- relations: 373
- seeds: 95 (definition_term, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tasviriy-sanat
python content/tools/build_knowledge_graph.py --subject tasviriy-sanat
python content/tools/build_book_structure.py --subject tasviriy-sanat
python content/tools/sync_profiles.py --subject tasviriy-sanat
python content/tools/validate_structure.py --subject tasviriy-sanat
```
