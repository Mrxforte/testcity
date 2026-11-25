# Matematika — matn, faktlar, bilim grafi va kitob strukturasi

8 ta darslik (5–11-sinf) matnga aylantirilgan, fanga xos faktlar ajratilgan, bilim grafi qurilgan va U10 bo'yicha chunklarga bo'lingan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/matematika/
  books/<kitob>/
    source/<Nomi>.txt         matn (<<<PAGE n>>>) + topics.json
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/*.jsonl          entities / relations / seeds / quiz_items + stats.json
    structure/structure.json   arxetip, qamrov, chunk statistikasi (U10)
    structure/chunks.jsonl     AI uchun bo'laklar
  knowledge/*.jsonl            fan darajasidagi birlashma
  structure/index.json         fan bo'yicha barcha kitoblar qamrovi
```

**Arxetip:** `problem_solving` · **Manba siyorati:** `textbook` · **Holat:** `questions`

## Fakt turlari (8, jami 19531)

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 15825 | prompt |
| `unit` | 1048 | value, unit |
| `formula` | 987 | expression |
| `figure` | 845 | caption |
| `section` | 240 | title |
| `definition` | 227 | term, definition |
| `rule` | 206 | rule, statement |
| `theorem` | 153 | name, statement |

## Kitoblar (qamrov va chunklar)

| Kitob | Nashr | Bet | Chunk | Qamrov | Fakt turi | Tayyor |
|---|---|---|---|---|---|---|
| `11-sinf-matematika-2-qism` | 2018 | 192 | 8 | 0.96 | 8 | ✅ |
| `5-sinf-matematika-1-qism` | 2020 | 144 | 34 | 0.97 | 8 | ✅ |
| `5-sinf-matematika-2-qism` | 2020 | 144 | 24 | 0.97 | 8 | ✅ |
| `6-sinf-matematika` | 2017 | 240 | 30 | 0.70 | 6 | ✅ |
| `7-sinf-algebra` | 2017 | 192 | 24 | 0.98 | 8 | ✅ |
| `7-sinf-geometriya` | 2017 | 160 | 55 | 0.91 | 8 | ✅ |
| `8-sinf-geometriya` | 2014 | 160 | 20 | 0.99 | 4 | ✅ |
| `9-sinf-geometriya` | 2019 | 160 | 45 | 0.94 | 8 | ✅ |

Jami: **8/8** kitob `training.ready` (section birligida 240 chunk, 1392 bet).
Nashr yillari `content/library/books.json` inventaridan (`source/metadata.json`,
`structure/structure.json` dagi `edition` bloki).

## Bilim grafi va savollar

G4 bajarilgan: **3441** entity, **3242** relation, **426** seed (`term_definition` 174,
`definition_term` 174, `rule_topic` 78). Har bir kitobda `knowledge/` papkasi bor
(entities, relations, seeds, quiz_items, stats).

- `knowledge/` — `build_knowledge_graph.py --subject matematika` hosilasi.
- `status: questions` — seed va generator e'lon qilingan; savol banki hali yig'ilmagan.
- `quiz_items.jsonl` darslikdagi masalalarni (`problem`) o'zgartirmasdan saqlaydi.

## Cheklovlar

- Ekstraktor qoidaga asoslangan: [extract_structural_facts.py](../tools/extract_structural_facts.py) — TOC bo'yicha bo'limlar, satr darajasidagi andozalar. Nasriy fanlardagi kabi qo'lda sozlangan ekstraktorlar (masalan `extract_biology_facts.py`) darajasida emas.
- `topics.json` darslik mundarijasidan (nuqtali sarlavhalar) quriladi; mundarija topilmasa 8 betlik oynalar (`N–M-betlar`) ishlatiladi.
- Skan (matn qatlamisiz) kitoblar: `8-sinf-algebra`, `9-sinf-algebra`, `10-sinf-matematika`, `11-sinf-matematika-1-qism`. Ular Tesseract/RapidOCR o'rnatilmagani uchun hozircha qayta ishlanmagan (RULES G1).
- `unit` fakti — matndagi son + birlik juftligi (masala shartidagi qiymat), o'lchov birligi ta'rifi emas.

## Buyruqlar

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject matematika --book <kitob>
python content/tools/extract_structural_facts.py --subject matematika --book <kitob>
python content/tools/build_knowledge_graph.py --subject matematika
python content/tools/build_book_structure.py --subject matematika
python content/tools/validate_structure.py --subject matematika
```
