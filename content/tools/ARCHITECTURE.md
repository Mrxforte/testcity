# `content/tools` — arxitektura va kengaytirish qoidalari

Bu hujjat **kodni keyin o'zgartiradigan odam uchun** yozilgan: qayerda nima
turadi, qaysi qatlam nimaga javob beradi, yangi fan/kitob/oila/qadam qo'shganda
qaysi faylga tegish kerak — va qaysi faylga **tegmaslik** kerak.

> Qoidalar va ma'lumot shartnomasi — [RULES.md](../RULES.md), registrlar —
> [schema/](../schema). Bu fayl faqat **kod tuzilishi** haqida.

## 1. Qatlamlar (dependency rule: ichkariga qarab)

```
┌──────────────────────────────────────────────────────────────────┐
│ CLI qatlami (adapter)                                            │
│ sync_all · sync_content · sync_profiles · sync_readmes ·         │
│ ocr_blocked_books · build_book_structure · build_knowledge_graph  │
│ extract_*_facts · validate_structure · book_library …             │
│  - argparse, print, exit code                                    │
└───────────────┬──────────────────────────────────────────────────┘
                │ faqat pastga qaraydi
┌───────────────▼──────────────────────────────────────────────────┐
│ Domen qatlami (fan qoidalari)                                    │
│ SUBJECT_RULES · FAMILY_EXTRACTORS · FAMILY_BY_SUBJECT ·          │
│ archetype/spec registrlari · U10 qamrov hisobi                   │
└───────────────┬──────────────────────────────────────────────────┘
                │
┌───────────────▼──────────────────────────────────────────────────┐
│ `contentlib/` — umumiy primitivlar (framework-free)              │
│ paths · jsonio · pages · loader · pipeline                       │
└──────────────────────────────────────────────────────────────────┘
```

- **Pastga bog'lanish mumkin, yuqoriga emas.** `contentlib` hech qaysi tool'ni
  import qilmaydi; tool'lar `contentlib` ni ishlatadi.
- `contentlib` ichida `print`/`exit`/argparse **yo'q** — shuning uchun uni testda
  to'g'ridan-to'g'ri, vaqtinchalik papka bilan chaqirish mumkin.
- Har funksiya yo'lni **argument sifatida** oladi (globalsiz) — testda `TemporaryDirectory`.

## 2. `contentlib` modullari (SRP)

| Modul | Bitta vazifasi | Asosiy API |
|---|---|---|
| `paths` | Repo ichida nima qayerda: fan/kitob/manba fayllari | `subject_dirs`, `subject_codes(catalog_only=)`, `book_dirs`, `plain_sources`, `preferred_source`, `derived_source`, `SUBJECT_SKIP` |
| `jsonio` | JSON/JSONL o'qish-yozish (buzuq fayl = default) | `load_json`, `write_json`, `read_jsonl`, `write_jsonl`, `count_jsonl` |
| `pages` | `<<<PAGE n>>>` formati | `PAGE_MARK`, `split_pages`, `page_bodies`, `page_text`, `count_pages`, `dedupe_pages` |
| `loader` | Qo'shni tool'ni modul sifatida yuklash | `load_tool`, `call_tool` |
| `pipeline` | Qadamlar ketma-ketligi | `SubjectStep`, `BatchStep`, `run_steps`, `Report` |

**Nima uchun:** bu besh narsa ilgari 3–6 nusxada ko'chirilgan edi (`load_json` 5
joyda, `SUBJECT_SKIP` 4 joyda, `PAGE_MARK` 4 joyda). Bitta joyda o'zgartirish =
butun quvurda o'zgarish; nusxa ko'chirish esa "bir joyda tuzatdim, boshqasida
qoldi" xatosini beradi.

## 3. Pipeline abstraksiyasi (OCP)

`sync_all.py` — quvurning yagona joyi:

```python
steps = [
    pipeline.SubjectStep("facts", "faktlar", refresh_facts),        # --facts bilan
    pipeline.SubjectStep("graph", "bilim grafi", build_graph),
    pipeline.SubjectStep("structure", "kitob strukturalari", build_structure),
    pipeline.BatchStep("profiles", "profillar", write_profiles),
    pipeline.BatchStep("readmes", "README", sync_readmes),
    pipeline.BatchStep("validate", "tekshiruv", validate),
]
```

