# Tarix — matn, faktlar va savol banklari

Fan kontenti `active` holatda: darsliklar → faktlar → 100 000 talik banklar →
backend. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

## Tuzilma

```
content/tarix/
  books/<kitob>/
    source/   <Nomi>.txt (<<<PAGE n>>>), .ocr.txt, .clean.txt, topics.json, titles.json
    facts/    chA.json, chB.json, …  ({chapter, topics:[{number,title,page,items[]}]})
  banks/      <kitob>.ndjson.xz + manifest.json (11 ta bank)
```

- `facts_layout: chapter_files` — fakt `page` i mavzudan olinadi.
- Bilim grafi yo'q: savollar `generate_questions.py` bilan to'g'ridan-to'g'ri
  faktlardan yasaladi (20 kombinatsiya).

## Kitoblar (11)

| Papka | Sinf | Mavzular | Holat |
|---|---|---|---|
| `6-sinf_Qadimgi_dunyo_tarixi` | 6 | 44 | 100 000 test |
| `7-sinf_Jahon_tarixi` | 7 | 44 | 100 000 test |
| `7-sinf_Ozbekiston_tarixi` | 7 | 42 | 100 000 test |
| `8-sinf_Jahon_tarixi` | 8 | 32 | 100 000 test |
| `8-sinf_Ozbekiston_tarixi` | 8 | 40 | 100 000 test (skan, OCR) |
| `9-sinf_Ozbekiston_tarixi` | 9 | 37 | 100 000 test |
| `9-sinf_Jahon_tarixi` | 9 | 41 | 100 000 test (skan, OCR) |
| `10-sinf_Jahon_tarixi` | 10 | 22 | 100 000 test |
| `10-sinf_Ozbekiston_tarixi` | 10 | 28 | 100 000 test |
| `11-sinf_Jahon_tarixi` | 11 | 29 | 100 000 test |
| `11-sinf_Ozbekiston_tarixi` | 11 | 22 | 100 000 test |

Batafsil quvur va yuklash buyruqlari: [books/README.md](./books/README.md).

## Fakt turlari (6)

| Tur | Maydonlar | Jami |
|---|---|---|
| `date_event` | `date`, `date_label`, `event` | 2 717 |
| `term` | `term`, `definition` | 1 688 |
| `person` | `person`, `role`, `activity` | 1 503 |
| `cause` | `cause`, `effect` | 1 398 |
| `place` | `place`, `event` | 1 028 |
| `number` | `number`, `unit`, `meaning` | 600 |

Har bir yozuvda `kind` + `evidence` (R1) bor; to'liq bo'lmagan yozuv savolga
aylanmaydi (R4).

## Yo'nalishlar (7)

`EVENT`, `PERSON`, `WAR`, `YEAR`, `CITY`, `FACT`, `LOGICAL` —
karta kodlari `domain/assessment/directions.py` bilan aynan mos
(`catalog/tests/test_content_structure.py` tekshiradi).

20 kombinatsiya: `DATE_TO_EVENT`, `EVENT_TO_DATE`, `PERSON_TO_ACTIVITY`,
`ACTIVITY_TO_PERSON`, `TERM_TO_DEFINITION`, `DEFINITION_TO_TERM`, `MATCHING`,
`CHRONOLOGY`, `TRUE_FALSE`, `CAUSE_TO_EFFECT`, `EFFECT_TO_CAUSE`,
`COMPARE_SIMILAR`, `COMPARE_DIFFERENT`, `SOURCE_BASED`, `MAP_BASED`,
`ODD_ONE_OUT`, `WHO_WAS_FIRST`, `MAIN_CAUSE`, `NUMBER_TO_MEANING`, `PLACE_TO_EVENT`.

## Cheklovlar

- **8-sinf O'zbekiston, 9-sinf Jahon — skan (OCR).** Matn xatolari bor; savollar
  faqat tekshirilgandan keyin bankka kiradi (R2).
- Banklar `.xz` arxivda — ochish uchun `manifest.json` dagi `archive` dan foydalaning.

## Tekshiruv

```bash
python content/tools/validate_structure.py --subject tarix --strict   # 0 xato, 0 ogohlantirish
python manage.py test catalog
```
