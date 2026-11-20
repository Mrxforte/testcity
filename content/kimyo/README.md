# Kimyo — matn, strukturali ma’lumot va bilim grafi

5 ta darslik (7–11-sinf). PDF nusxalari repoda saqlanmaydi — faqat matn,
strukturali faktlar va graf.

```
content/kimyo/
  books/<kitob>/
    source/
      Kimyo.txt        matn (<<<PAGE n>>> belgilari bilan)
      Kimyo.ocr.txt    OCR natijasi (skan kitoblar: 10, 11-sinf)
      Kimyo.clean.txt  OCR tozalangani
      topics.json      mavzular: {number, title, book_page, chapter, text}
    facts/             23 turdagi yassi faktlar (quyida)
    knowledge/         bilim grafi + tayyor savollar
  knowledge/           barcha kitoblar birlashtirilgani
```

## Matn ajratish: PyMuPDF ishlatiladi

Kimyo uchun **`--engine pymupdf`** shart: pdfplumber indekslarni (H₂SO₄) alohida
qatorga chiqarib, formulalarni buzadi. PyMuPDF ularni bir qatorga saqlaydi:

```
pdfplumber:   Zn(OH) + 2HCl = ZnCl + 2H O.   ← buzilgan
pymupdf:      Zn(OH)2 + 2HCl = ZnCl2 + 2H2O. ← to'g'ri
```

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject kimyo \
  --book 8-sinf_Kimyo --name Kimyo --engine pymupdf
```

Skan kitoblar (10, 11-sinf) uchun: `ocr_pdf_book.py` → `clean_ocr.py`.

## Yassi faktlar — 23 tur (jami 4 318 yozuv)

Har birida umumiy `kind`, `page`, `evidence`, `book`, `grade` bor.

| Tur | Maydonlar | Nimaga asos |
|---|---|---|
| `equation` | `equation`, `reactants[]`, `products[]`, `partial` | reaksiya tenglamasi, mahsulot topish |
| `substance` | `name`, `formula` | modda ↔ formula |
| `element` | `symbol`, `name` | element belgisi ↔ nomi |
| `ion` | `formula`, `charge`, `name` | ionlar |
| `valency` | `element`, `value` | valentlik |
| `property` | `substance`, `property` | fizikaviy/kimyoviy xossa |
| `compound_class` | `concept`, `items[]` | oksid/kislota/asos/tuz sinflari |
| `key_term` | `term`, `topic_terms[]` | «BKM elementlari» — mavzu kalit so‘zlari |
| `definition` | `term`, `definition` | «… deyiladi» |
| `law` | `name`, `statement` | qonunlar (davriy, massalar saqlanishi) |
| `scientist` | `name`, `statement` | olimlar (Mendeleyev, Lavuazye, …) |
| `apparatus` | `name`, `usage` | asboblar (probirka, byuretka, …) |
| `quantity` | `name`, `description`, `unit` | kattaliklar |
| `unit` | `name`, `symbol`, `equivalence` | birliklar |
| `constant` | `symbol`, `value`, `unit` | doimiylar |
| `problem` | `number`, `statement`, `answer` | masalalar |
| `mcq` | `number`, `question`, `options[]` | test savollari |
| `task` | `task` | «SAVOL VA TOPSHIRIQLAR» savollari |
| `table` / `figure` | `number`, `caption` | jadval va rasmlar |
| `lab_work` | `title` | laboratoriya/amaliy ish |
| `experiment` | `description` | tajriba izohi |
| `application` | `statement` | qo‘llanilishi |
| `history` | `year`, `statement` | yilga bog‘langan faktlar |

## Bilim grafi

Bog‘lanishlar: `in_topic`, `reaction_substance` (reaksiya → modda),
`substance_property` (modda → xossa), `law_scientist`, `application_of`.

5 kitob bo‘yicha (2026-11):

| Ko‘rsatkich | Qiymat |
|---|---|
| Obyektlar | 3 540 (3 422 kitoblardan + 118 reference) |
| `property` 1 475, `reaction` 823, `application` 281, `term` 265, `topic` 191, `key_term` 163, `substance` 97, `law` 34, `scientist` 33, `device` 28, `element` 23, `concept` 18 | |
| Bog'lanishlar | 3 636 |
| `in_topic` 3 226, `reaction_substance` 304, `substance_property` 70, `application_of` 30, `law_scientist` 15 | |
| Mavzu qamrovi | 95% |
| Tayyor savollar | 980 (785 kitobdan + 195 reference) |

Savol shablonlari: `reaction_products` 559, `term_definition` 108,
`substance_formula` 49, `substance_from_name` 49, `element_name` 74
(65 reference + 9 kitobdan), `element_symbol` 65, `element_number` 65,
`book_mcq` 11.

**Skan kitoblar (10, 11-sinf):** fakstlar va graf quriladi (394 va 514 obyekt),
lekin **savol generatsiya qilinmaydi** — OCR formulalarni buzadi
(`I1I`, `HOishqori`). Kerak bo‘lsa: `--include-ocr-seeds`.

## Mendeleyev jadvali (reference)

Darsliklar 118 elementdan faqat bir qismini tilga oladi, shuning uchun
`content/kimyo/reference/periodic_table.json` — **to'liq davriy jadval**
(118 element) alohida ma'lumotnoma sifatida saqlanadi:

```json
{"z": 26, "symbol": "Fe", "name_uz": "temir", "name_en": "Iron",
 "period": 4, "group": 8, "category": "metal"}
```

- `source: "reference"` — bu yozuvlar darslik sahifasidan olinmagan.
- Grafda ular `reference:element:<nom>` id bilan turadi (`knowledge/reference.jsonl`);
  kitobda uchragan elementlar shu nom bo'yicha bog'lanadi.
- Ekstraktor endi element juftligini faqat ma'lumotnomadagi nom bilan
  solishtirib qabul qiladi — shu sababli «Ar — roziy», «K — harorat» kabi
  xatolar yo'q.

Qamrov (5 darslik):

| Ko'rsatkich | Qiymat |
|---|---|
| Ma'lumotnomadagi elementlar | 118 |
| Darsliklarda uchraydigan elementlar | 65 |
| Darsliklarda umuman uchramaydiganlari | 53 (asosan lantanidlar, aktinidlar, superog'ir elementlar) |
| Kitobdan olingan nom↔belgi juftliklari | 11 |
| Element savollari | faqat uchraydigan 65 element bo'yicha (195 ta) |

> **Qoida (content/RULES.md, R1):** darslikda uchramaydigan elementlar uchun
> test/savol tuzilmaydi. Istisno — foydalanuvchi so'rasa:
> `--include-unmentioned-elements` (u holda 118 element × 3 savol).

```bash
python content/tools/build_periodic_reference.py   # jadvalni qayta yozish
```

## Ishga tushirish

```bash
python content/tools/extract_chemistry_facts.py --book 8-sinf_Kimyo
python content/tools/build_knowledge_graph.py --subject kimyo
```

## Cheklovlar

- **10/11-sinf — skan (OCR).** Formulalar OCR da buzilishi mumkin; bunday
  kitoblarda `quality: "ocr"` belgisi turadi va savollar filtrlanadi.
- Ro‘yxat ichidagi juftliklar («HClO — bromit kislota») kitob matnidan
  olingan; bunday kam sonli xatolar `titles.json`/qo‘lda tuzatish bilan
  tozalanadi.
- Formulalar PyMuPDF bilan saqlanadi, lekin murakkab ustunli sahifalarda
  indekslar aralashishi mumkin — bunday reaksiyalar `partial: true` bilan
  belgilanadi va savolga aylantirilmaydi.