Yangi qadam qo'shish = ro'yxatga bitta `Step` qo'shish. `run_steps` qadamni
`try/except` bilan o'ramaydi, lekin qadam **xatoni qaytaradi** (exception emas),
shuning uchun bitta kitob buzilsa qolganlari davom etadi.

## 4. Fan qoidalari — ma'lumot, kod emas

Yangi fan qo'shishda **kod o'zgarmaydi** (U9 tamoyili):

1. `PROFILE.json` — `family`, `archetype`, `fact_kinds`, `directions`, `catalog`.
2. Oila ekstraktori `extract_structural_facts.py` → `SUBJECT_RULES` (+`FAMILY_EXTRACTORS`).
3. Yo'nalishlar `sync_profiles.py` → `FAMILY_DIRECTIONS`.
4. Oila umuman yangi bo'lsa (masalan `sport`), `extract_structural_facts.py` ga
   bitta funksiya + `FAMILY_EXTRACTORS` yozuvi, `RULES.md` 3.5 jadvali.

Kitob qo'shish — faqat ma'lumot: `content/library/books.json` → `sync_content.py`
(matn/metadata/fakt/struktura), `ocr_blocked_books.py` (skan bo'lsa), keyin
`sync_all.py`.

## 4.1 Savol generatsiyasi (`itemgen/`)

Kontent quvuri faktlarni yig'adi; **savol yasash** alohida paketda:

```
CLI: content/tools/generate_items.py        (--subject, --per-algorithm, --resume)
itemgen/contracts.py   Item + validate_item  (4 variant, javob indeksi, dalil, izoh)
itemgen/registry.py    @algorithm(...)       (fan bo'yicha 20 ta algoritm)
itemgen/evidence.py    topic -> {book,page,quote}  (darslikdan haqiqiy iqtibos)
itemgen/dedupe.py      matn + struktura kaliti (16% dublikat muammosini yopadi)
itemgen/runner.py      generate -> validate -> dedupe -> JSONL + report
itemgen/subjects/      <fan>.py  (har fan o'z algoritmlari bilan)
```

Qoidalar: har savol `evidence{book,page,quote}` bilan; javob **qayta hisoblanadi**
(`tags` ichidagi `eq=...`, `legs=...` dan mustaqil validator); parametrlar RNG bilan
tanlanadi, shuning uchun kam matn ? ko'p noyob masala; `--resume` mavjud
`items.jsonl` ni filtrga yuklaydi. Katta yurgizishlar `content/*/generated/items.jsonl`
ga yoziladi va git'ga tushmaydi (namuna + `report.json` commit qilinadi).

## 4.2 Bazaga yuklash (`import_generated_items`)

`itemgen` fayl yozadi, **baza alohida qadamda** to'ladi — shuning uchun generatsiya
serverga bog'lanmaydi va bir faylni bir necha marta yuklash xavfsiz:

```
application/assessment/item_import.py   item -> Question qatorlari (sof, Django yo'q)
api/management/commands/import_generated_items.py   bulk_create + job checkpoint
```

* `item_key = sha256(subject|algorithm|savol|variantlar|javob)` — `Question.item_key`
  `unique` (NULL = eski qatorlar), shuning uchun qayta import 0 yangi qator qo'shadi.
* `--batch-size` (default 1000) — har to'plam bitta tranzaksiyada; `--job <id>`
  berilsa `QuestionGenerationJob.checkpoint`/`imported_count` yangilanadi, ya'ni
  uzilgan yuklashni davom ettirish mumkin.
* `--dry-run` bazaga tegmasdan hisobot beradi; `--status` yuklanayotgan savollarning
  holati (default `CANDIDATE`); tarix banki `--allow-tarix`siz himoyalangan.
* Manba: `source_citation` = `<kitob> — <bet>-bet`, `generation_config` ichida
  algoritm, seed, mavzu va dalil iqtibosi saqlanadi.

Baza manzili env bilan boshqariladi: `DATABASE_URL=postgres://user:pass@host:5432/db`
(yoki `DB_ENGINE=postgresql` + `DB_*`), `DB_CONN_MAX_AGE`, pooler uchun
`DB_DISABLE_SERVER_SIDE_CURSORS=1`.

## 4.2.1 Test yig'ish filtri (`question_filter`)

Bitta bank — uch xil test. Savollar nusxalanmaydi, filtr bilan yig'iladi
(`application/assessment/question_filter.py`, Django'siz):

* `QuestionFilter` — `subjects`, `grades`, `topics`, `books`, `difficulties`,
  `competencies`, `algorithms`, `require_evidence`;
* `topic_test(items, topic, per_test)` — bitta mavzu, algoritmlar bo'yicha
  round-robin (bitta algoritmdan to'lib qolmasin);
* `book_test(items, book, per_topic, max_topics)` — bitta darslik ichidagi mavzular;
* `exam_test(items, "DTM", ...)` — tasdiqlangan blueprint: 3 majburiy fan × 10
  (1.1 ball) + asosiy 30 (3.1) + ikkinchi 30 (2.1); yetishmagan fan
  `meta["missing"]` ga yoziladi, boshqa fan bilan to'ldirilmaydi.

```
python content/tools/build_tests.py --subject matematika --per-topic 10
```

## 4.3 Formulali oilalar (`itemgen/formula.py`)

Ko'p fanlarda savol bir shaklda: `A = f(B, C)` + sonli matnli masala + birlik.
Shuning uchun ular **jadval** bilan yoziladi, har biri alohida kod emas:

```python
FormulaFamily(code="fizika-01", title="Tekis harakat tezligi", formula="s/t",
              question="Avtomobil {s} yo'lni {t} da bosib o'tdi. Tezligi qanday?",
              symbols=(SymbolSpec("s", "yo'l", "m", DISTANCE),
                       SymbolSpec("t", "vaqt", "s", TIME)),
              wrong=("s*t", "t/s"), keywords=("tezlik",))
```

* `symbols` — qiymatlar jadvali; `factors=(1,2,3,5)` qisqa jadvaldan minglab
  noyob masala beradi (`kam matn — ko'p kombinatsiya`), `boost_limit` katta
  sonlarni (zichlik, molyar massa) ko'paytirishdan saqlaydi.
* `wrong` — o'quvchi qiladigan tipik xatolar (teskari formula, kvadratni unutish);
  chalg'ituvchilar shulardan olinadi, tasodifiy sondan emas.
* Javob **ikki marta** hisoblanadi: builderda `sympy` bilan, keyin
  `validate_family_item` `tags=("fx=...", "vals=...")` dan qayta yechadi.
* `phrasings` — bir xil masalaning boshqa tahrirlari (matn jonli bo'lsin).
* `itemgen/subjects/<fan>.py` da faqat jadval turadi; yangi qoida = yangi qator.

Hozir jadval bilan qoplangan fanlar: `fizika`, `kimyo`, `astronomiya`,
`geografiya`, `biologiya` (har biri 20 algoritm); `matematika` — 20 ta
qo'lda yozilgan algoritm + 4 ta boshlang'ich sinf oilasi
(`itemgen/subjects/matematika_boshlangich.py`, `grades=(1..4)`) + 6 ta
darslik mavzusiga qat'iy bog'langan oila (`itemgen/subjects/matematika_5sinf.py`,
`matematika-25..30`, 5-sinf).

## 4.3.1 Mavzuga bog'langan oilalar (`itemgen/curriculum.py`)

`formula.py` dalilni kalit so'z bo'yicha tanlaydi — shu sababli algebra masalasi
5-sinfning "Oilada tejamkorlik" bobidan iqtibos olib qolishi mumkin edi. Bu modul
shu erkinlikni olib tashlaydi:

```python
CurriculumFamily(
    code="matematika-25", title="Harakatga doir masala",
    pin=TopicPin(book="5-sinf-matematika-1-qism",
                 title_re=r"^Harakatga doir masalalar$", grade=5,
                 directions=("PRACTICE",), keywords=("tezlik", "masofa", "vaqt")),
    symbols=(Symbol("v", "tezlik", "km/soat", SPEEDS), ...),
    cases=(Case(code="masofa", marker="bosib o'tadi", target="s", formula="v*t",
                inputs=("v", "t"), wrong=("t", "v", "v+t"), ...),
           Case(code="tezlik", marker="tezligini toping", target="v",
                formula="d/t", inputs=("d", "t"), derived=(("d", "v*t"),), ...)),
)
```

* `TopicPin` — kitob + mavzu nomi (regex) + sahifa oralig'i. Iqtibos **faqat**
  shu mavzuning sahifalaridan olinadi, ya'ni savol ↔ sahifa ↔ mavzu bitta
  shartnoma.
* `Case` — qoidaning bitta **yo'nalishi**: qaysi belgi so'raladi, qaysi belgilar
  beriladi, savol matni, birlik va `wrong` (e'lon qilingan xato modellari).
  `derived` berilgan sonlarni izchil qiladi (`s = v*t`), `order`/`distinct`
  maktabga mos qiymatlarni kafolatlaydi.
* Javob **uch marta** tekshiriladi: builder, `validate_pinned` (teglardan),
  `resolve_from_text` (savol matnidagi sonlardan, yo'nalishni marker bilan
  aniqlab). Uchtasi mos kelmasa savol chiqmaydi.
* `distractors_for` har bir noto'g'ri variantni e'lon qilingan ifoda bilan qayta
  hisoblaydi; variant yetmasa `ItemError` — "to'ldiruvchi" son o'ylab topilmaydi.
* Yangi mavzu = yangi `CurriculumFamily` qatori, kod o'zgarmaydi.

Ishlab chiqarish quvuri (`content/tools/production/`) sukut bo'yicha faqat shu
pinlangan oilalarni chiqaradi: ularning har bir savolini mustaqil tekshirish
mumkin. Boshqa algoritmlar `--allow-legacy` / `--allow-generic` bilan ochiladi.

### Yuklama byudjeti (`itemgen/budget.py`)

Egasi qoidasi: **1–4 sinflar juda yengil** — bir sinfga bir fandan `low_cap`
(default 10) savol; **5–11 sinflar** qolgan hajmni oladi. Byudjet generatsiyadan
keyin, dedupe'dan keyin qo'llanadi (`GradeBudget.apply`), `report.json` da
`per_grade` va `grade_budget.dropped` ko'rinadi:

```
python content/tools/generate_items.py --subject matematika --per-algorithm 200
python content/tools/generate_items.py --subject matematika --low-grade-cap 10
python content/tools/generate_items.py --subject matematika --no-grade-budget
```

## 5. Kengaytirish nuqtalari (extension points)

| Nima qo'shmoqchisiz | Qayerga yozasiz | Nimaga tegmaysiz |
|---|---|---|
| Yangi fan | `PROFILE.json` + `SUBJECT_RULES`/`FAMILY_BY_SUBJECT` | `sync_all`, `pipeline`, validator |
| Yangi fakt turi | `PROFILE.json.fact_kinds` + ekstraktor | domen qatlamidan yuqoriga |
| Yangi domen oilasi | `extract_structural_facts.py` + `FAMILY_DIRECTIONS` | CLI, `contentlib` |
| Yangi mavzuga bog'langan oila | `itemgen/subjects/<fan>_<sinf>.py` (`CurriculumFamily`) | `curriculum.py`, `verify.py` |
| Yangi quvur qadami | `sync_all.build_steps()` | tool'lar ichidagi mantiq |
| Yangi artefakt formati | `contentlib/pages.py` yoki yangi modul | har bir tool alohida |
| Yangi hisobot/tekshiruv | `validate_structure.py` (`Report.quality`) | ekstraktorlar |
| Yangi ishlab chiqarish qadami | `production/cli.py` + `production/README.md` | `itemgen` generatorlari |

## 6. Bog'liqliklar (dependency inversion)

Tool'lar bir-birini **nom bilan** chaqiradi, import emas:

```python
loader.call_tool("build_knowledge_graph", ["--subject", subject, "--quiet"])
```

- `sync_all` → `sync_content` (ekstraktor xaritasi uchun, `load_tool` bilan);
- `sync_content` → `extract_structural_facts`, `build_book_structure`;
- `ocr_blocked_books` → `sync_content` (fakt/struktura qadamlarini qayta ishlatadi),
  `ocr_pdf_book`, `clean_ocr` (subprocess, xato izolyatsiyasi uchun).

Shu sababli testda istalgan qadamni soxta obyekt bilan almashtirish mumkin.

## 7. Testlar qanday yoziladi

| Test fayli | Nimani qo'riqlaydi |
|---|---|
| `test_contentlib.py` | primitivlar + **arxitektura qo'riqchisi**: tool'lar `contentlib` ni ishlatadi, `load_json`/`PAGE_MARK` nusxalari qaytib kelmaydi |
| `test_subject_families.py` | har oila o'z faktlarini beradi, U10 qamrov qoidalari, `image_only` qarori |
| `test_ocr_backfill.py` | OCR tanlovi, tartib, `dedupe`, `sync_all` filtri |
| `test_content_structure.py` | repo shartnomasi (`validate_structure`), katalog |
| `test_book_library.py` | inventar, nashr yili/raqami |

Qoida: **domen qoidasi o'zgarsa — test; primitiv o'zgarsa — `test_contentlib`;
CLI matni o'zgarsa — test yozilmaydi.**

## 8. Nomlash va uslub

- Fayl/funksiya: `snake_case`; tool fayli — `<fe'l>_<obyekt>.py` (`build_*`,
  `extract_*`, `sync_*`, `validate_*`).
- Har tool'da `main(argv: list[str] | None = None) -> int` — testdan ham,
  `loader.call_tool` dan ham chaqiriladi.
- Foydalanuvchiga chiqadigan matn **o'zbek tilida**, kod/dokstring **ingliz tilida**.
- Determinzim (U5): tartiblangan `sorted(...)`, `json.dumps(..., ensure_ascii=False)`,
  barqaror `id` (`<fan>:<kitob>:chunk:NNNN`).

## Kitoblar reyestri (`books_manifest.json`)

Qaysi kitob ishlangani **markaziy faylda** turadi, har bir papkada emas:

```bash
python content/tools/book_registry.py --update    # reyestrni yangilash
python content/tools/book_registry.py --report    # jadval: mavzu/chunk/fakt/savol
python content/tools/book_registry.py --pending   # navbatdagi PDF va qismiy kitoblar
```

Fayl: `content/books_manifest.json`. Har bir kitob uchun:

| Maydon | Ma'nosi |
|---|---|
| `status` | `PROCESSED` (5 bosqich to'liq) ? `PARTIAL` (nimadir yetishmaydi) ? `MISSING` (papka yo'q) |
| `stages` | `source` ? `topics` ? `structure` ? `facts` ? `knowledge` |
| `counts` | `topics`, `chunks`, `facts`, `quiz_items`, `published_items` |
| `source_sha256` | manba matnining fingerprint'i ? o'zgargan kitob darhol ko'rinadi |
| `first_seen` / `processed_at` | faqat haqiqiy o'zgarishda yangilanadi |

Qoidalar:

* **Yangi kitob** ? PDF yoki `content/<fan>/books/<kitob>/source/` paydo bo'lsa,
  `--update` uni `pending` yoki `PARTIAL` sifatida qo'shadi (hech narsa
  o'chirilmaydi).
* **Qayta yurgizish** ? o'zgarish bo'lmasa fayl **bayt-baytiga bir xil** qoladi
  (`content_digest`), shuning uchun git diff shovqin qilmaydi.
* **PDF navbati** ? `content/<fan>/pdfs/*.pdf` uchun kitob papkasi bo'lmasa,
  `pending` ga `PDF_ONLY` bo'lib tushadi.
* **O'chirilgan kitob** ? yozuv `MISSING` bo'lib qoladi, jimgina yo'qolmaydi.

`published_items` ? `batches/published/*.ndjson.xz` dagi `evidence.book` bo'yicha
sanaladi: qaysi kitob bankka nechta savol bergani ko'rinadi.
