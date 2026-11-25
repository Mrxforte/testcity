# Geografiya — xarita, jadval va statistika

6 ta darslik (5–10-sinf) matnga aylantirilgan, 14 turdagi faktlar ajratilgan va
bilim grafi qurilgan. Profil: [PROFILE.json](./PROFILE.json).
Qoidalar: [RULES.md](../RULES.md) (arxetip `data_interpretation`, manba
siyosati `textbook`, yangi **R6** — suv belgisi va shrift artefaktlari).

```
content/geografiya/
  books/<kitob>/
    source/Geografiya.txt      matn (<<<PAGE n>>>), --drop-watermark bilan o'qilgan
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/                 entities/relations/quiz_items/seeds + stats.json
  knowledge/                   fan darajasidagi birlashma
  PROFILE.json / README.md
```

## Kitoblar

| Kitob | Sinf | Bet | Nashr yili | Manba |
|---|---|---|---|---|
| `5-sinf-geografiya` | 5 | 113 | 2020 | «Tabiiy geografiya boshlang'ich kursi» (2020) |
| `6-sinf-geografiya` | 6 | 160 | 2017 | «Materiklar va okeanlar tabiiy geografiyasi» |
| `7-sinf-geografiya` | 7 | 176 | 2017 | Materiklar va okeanlar tabiiy geografiyasi |
| `8-sinf-ijtimoiy-iqtisodiy-geografiya` | 8 | 176 | 2019 | O'zbekiston iqtisodiy va ijtimoiy geografiyasi |
| `9-sinf-jahon-ijtimoiy-iqtisodiy-geografiyasi` | 9 | 177 | 2019 | Jahon iqtisodiy-ijtimoiy geografiyasi |
| `10-sinf-geografiya` | 10 | 160 | 2017 | Geografiya (tabiiy geografiya asoslari) |

Nashr yillari `content/library/books.json` inventaridan (`source/metadata.json`,
`structure/structure.json` dagi `edition` bloki) olingan.

Barcha PDF raqamli matn qatlamiga ega — OCR ishlatilmagan (`blocked_quality: []`).

## Fakt turlari (14)

| Tur | Maydonlar | Nima beradi |
|---|---|---|
| `section` | `number`, `title`, `chapter`, `marker` | mavzu tarmog'i (`topics` o'rniga) |
| `definition` | `term`, `definition` | atama savoli |
| `key_term` | `term`, `topic_terms` | § boshidagi tayanch tushunchalar |
| `figure` | `number`, `caption` | rasm izohi |
| `map` | `number`, `caption` | izohida xarita/atlas bo'lgan rasm |
| `table` | `number`, `caption` | jadval sarlavhasi |
| `table_row` | `table`, `caption`, `row_label`, `headers`, `values` | PDF jadvalining haqiqiy qatori |
| `statistic` | `subject`, `value`, `unit` | sonli ko'rsatkich (bir xil birlikdagi chalg'ituvchilar) |
| `climate` | `zone`, `statement` | iqlim mintaqasi |
| `region` | `name`, `statement` | mintaqa/qit'a |
| `process` | `name`, `statement` | jarayon (urbanizatsiya, migratsiya…) |
| `history` | `year`, `statement` | kashfiyot va voqea yili |
| `application` | `statement` | qo'llanilishi |
| `task` | `task`, `number` | darslikning savol va topshiriqlari |

Sifat filtrlari:

- `statistic` — faqat birlik bilan kelgan son (`194 ta`, `1 mln km²`, `40 foiz`);
  bir xil sahifadagi bir xil qiymat takrorlanmaydi; fe'l/gerund bilan tugagan
  "ega" (`bosqichdan o'tib`) tashlanadi.
- `table_row` — faqat PDF jadvalidan (`--pdf`); bosilgan `N-jadval` belgisi
  bo'lmagan jadvallar yozilmaydi, chunki savol ularga havola qila olmaydi.
- `figure`/`map` — izoh 2–10 so'z, `;`/`=`/`/` yo'q, yarim gap (`…uchun`,
  `…bilan`) rad etiladi; 5-sinfda rasm izohi bosilmagan, shu sababli
  `figure`/`map` fayllari yo'q.
