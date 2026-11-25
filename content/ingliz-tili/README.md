# Ingliz tili — matn, faktlar, bilim grafi va kitob strukturasi

6 ta darslik (5–11-sinf) matnga aylantirilgan, fanga xos faktlar ajratilgan, bilim grafi qurilgan va U10 bo'yicha chunklarga bo'lingan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/ingliz-tili/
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

## Fakt turlari (9, jami 17523)

| Tur | Jami | Maydonlar |
|---|---|---|
| `caption` | 7089 | text |
| `exercise` | 7022 | task |
| `vocabulary` | 1573 | word, translation |
| `figure` | 881 | caption |
| `grammar_rule` | 613 | rule, statement |
| `phrase` | 126 | phrase |
| `section` | 110 | title |
| `passage` | 87 | prompt |
| `dialogue` | 22 | line |

## Kitoblar (qamrov va chunklar)

| Kitob | Nashr | Bet | Chunk | Qamrov | Fakt turi | Tayyor |
|---|---|---|---|---|---|---|
| `10-sinf-ingliz-tili` | 2017 | 224 | 28 | 0.96 | 9 | ✅ |
| `5-sinf-ingliz-tili` | 2017 | 160 | 27 | 0.00 | 0 | ⛔ |
| `6-sinf-ingliz-tili` | 2018 | 160 | 20 | 0.95 | 9 | ✅ |
| `7-sinf-ingliz-tili` | 2019 | 160 | 20 | 1.00 | 9 | ✅ |
| `8-sinf-ingliz-tili` | 2020 | 160 | 20 | 1.00 | 8 | ✅ |
| `9-sinf-ingliz-tili` | 2014 | 176 | 22 | 0.99 | 8 | ✅ |

Jami: **5/6** kitob `training.ready` (section birligida 137 chunk, 1040 bet).
Nashr yillari `content/library/books.json` inventaridan (`source/metadata.json`,
`structure/structure.json` dagi `edition` bloki).

## Bilim grafi va savollar

G4 bajarilgan: **15066** entity, **15944** relation, **0** seed. Bilim grafi 5 kitob
uchun qurilgan; `5-sinf-ingliz-tili` bloklangan.

- `knowledge/` — `build_knowledge_graph.py --subject ingliz-tili` hosilasi.
- `status: graph` — graf tayyor, lekin seed yo'q: `topics.json` hozircha sahifa
  oynalari (`N–M-betlar`), shuning uchun `rule_topic` savoli ham chiqmaydi.
- `vocabulary` juftliklari faqat grafda; tarjima savoli hali ishonchli emas.

## Cheklovlar

- **`5-sinf-ingliz-tili` bloklangan:** PDF shriftida ToUnicode xaritasi yo'q, matn
  glif kodlari bilan chiqqan (51% boshqaruv belgisi). `facts/` va `topics.json`
  o'chirilgan; `structure.json` `training.blocked = glyph_cipher` bilan yozilgan.
  Kitobni tiklash uchun PDF bilan `ocr_pdf_book.py` ishlating (RULES G1).
- Ekstraktor qoidaga asoslangan: [extract_structural_facts.py](../tools/extract_structural_facts.py) — TOC bo'yicha bo'limlar, satr darajasidagi andozalar. Nasriy fanlardagi kabi qo'lda sozlangan ekstraktorlar (masalan `extract_biology_facts.py`) darajasida emas.
- `topics.json` darslik mundarijasidan (nuqtali sarlavhalar) quriladi; ingliz tili
  darsliklarida nuqtali mundarija yo'q, shuning uchun sahifa oynalari ishlatiladi.
- Til fanlarida `evidence_policy` `textbook` ga o'zgartirilgan (profil `deviations`): CEFR spetsifikatsiyasi hali ulanmagan.

## Buyruqlar

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject ingliz-tili --book <kitob>
python content/tools/extract_structural_facts.py --subject ingliz-tili --book <kitob>
python content/tools/build_knowledge_graph.py --subject ingliz-tili
python content/tools/build_book_structure.py --subject ingliz-tili
python content/tools/validate_structure.py --subject ingliz-tili
```
