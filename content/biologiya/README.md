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

## Fakt turlari (22, jami 3 135)

| Tur | Maydonlar | Jami |
|---|---|---|
| `section` | `number`, `title` (ko'p qatorli sarlavha birlashtiriladi) | 558 |
| `biomolecule` | `name`, `statement` | 550 |
| `figure` | `number`, `caption` (izoh keyingi qatorlardan yig'iladi) | 322 |
| `task` | `number`, `task` (qatorga bo'lingan savol birlashtiriladi) | 280 |
| `key_term` | `term`, `topic_terms` | 272 |
| `definition` | `term`, `definition` | 267 |
| `application` | `statement` | 178 |
| `experiment` | `description` | 121 |
| `feeding` | `prey`, `statement` | 83 |
| `role` | `subject`, `value` | 82 |
| `process` | `name`, `statement` | 80 |
| `history` | `year`, `statement` | 78 |
| `organelle` | `name`, `statement` | 75 |
| `scientist` | `name`, `statement` | 58 |
| `disease` | `name`, `statement` | 49 |
| `law` | `name`, `statement` | 19 |
| `genetics_problem` | `number`, `statement`, `cross`, `answer` | 17 |
| `vitamin` | `letter`, `statement` | 15 |
| `enzyme` | `name`, `statement` | 12 |
| `function` | `subject`, `value` | 9 |
| `hormone` | `name`, `statement` | 8 |
| `table` / `lab_work` | `number`, `caption` / `title` | 1 + 1 |

Sifat filtrlari: atama kitobda kamida 2 marta uchraydi; `enzyme` faqat
`-aza`/`-in` shaklidagi nomlar (`amilaza`, `pepsin`) yoki `DNK-polimeraza`
kabi belgili nomlar; `hormone` — ma'lum ro'yxat; rasm izohi 8–90 belgi,
raqam/`;`/`:` yo'q va ketma-ket 3 ta bosh harfli so'z bo'lmasligi kerak
(jadval sarlavhalari tushib qoladi).

## Bilim grafi

| Ko'rsatkich | Qiymat |
|---|---|
| Obyektlar | 2 075 (2 062 kitoblardan + 13 reference) |
| Bog'lanishlar | 1 758 (`in_topic` 1 716, `used_in` 17, `defined_in` 13, `application_of` 7, `proved_by` 5) |
| Seedlar | 1 092 (`section_title` 558, `figure_caption` 320, `term_definition` 199, `vitamin_*` 10, `law_scientist` 5) |
| Reference | 13 vitamin, 10 seed (darslikda uchragan 6 tasi) |

Kitoblar bo'yicha: 10-sinf 170, 11-sinf 122, 5-sinf 68, **6-sinf botanika 195**,
**8-sinf odam 192**, 9-sinf 146, 7-sinf 189 savol.

## Yo'nalishlar (7)

`ORGANISM`, `PROCESS`, `GENETICS`, `HEALTH`, `TERM`, `ECOLOGY`, `HISTORY`.

## Skan kitoblar (OCR) — 6-sinf botanika, 8-sinf odam va salomatligi

Ikki kitob matn qatlamisiz skan. Ular RapidOCR bilan o'qildi:

```bash
python content/tools/ocr_pdf_book.py --pdf <pdf> \
  --out content/biologiya/books/<kitob>/source/Biologiya.ocr.txt --dpi 150
python content/tools/clean_ocr.py --in .../Biologiya.ocr.txt --out .../Biologiya.clean.txt
```

- `--resume` bilan to'xtagan joydan davom etadi (natija har sahifadan keyin
  darhol yoziladi).
- `clean_ocr.py` qator oxiridagi defisni qo'shadi, `|`, `~` kabi artefaktlarni
  olib tashlaydi.
- Sarlavha OCR da `12-S.` ko'rinishida chiqadi — ekstraktor `§`, `S`, `s` ni
  teng qabul qiladi, shuning uchun 144 sahifadan 118 ta `section` olindi.
- `quality: "ocr"` belgisi yozuvlarda qoladi; R2 bo'yicha **nasriy fanlarda**
  OCR kitoblardan ham savol quriladi (botanika 195, odam 192).

## Cheklovlar

- **6-sinf botanika, 8-sinf odam va salomatligi — OCR** (150 dpi RapidOCR).
  Matn o'qiladi va savollar quriladi; ba'zi so'zlar buzilgan bo'lishi mumkin
  (`ko°ndalangiga`), shuning uchun OCR kitob savollari `quality: "ocr"` bilan
  belgilanadi.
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