- `section` — 8-sinfda § raqami bosilmagan: sarlavhalar sahifa boshidagi
  BOSH HARFLI matndan olinadi, `marker: ""` bo'ladi va `section_title` savoli
  qurilmaydi.

## Bilim grafi

| Ko'rsatkich | Qiymat |
|---|---|
| Faktlar | 3 771 (14 tur) |
| Obyektlar | 3 807 |
| Bog'lanishlar | 3 869 (`in_topic` 3 513, `about_region` 236, `row_of` 105, `application_of` 15) |
| Seedlar | 1 805 (`statistic_value` 674, `section_title` 274, `term_definition` 265, `figure_caption` 243, `history_year` 239, `table_row_value` 65, `process_name` 22, `table_caption` 17, `climate_zone` 6) |

Kitoblar bo'yicha savollar: **9-sinf 509**, 8-sinf 309, 10-sinf 297, 6-sinf 278,
7-sinf 243, 5-sinf 169.

Barcha **7 yo'nalish** savol beradi: `MAP` (jadvallar, rasmlar), `STAT`
(ko'rsatkichlar, jadval qatorlari), `REGION` (hudud statistikasi), `TERM`
(atama/bo'lim), `HISTORY` (yil/ta'rif), `CLIMATE` (mintaqa nomi yashirilgan
matn), `PROCESS` (jarayon nomi yashirilgan ta'rif).

## Data struktura (U10) — AI uchun

Har kitob `structure/` qatlamiga bo'lingan: manifest + chunklar. Bu qatlam AI
training, deep thinking va internet-research uchun ishlatiladi (har chunk
sahifa, manba oralig'i va fakt teglari bilan bog'langan).

| Kitob | Bet | Qamrov | Fakt turi | Chunk |
|---|---|---|---|---|
| `5-sinf-geografiya` | 113 | 0.82 | 10 | 29 |
| `6-sinf-geografiya` | 160 | 0.93 | 14 | 70 |
| `7-sinf-geografiya` | 176 | 0.85 | 12 | 75 |
| `8-sinf-ijtimoiy-iqtisodiy-geografiya` | 176 | 0.95 | 10 | 42 |
| `9-sinf-jahon-ijtimoiy-iqtisodiy-geografiyasi` | 177 | 0.94 | 13 | 61 |
| `10-sinf-geografiya` | 160 | 0.84 | 13 | 36 |
| **Jami** | **962** | — | — | **313** |

Fan indeksi: `structure/index.json` (`subject → books → chunks`).

## Quvur (G0–G5)

```bash
# G0: PDF -> matn (suv belgisi va sahifa footer'i tashlanadi — R6)
python content/tools/pdf_to_text.py --pdf <pdf> --subject geografiya \
    --book <kitob> --name Geografiya --drop-watermark

# G3: matn + PDF jadval -> faktlar
python content/tools/extract_geography_facts.py --book <kitob> --pdf <pdf>


# G4: faktlar -> graf va 4 variantli savollar
python content/tools/build_knowledge_graph.py --subject geografiya

# G4b: kitob -> data struktura + chunklar (U10)
python content/tools/build_book_structure.py --subject geografiya

# G5: shartnoma
python content/tools/validate_structure.py --subject geografiya
python manage.py test catalog
```

`source/topics.json` yozilmaydi (`source_requirements.topics: false`): mavzu
tarmog'i `facts/section.json` dan quriladi. `table_row` uchun PDF kerak —
matn ko'rinishida ikki blokli jadval ustunlari aralashib ketadi.

## Cheklovlar (quality.notes)

- Suv belgisi matn sifatida bosilgan — `--drop-watermark` bo'lmasa so'zlar
  `i//qtisodiyotining` kabi buziladi.
- 8-sinfda `i` harfi shriftda yo'q (`(cid:3444)`), 6-sinfda `(cid:39)` — `→`;
  8-sinfda kirill ko'rinishidagi lotin harflari (`O‘zbеkistоnning`) uchraydi.
  Hammasi ekstraktorda `fix_artifacts()` bilan tiklanadi.
- 9/10-sinfda rasm izohlari ikki ustunli sahifada uziladi — izoh faqat aniq
  matnli qismdan olinadi, ba'zi izohlar qisqargan.
- Ma'lumotnoma (`reference/`) va sertifikat profillari hozircha yo'q.
