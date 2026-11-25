<!-- generated: content/tools/sync_readmes.py -->
# Kimyo — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `science` · app katalogida

Fan turi: tabiiy fan (qonun, jarayon, kattalik, tajriba).

**Holat:** `questions` · **Kitoblar:** 5 (5 tayyor) · **Bet:** 817 · **Chunk:** 196

```
content/kimyo/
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
| `10-sinf_Kimyo` | 2017 | 160 | 35 | 0.78 | 0.78 | 1.00 | 15 | 466 | ✅ |
| `11-sinf_Kimyo` | 2018 | 160 | 26 | 0.91 | 0.91 | 1.00 | 18 | 755 | ✅ |
| `7-sinf_Kimyo` | 2017 | 81 | 50 | 0.98 | 0.99 | 1.00 | 19 | 920 | ✅ |
| `8-sinf_Kimyo` | 2019 | 208 | 44 | 0.90 | 0.90 | 1.00 | 19 | 1158 | ✅ |
| `9-sinf_Kimyo` | 2019 | 208 | 41 | 0.93 | 0.93 | 1.00 | 16 | 1233 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `property` | 1480 | property, substance |
| `equation` | 832 | equation, partial, products, reactants |
| `apparatus` | 310 | name, usage |
| `application` | 281 | statement |
| `definition` | 272 | definition, term |
| `element_mention` | 223 | count, name, symbol, z |
| `task` | 179 | task |
| `key_term` | 170 | term, topic_terms |
| `ion` | 157 | charge, formula, name |
| `scientist` | 137 | name, statement |
| `substance` | 100 | formula, name |
| `experiment` | 86 | description |
| `history` | 84 | statement, year |
| `figure` | 54 | caption, number |
| `problem` | 41 | answer, number, statement |
| `law` | 35 | name, statement |
| `mcq` | 26 | number, options, question |
| `compound_class` | 18 | concept, items |
| `table` | 13 | number |
| `constant` | 12 | symbol, unit, value |
| `element` | 11 | name, symbol, z |
| `lab_work` | 6 | title |
| `valency` | 4 | element, value |
| `unit` | 1 | equivalence, name, symbol |

## Bilim grafi

- entities: 3422
- relations: 3636
- seeds: 980 (book_mcq, element_name, element_number, element_symbol, reaction_products, substance_formula, substance_from_name, term_definition)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject kimyo
python content/tools/build_knowledge_graph.py --subject kimyo
python content/tools/build_book_structure.py --subject kimyo
python content/tools/sync_profiles.py --subject kimyo
python content/tools/validate_structure.py --subject kimyo
```
