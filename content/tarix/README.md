<!-- generated: content/tools/sync_readmes.py -->
# Tarix — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `fact_extraction` · oila: `humanities` · app katalogida

Fan turi: gumanitar fan (voqea, shaxs, sana, qoida, tushuncha).

**Holat:** `questions` · **Kitoblar:** 11 (11 tayyor) · **Bet:** 1730 · **Chunk:** 381

```
content/tarix/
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
| `10-sinf_Jahon_tarixi` | 2017 | 144 | 22 | 0.15 | 0.15 | 1.00 | 6 | 516 | ✅ |
| `10-sinf_Ozbekiston_tarixi` | 2017 | 144 | 28 | 0.19 | 0.19 | 1.00 | 6 | 654 | ✅ |
| `11-sinf_Jahon_tarixi` | 2018 | 144 | 29 | 0.20 | 0.20 | 1.00 | 6 | 678 | ✅ |
| `11-sinf_Ozbekiston_tarixi` | 2018 | 144 | 22 | 0.15 | 0.15 | 1.00 | 6 | 524 | ✅ |
| `6-sinf_Qadimgi_dunyo_tarixi` | 2017 | 192 | 44 | 0.23 | 0.23 | 0.95 | 6 | 988 | ✅ |
| `7-sinf_Jahon_tarixi` | 2017 | 161 | 44 | 0.27 | 0.27 | 1.00 | 6 | 1049 | ✅ |
| `7-sinf_Ozbekiston_tarixi` | 2017 | 161 | 42 | 0.26 | 0.26 | 1.00 | 6 | 1000 | ✅ |
| `8-sinf_Jahon_tarixi` | 2019 | 160 | 32 | 0.20 | 0.20 | 1.00 | 6 | 768 | ✅ |
| `8-sinf_Ozbekiston_tarixi` | 2023 | 160 | 40 | 0.25 | 0.25 | 1.00 | 6 | 941 | ✅ |
| `9-sinf_Jahon_tarixi` | 2019 | 160 | 41 | 0.26 | 0.26 | 1.00 | 6 | 966 | ✅ |
| `9-sinf_Ozbekiston_tarixi` | 2019 | 160 | 37 | 0.23 | 0.23 | 1.00 | 6 | 850 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `date_event` | 2717 | date, date_label, event |
| `term` | 1688 | definition, term |
| `person` | 1503 | activity, person, role |
| `cause` | 1398 | cause, effect |
| `place` | 1028 | event, place |
| `number` | 600 | meaning, number, unit |

## Bilim grafi

- entities: 0
- relations: 0
- seeds: 0

Savollar kitob banklari (`banks/manifest.json`) orqali beriladi.

## Buyruqlar

```bash
python content/tools/sync_content.py --subject tarix
python content/tools/build_knowledge_graph.py --subject tarix
python content/tools/build_book_structure.py --subject tarix
python content/tools/sync_profiles.py --subject tarix
python content/tools/validate_structure.py --subject tarix
```
