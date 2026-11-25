# Informatika — matn, faktlar, bilim grafi va kitob strukturasi

6 ta darslik (5–11-sinf) matnga aylantirilgan, fanga xos faktlar ajratilgan, bilim grafi qurilgan va U10 bo'yicha chunklarga bo'lingan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/informatika/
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

## Fakt turlari (9, jami 6696)

| Tur | Jami | Maydonlar |
|---|---|---|
| `problem` | 3276 | prompt |
| `command` | 1511 | name, statement |
| `figure` | 865 | caption |
| `formula` | 342 | expression |
| `algorithm` | 171 | name, statement |
| `rule` | 152 | rule, statement |
| `unit` | 143 | value, unit |
| `definition` | 125 | term, definition |
| `section` | 111 | title |

## Kitoblar (qamrov va chunklar)

| Kitob | Nashr | Bet | Chunk | Qamrov | Fakt turi | Tayyor |
|---|---|---|---|---|---|---|
| `11-sinf-informatika` | 2018 | 376 | 47 | 0.94 | 9 | ✅ |
| `5-sinf-informatika` | 2020 | 114 | 15 | 0.89 | 9 | ✅ |
| `6-sinf-informatika` | 2017 | 276 | 8 | 0.71 | 9 | ✅ |
| `7-sinf-informatika` | 2017 | 89 | 12 | 0.92 | 9 | ✅ |
| `8-sinf-informatika` | 2020 | 112 | 14 | 0.69 | 6 | ✅ |
| `9-sinf-informatika` | 2020 | 114 | 15 | 0.96 | 9 | ✅ |

Jami: **6/6** kitob `training.ready` (section birligida 111 chunk, 1081 bet).
Nashr yillari `content/library/books.json` inventaridan (`source/metadata.json`,
`structure/structure.json` dagi `edition` bloki).

## Bilim grafi va savollar

G4 bajarilgan: **3236** entity, **3244** relation, **165** seed (`term_definition` 79,
`definition_term` 79, `rule_topic` 7). Har bir kitobda `knowledge/` papkasi bor
(entities, relations, seeds, quiz_items, stats).

- `knowledge/` — `build_knowledge_graph.py --subject informatika` hosilasi.
- `status: questions` — seed va generator e'lon qilingan; savol banki hali yig'ilmagan.
- `quiz_items.jsonl` darslikdagi topshiriqlarni (`problem`) o'zgartirmasdan saqlaydi.

## Cheklovlar

- Ekstraktor qoidaga asoslangan: [extract_structural_facts.py](../tools/extract_structural_facts.py) — TOC bo'yicha bo'limlar, satr darajasidagi andozalar. Nasriy fanlardagi kabi qo'lda sozlangan ekstraktorlar (masalan `extract_biology_facts.py`) darajasida emas.
- `topics.json` darslik mundarijasidan (nuqtali sarlavhalar) quriladi; mundarija topilmasa 8 betlik oynalar (`N–M-betlar`) ishlatiladi (masalan 5-sinf kitobi).
- Skan (matn qatlamisiz) kitoblar: `10-sinf-informatika`. Ular Tesseract/RapidOCR o'rnatilmagani uchun hozircha qayta ishlanmagan (RULES G1).
- `algorithm`/`command` faktlari kalit so'z qatorlaridan olinadi; ba'zilari mashq matni bo'lib qoladi.

## Buyruqlar

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject informatika --book <kitob>
python content/tools/extract_structural_facts.py --subject informatika --book <kitob>
python content/tools/build_knowledge_graph.py --subject informatika
python content/tools/build_book_structure.py --subject informatika
python content/tools/validate_structure.py --subject informatika
```
