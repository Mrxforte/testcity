# Adabiyot — matn, faktlar va bilim grafi

8 ta darslik (5–11-sinf) matnga aylantirilgan, faktlar ajratilgan va bilim grafi
qurilgan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/adabiyot/
  books/<kitob>/
    source/Adabiyot.txt        matn (<<<PAGE n>>>)
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/                 entities/relations/seeds/quiz_items + stats
  knowledge/                   fan darajasidagi birlashma
  reference/genres.json        janrlar ma'lumotnomasi (R1)
  reference/prosody.json       vazn/bahr/turoq ma'lumotnomasi
```

`source_requirements.topics: false` — matn mavzularga bo'linmagan
(`topics.json` yo'q): mavzular faktlardan (`section`) quriladi.

## Fakt turlari (15, jami 2 540)

| Tur | Maydonlar | Jami |
|---|---|---|
| `exercise` | `number`, `task` (qatorga bo'lingan savol birlashtiriladi) | 688 |
| `history` | `year`, `statement` | 529 |
| `poem` | `lines[]`, `text`, `line_count` | 514 |
| `work` | `title`, `mentions` | 349 |
| `section` | `title` (KATTA HARFLI sarlavha) | 243 |
| `author` | `name`, `born`, `died` | 67 |
| `prosody` | `name`, `statement` | 46 |
| `genre` | `name`, `statement` | 45 |
| `translation` | `statement` | 23 |
| `movement` | `name`, `statement` | 12 |
| `memorize` | `task` | 9 |
| `definition` | `term`, `definition` | 5 |
| `work_genre` | `title`, `genre` | 4 |
| `scholar` | `name`, `statement` | 4 |
| `hero` | `name`, `statement` | 2 |

Sifat filtrlari: she'riy band — ketma-ket ≥3 qator, har biri katta harf bilan
boshlanadi, qo'shtirnoq/raqam yo'q; sarlavhalar va nasriy qatorlar banddan
chiqarib tashlanadi. Asar nomi `“…”`/`«…»` (OCR da `<…>`) ichidan olinadi va
kamida 2 marta uchrashi shart. Muallif ismi PDF qoldiqlaridan tozalanadi
(`Mil ABDULLA QODIRIY` → `ABDULLA QODIRIY`), kirill-lotin ko'rinishidagi
harflar normallashtiriladi.

## Bilim grafi (fan darajasida)

| Ko'rsatkich | Qiymat |
|---|---|
| Obyektlar | 2 785 |
| Bog'lanishlar | 2 879 (`in_topic` 2 462, `authored_poem` 203, `wrote` 200, `in_movement` 9, `in_genre` 4) |
| Seedlar | 530 (`poem_author` 203, `work_author` 200, `author_born` 67, `genre_definition` 32, `prosody_reference` 24, `work_genre` 4) |
| Reference seedlar | 56 (uchragan 19 janr + 14 nazm atamasi) |

Kitoblar bo'yicha: 5-sinf 99, 6-sinf (1-qism) 71, 6-sinf (2-qism) 36,
7-sinf 72, **8-sinf 64 (OCR)**, 9-sinf 24, 10-sinf 21, 11-sinf 87.

`wrote`/`authored_poem` bog'lanishi eng yaqin muallifga quriladi (bir bo'lim
yoki bir sahifa) — shu sababli «asar → muallif» va «misra → ijodkor»
savollarida chalg'ituvchi variantlar bir xil kitobdan olinadi.

## Yo'nalishlar (7)

`AUTHOR`, `WORK`, `GENRE`, `POETRY`, `TERM`, `HISTORY`, `PRACTICE` — har biri
profilda `source_kinds` bilan bog'langan.

## Skan kitob (OCR) — 8-sinf

8-sinf adabiyot matn qatlamisiz skan (352 sahifa). RapidOCR bilan o'qildi
(150 dpi, ikki qismga bo'lib parallel):

```bash
python content/tools/ocr_pdf_book.py --pdf <pdf> --pages 1-180 \
  --out content/adabiyot/books/8-sinf-adabiyot/source/Adabiyot.ocr.a.txt --dpi 150
python content/tools/ocr_pdf_book.py --pdf <pdf> --pages 181-352 \
  --out content/adabiyot/books/8-sinf-adabiyot/source/Adabiyot.ocr.b.txt --dpi 150
python content/tools/clean_ocr.py --in .../Adabiyot.ocr.txt --out .../Adabiyot.clean.txt
```

- Qismlar sahifa raqami bo'yicha birlashtiriladi (`Adabiyot.ocr.txt`).
- OCR qo'shtirnoqni `<…>` ga aylantiradi — ekstraktor buni ham asar nomi deb
  qabul qiladi (`O'tkan kunlar`, `Kuntug'mish`, `Alpomish`).
- Natija: 335 sahifa, 513 obyekt, **64 savol** (`poem_author`, `work_author`,
  `author_born`), `quality: "ocr"`.

## Cheklovlar

- `work` va `definition` yozuvlari sarlavha/ta'rif chegarasida shovqinli
  bo'lishi mumkin — savolga faqat to'liq yozuvlar chiqadi (R4).
- `definition` deyarli bo'sh (4 ta): adabiyot darsliklari atamalarni
  «X deb ataladi» shaklida kam tushuntiradi. Janr/nazm ta'riflari
  reference fayllardan olinadi.
- Janr/vazn savollari reference'ga tayanadi (`source: reference`).
- She'r matni `poem.lines[]` da; qatorlar soni `line_count` bilan solishtiriladi.
- **8-sinf — OCR** (150 dpi RapidOCR): matn o'qiladi va 64 savol quriladi;
  ba'zi so'zlar buzilgan bo'lishi mumkin, shuning uchun `quality: "ocr"`.
- Muallif ismlari kitobdagidek (KATTA HARFLAR yoki aralash) saqlanadi —
  faqat ortiqcha bo'laklar tozalanadi.

## Buyruqlar

```bash
python content/tools/extract_literature_facts.py --book 9-sinf-adabiyot
python content/tools/build_knowledge_graph.py --subject adabiyot
python content/tools/validate_structure.py --subject adabiyot
```
