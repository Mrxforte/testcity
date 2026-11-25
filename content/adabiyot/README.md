<!-- generated: content/tools/sync_readmes.py -->
# Adabiyot — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · app katalogida

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 10 (10 tayyor) · **Bet:** 2277 · **Chunk:** 285

```
content/adabiyot/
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
| `10-sinf-adabiyot-1-qism` | 2017 | 184 | 17 | 0.40 | 0.41 | 1.00 | 9 | 178 | ✅ |
| `10-sinf-adabiyot-2-qism` | 2017 | 184 | 23 | 0.30 | 0.31 | 1.00 | 11 | 192 | ✅ |
| `11-sinf-adabiyot` | 2018 | 200 | 25 | 0.49 | 0.50 | 1.00 | 11 | 351 | ✅ |
| `5-sinf-adabiyot` | 2020 | 272 | 58 | 0.47 | 0.48 | 1.00 | 10 | 332 | ✅ |
| `6-sinf-adabiyot-1-qism` | 2017 | 160 | 16 | 0.33 | 0.34 | 1.00 | 11 | 166 | ✅ |
| `6-sinf-adabiyot-2-qism` | 2017 | 160 | 29 | 0.45 | 0.45 | 1.00 | 11 | 163 | ✅ |
| `7-sinf-adabiyot` | 2017 | 369 | 48 | 0.38 | 0.38 | 1.00 | 10 | 317 | ✅ |
| `8-sinf-adabiyot` | 2019 | 180 | 26 | 0.58 | 0.58 | 1.00 | 14 | 490 | ✅ |
| `9-sinf-adabiyot` | 2019 | 368 | 37 | 0.51 | 0.51 | 1.00 | 11 | 660 | ✅ |
| `adabiyot-11-sinf-2-qism` | 2018 | 200 | 6 | 0.31 | 0.31 | 1.00 | 12 | 220 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 950 | number, task |
| `poem` | 656 | line_count, lines, text |
| `history` | 532 | statement, year |
| `work` | 409 | mentions, title |
| `section` | 261 | title |
| `author` | 68 | born, died, name |
| `prosody` | 67 | name, statement |
| `genre` | 57 | name, statement |
| `translation` | 24 | statement |
| `movement` | 14 | name, statement |
| `memorize` | 14 | task |
| `definition` | 6 | definition, term |
| `scholar` | 4 | name, statement |
| `work_genre` | 4 | genre, title |
| `hero` | 3 | name, statement |

## Bilim grafi

- entities: 3290
- relations: 3060
- seeds: 536 (author_born, genre_definition, poem_author, prosody_reference, work_author, work_genre)

## Buyruqlar

```bash
python content/tools/sync_content.py --subject adabiyot
python content/tools/build_knowledge_graph.py --subject adabiyot
python content/tools/build_book_structure.py --subject adabiyot
python content/tools/sync_profiles.py --subject adabiyot
python content/tools/validate_structure.py --subject adabiyot
```
