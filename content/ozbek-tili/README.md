<!-- generated: content/tools/sync_readmes.py -->
# Ozbek-Tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md). · Arxetip: `skill_language` · oila: `language` · faqat kontent (app katalogida hali yo'q)

Fan turi: til fan (lug'at, grammatika, matn, mashq).

**Holat:** `graph` · **Kitoblar:** 4 (4 tayyor) · **Bet:** 595 · **Chunk:** 75

```
content/ozbek-tili/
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
| `5-sinf-ozbek-tili` | 2024 | 163 | 21 | 0.91 | 0.94 | 1.00 | 8 | 1145 | ✅ |
| `6-sinf-ozbek-tili` | 2022 | 176 | 22 | 0.98 | 0.99 | 1.00 | 8 | 1781 | ✅ |
| `8-sinf-ozbek-tili` | 2019 | 128 | 16 | 0.97 | 0.97 | 1.00 | 8 | 1206 | ✅ |
| `9-sinf-ozbek-tili` | 2019 | 128 | 16 | 0.98 | 0.98 | 1.00 | 8 | 1983 | ✅ |

## Fakt turlari

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 2276 | text |
| `exercise` | 2217 | number, task |
| `vocabulary` | 921 | translation, word |
| `passage` | 371 | prompt |
| `dialogue` | 145 | line |
| `section` | 75 | number, title |
| `grammar_rule` | 72 | rule, statement |
| `figure` | 38 | caption |

## Bilim grafi

- entities: 5287
- relations: 5932
- seeds: 0

## Buyruqlar

```bash
python content/tools/sync_content.py --subject ozbek-tili
python content/tools/build_knowledge_graph.py --subject ozbek-tili
python content/tools/build_book_structure.py --subject ozbek-tili
python content/tools/sync_profiles.py --subject ozbek-tili
python content/tools/validate_structure.py --subject ozbek-tili
```
