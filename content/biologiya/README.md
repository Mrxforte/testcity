# Biologiya — matn, faktlar va bilim grafi

7 ta darslik (5–11-sinf) matnga aylantirilgan, 22 turdagi faktlar ajratilgan va
bilim grafi qurilgan. Profil: [PROFILE.json](./PROFILE.json).
Qoidalar: [RULES.md](../RULES.md).

```
content/biologiya/
  books/<kitob>/
    source/Biologiya.txt       matn (<<<PAGE n>>>) + topics.json
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/                 entities/relations/seeds/quiz_items + stats
  knowledge/                   fan darajasidagi birlashma
  reference/vitamins.json      vitaminlar ma'lumotnomasi (R1)
```

## Fakt turlari (22, jami 2 467)

| Tur | Maydonlar | Jami |
|---|---|---|
| `biomolecule` | `name`, `statement` | 449 |
| `section` | `number`, `title` (ko'p qatorli sarlavha birlashtiriladi) | 300 |
| `task` | `number`, `task` (qatorga bo'lingan savol birlashtiriladi) | 280 |
| `key_term` | `term`, `topic_terms` | 272 |
| `figure` | `number`, `caption` (izoh keyingi qatorlardan yig'iladi) | 271 |
| `definition` | `term`, `definition` | 191 |
| `application` | `statement` | 131 |
| `experiment` | `description` | 91 |
| `feeding` | `prey`, `statement` | 82 |
| `history` | `year`, `statement` | 70 |
| `process` | `name`, `statement` | 67 |
| `role` | `subject`, `value` | 58 |
| `organelle` | `name`, `statement` | 56 |
| `scientist` | `name`, `statement` | 53 |
| `disease` | `name`, `statement` | 27 |
| `law` | `name`, `statement` | 19 |
| `genetics_problem` | `number`, `statement`, `cross`, `answer` | 17 |
| `enzyme` | `name`, `statement` | 10 |
| `vitamin` | `letter`, `statement` | 10 |
| `function` | `subject`, `value` | 8 |
| `hormone` | `name`, `statement` | 4 |
| `table` | `number`, `caption` | 1 |

Sifat filtrlari: atama kitobda kamida 2 marta uchraydi; `enzyme` faqat
`-aza`/`-in` shaklidagi nomlar (`amilaza`, `pepsin`) yoki `DNK-polimeraza`
kabi belgili nomlar; `hormone` — ma'lum ro'yxat; rasm izohi 8–90 belgi,
`;`/`:` yo'q va raqam bilan boshlanmaydi.

## Bilim grafi

| Ko'rsatkich | Qiymat |
|---|---|
| Obyektlar | 1 658 (1 645 kitoblardan + 13 reference) |
| Bog'lanishlar | 1 439 (`in_topic` 1 402, `defined_in` 13, `used_in` 12, `application_of` 7, `proved_by` 5) |
| Seedlar | 744 (`section_title` 300, `figure_caption` 269, `term_definition` 143, `book_genetics_problem` 17, `law_scientist` 5, `vitamin_*` 10) |
| Reference | 13 vitamin, 10 seed (faqat darslikda uchragan 5 tasi) |

## Yo'nalishlar (7)

`ORGANISM`, `PROCESS`, `GENETICS`, `HEALTH`, `TERM`, `ECOLOGY`, `HISTORY`.

## Cheklovlar

- **6-sinf botanika, 8-sinf odam va salomatligi — skan (OCR qilinmagan).**
  Hozircha fakt yo'q; OCR qilinsa ham `quality: "ocr"` bo'lib qoladi va savol
  generatsiya qilinmaydi (R2).
- `book_mcq` yozuvlarida darslik javob kaliti yo'q — ular `quiz_items` manbasi,
  seed sifatida berilmaydi (R3).
- `genetics_problem` javobi faqat matnda aniq yechim bo'lsa `answer` bilan to'ladi.
- `biomolecule` savolga aylanmaydi — u `key_term`/`definition` bilan birga
  kontekst beradi.
- `classification` (`X – Y tipi`) amalda juda kam uchraydi: darsliklar
  sistematikani jadval ko'rinishida beradi, jadval matni esa qatorlarga
  bo'linib ketadi.

## Buyruqlar

```bash
python content/tools/extract_biology_facts.py --book 9-sinf-biologiya
python content/tools/build_knowledge_graph.py --subject biologiya
python content/tools/validate_structure.py --subject biologiya
```
