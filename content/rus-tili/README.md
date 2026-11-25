# Rus tili — matn, faktlar, bilim grafi va kitob strukturasi

7 ta darslik (5–11-sinf) matnga aylantirilgan, fanga xos faktlar ajratilgan, bilim grafi qurilgan va U10 bo'yicha chunklarga bo'lingan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/rus-tili/
  books/<kitob>/
    source/<Nomi>.txt         matn (<<<PAGE n>>>) + topics.json
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/*.jsonl          entities / relations / seeds / quiz_items + stats.json
    structure/structure.json   arxetip, qamrov, chunk statistikasi (U10)
    structure/chunks.jsonl     AI uchun bo'laklar
  knowledge/*.jsonl            fan darajasidagi birlashma
  structure/index.json         fan bo'yicha barcha kitoblar qamrovi
```

**Arxetip:** `skill_language` · **Manba siyorati:** `textbook` · **Holat:** `graph`

## Fakt turlari (9, jami 9026)

| Tur | Jami | Maydonlar |
|---|---|---|
| `exercise` | 4075 | task |
| `vocabulary` | 2845 | word, translation |
| `caption` | 1109 | text |
| `passage` | 426 | prompt |
| `dialogue` | 337 | line |
| `section` | 161 | title |
| `grammar_rule` | 63 | rule, statement |
| `figure` | 10 | caption |
| `phrase` | 0 | phrase |

## Kitoblar (qamrov va chunklar)

| Kitob | Nashr | Bet | Chunk | Qamrov | Fakt turi | Tayyor |
|---|---|---|---|---|---|---|
| `10-sinf-rus-tili` | 2017 | 192 | 24 | 0.97 | 7 | ✅ |
| `11-sinf-rus-tili` | 2018 | 192 | 24 | 0.95 | 8 | ✅ |
| `5-sinf-rus-tili` | 2020 | 225 | 34 | 0.96 | 8 | ✅ |
| `6-sinf-rus-tili` | 2017 | 176 | 19 | 0.94 | 8 | ✅ |
| `7-sinf-rus-tili` | 2017 | 176 | 22 | 0.97 | 7 | ✅ |
| `8-sinf-rus-tili-uz` | 2022 | 144 | 18 | 0.82 | 5 | ✅ |
| `9-sinf-rus-tili` | 2019 | 160 | 20 | 0.99 | 8 | ✅ |

Jami: **7/7** kitob `training.ready` (section birligida 161 chunk, 1265 bet).
Nashr yillari `content/library/books.json` inventaridan (`source/metadata.json`,
`structure/structure.json` dagi `edition` bloki).

## Bilim grafi va savollar

G4 bajarilgan: **8150** entity, **10070** relation, **9** seed (`rule_topic`). Har bir
kitobda `knowledge/` papkasi bor (entities, relations, seeds, quiz_items, stats).

- `knowledge/` — `build_knowledge_graph.py --subject rus-tili` hosilasi.
- `status: graph` — bilim grafi tayyor; savol banki hali to'liq emas.
- `vocabulary` juftliklari hozircha faqat grafda: ekstraktor har qanday `so'z — matn`
  qatorini lug'at deb oladi, shuning uchun tarjima savoli ishonchli emas.

## Cheklovlar

- Ekstraktor qoidaga asoslangan: [extract_structural_facts.py](../tools/extract_structural_facts.py) — TOC bo'yicha bo'limlar, satr darajasidagi andozalar. Nasriy fanlardagi kabi qo'lda sozlangan ekstraktorlar (masalan `extract_biology_facts.py`) darajasida emas.
- `topics.json` darslik mundarijasidan (nuqtali sarlavhalar) quriladi; mundarija topilmasa 8 betlik oynalar (`N–M-betlar`) ishlatiladi.
- `caption`/`vocabulary` turlari satr andozasi bilan olinadi; ularning bir qismi mashq matni.
- Til fanlarida `evidence_policy` `textbook` ga o'zgartirilgan (profil `deviations`): CEFR spetsifikatsiyasi hali ulanmagan.

## Buyruqlar

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject rus-tili --book <kitob>
python content/tools/extract_structural_facts.py --subject rus-tili --book <kitob>
python content/tools/build_knowledge_graph.py --subject rus-tili
python content/tools/build_book_structure.py --subject rus-tili
python content/tools/validate_structure.py --subject rus-tili
```
