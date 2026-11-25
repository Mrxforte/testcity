# Registrlar (`content/schema/`)

Bu papka — fan va sertifikat **turlari** ro'yxati. Profil (`PROFILE.json`,
`certificates/*.json`) faqat shu registrlardagi kodlarga tayanadi, shuning uchun
yangi fan turi yoki yangi imtihon qo'shilganda **kod o'zgarmaydi** (RULES.md U9).

```
schema/
  archetypes.json        fan arxetiplari + manba siyosatlari + sifat tekshiruvlari
  generators.json        savol ishlab chiqarish strategiyalari
  certificate_kinds.json milliy/xalqaro oilalar va turlar
  book_structure.json    U10: arxetip -> chunk birligi, qamrov chegaralari, chunk sxemasi
```

## 1. `archetypes.json`

Fan **qanday manbadan** va **qanday savol** yasashini belgilaydi.

| Kalit | Ma'nosi |
|---|---|
| `evidence_policies` | `textbook` / `spec` / `original` — savol nimaga tayanishi (RULES.md 3.7). |
| `checks` | Sifat tekshiruvlari kodi va izohi (`answer_in_options`, `numeric_tolerance`, …). |
| `archetypes` | Fan turlari. |

Arxetip yozuvi:

```json
"skill_language": {
  "name": "Til ko'nikmalari",
  "summary": "Tinglash/o'qish/yozish/gapirish. Darslik o'rniga CEFR deskriptori (spec).",
  "evidence_policy": "spec",
  "default_category": "language",
  "default_facts_layout": "kind_files",
  "generators": ["passage_comprehension", "skill_task"],
  "checks": ["answer_in_options", "option_length_balance", "skill_coverage"],
  "fact_kinds_hint": ["grammar_rule", "lexis", "passage", "descriptor", "task"]
}
```

- `generators` — **tavsiya**. Profil undan chetlashsa `deviations` ga sabab yozadi.
- `default_*` — skelet yaratishda ishlatiladigan standartlar.

## 2. `generators.json`

Har generator: qaysi `knowledge.layout` ni talab qiladi, qaysi artefaktni yozadi,
qaysi skript ishlatiladi.

| Kod | Layout | Artefakt | Produces |
|---|---|---|---|
| `book_bank` | `banks` | `banks/manifest.json` | `question_bank` |
| `seed_templates` | `graph` | `knowledge/seeds.jsonl` | `seeds` |
| `numeric_variants` | `graph` | `knowledge/seeds.jsonl` | `seeds` |
| `passage_comprehension` | `graph` | `knowledge/seeds.jsonl` | `seeds` |
| `skill_task` | `graph` | `knowledge/seeds.jsonl` | `seeds` |
| `map_table` | `graph` | `knowledge/seeds.jsonl` | `seeds` |

## 3. `certificate_kinds.json`

```json
"families": {
  "national": {"subject_required": true, "content_policies": ["textbook", "spec"], "score_modes": ["sum"]},
  "international": {"subject_required": false, "content_policies": ["original", "spec"], "score_modes": ["sum", "overall_band"]}
},
"kinds": {"ielts": {"family": "international", "score_mode": "overall_band", "band_step": 0.5}}
```

- Oilalar va turlar validator hamda test tomonidan tekshiriladi.
- `extension_examples` — kelajakda qo'shilishi mumkin bo'lgan turlar (DTM, olimpiada,
  Duolingo, GRE, DELF, Goethe…). Ular hozir **ro'yxatga kiritilmagan**, chunki
  `application/seeds.py` dagi `ExamProgram` hali yo'q.

## 4. `book_structure.json` (U10)

Har kitob qanday bo'laklarga (chunk) bo'linishini va qamrov chegarasini belgilaydi.
Profil `structure` bloki shu registrga tayanadi: `build_book_structure.py` shu yerdan
`chunk_unit`, `band_pages`, `min_page_coverage`, `min_fact_kinds` ni oladi.

| Kalit | Ma'nosi |
|---|---|
| `layers` | `source` → `facts` → `knowledge` → `structure` qatlamlari. |
| `chunk_units` | `section` (sarlavha bo'yicha) va `page_band` (sarlavhasiz kitob). |
| `archetypes` | Arxetip → `chunk_unit`, `band_pages`, `min_page_coverage`, `min_fact_kinds`. |
| `chunk_record` | Chunkning majburiy maydonlari va `text`/`research` izohi. |
| `training_record` | AI training uchun `input` / `context` / `labels` / `provenance` tavsifi. |

`structure_record.ready_rule` — `max(page_coverage, text_page_coverage, section_coverage) >=
min_page_coverage` **va** fakt turlari yetarli **va** `training.blocked` yo'q.
`text_page_coverage` faqat matni bor sahifalarni hisobga oladi (suv belgisi/URL qatorlari
matn sahifasi emas: kamida 100 belgi va 40 harf), shuning uchun rasmli kitob adolatli
baholanadi. `section_coverage` — fakt teggan chunk ulushi: `chapter_files` kitoblarda
fakt mavzuning birinchi beti bilan teglanadi, shuning uchun bet hisobi kam ko'rsatadi.

Matn qatlami yaroqsiz bo'lsa `build_book_structure.py` kitobni bloklaydi va matnni
chunkdan olib tashlaydi; validator qamrov talabini qo'ymaydi, faqat sifat
ogohlantirishi yoziladi (RULES G1):

| `training.blocked` | Sharti | Tiklash |
|---|---|---|
| `glyph_cipher` | boshqaruv belgilari > 2% (shriftda ToUnicode yo'q) | `ocr_pdf_book.py` |
| `no_text_layer` | o'qiladigan sahifa 3 tadan yoki 5% dan kam (skan kitob) | `ocr_pdf_book.py` |
| `image_only_workbook` | faqat rasm/raqam/mashq kataklari — o'qiladigan matn yo'q, OCR ham bermaydi | hech narsa: manba emas |

`structure_record.edition_field` — `source/metadata.json` bo'lsa manifestga
`edition{year, edition, edition_text}` qo'shiladi (manba: `content/library/books.json`,
`book_library.py` bilan to'ldiriladi).

## Yangi turni qanday qo'shish kerak
1. **Fan turi:** `archetypes.json` → `archetypes` ga yozuv. So'ng
   `--new-subject <kod> --archetype <yangi_kod>` ishlaydi.
2. **Generator:** `generators.json` → `generators` ga yozuv (`layout`, `artifact`,
   `produces`, `tool`). Profil `generators` da ishlatiladi.
3. **Imtihon turi:** `certificate_kinds.json` → `kinds` ga yozuv, keyin
   `application/seeds.py` dagi `ExamProgram`, keyin `--new-certificate`.
4. Har o'zgarishdan keyin: `validate_structure.py` (0 xato) +
   `python manage.py test catalog`, va `RULES.md` changelog'i.
