# Production CLI (3 000 000 savol quvuri)

```bash
python -m content.tools.production status                # haqiqiy sonlar + checkpoint
python -m content.tools.production run --batch 1         # N ta bajarish birligini yurgizish
python -m content.tools.production resume                # checkpointdagi keyingi birlikdan davom
python -m content.tools.production audit                 # shard butunligi + mavzu qamrovi
python -m content.tools.production run-all               # to'xtash shartigacha birliklarni aylantirish
python -m content.tools.production export --batch 1      # export/<fan>.json + export/banks/<kitob>.ndjson.xz
python -m content.tools.production publish               # published/<fan>.json — tozalangan, darvozadan o'tgan bank
python -m content.tools.production approve --batch 1 --file approvals.json --approver "ism"
```

## Hisoblagichlar (faqat oxirgisi 3 mln ga kiradi)

| Hisoblagich | Ma'nosi | Qayerdan olinadi |
|---|---|---|
| `candidate_count` | generatsiya qilingan barcha qatorlar | `candidates/` + `rejected/` |
| `verified_count` | mustaqil tekshiruvdan o'tganlari | `candidates/unit-*.jsonl` |
| `approved_count` | **muharrir** tasdiqlaganlari | `approvals.json` ∩ verified |
| `released_count` | `.jsonl.xz` shardga chiqarilganlari | `shards/**/shard-*.jsonl.xz` |

`status` va `audit` bu sonlarni har safar **fayllardan qayta sanaydi**;
checkpointdagi raqamga ishonmaydi.

## Fayl tuzilmasi

```
content/batches/
  PRODUCTION_STATE.json            # davomiylik fayli (atomik yangilanadi)
  index/keys.txt                   # batchlararo dublikat indeksi (item_key)
  logs/production.log              # bajarilish jurnali
  round-01/                        # `bank_schedule_30.json` dagi round nomi
    manifest.json                  # mavjud round shartnomasi + `production` bloki
    plan.json                      # unit -> (fan, algoritm) barqaror xaritasi
    coverage.json                  # algoritm urinishlari va bo'shliqlar (gap)
    candidates/unit-0000.jsonl     # verified candidate'lar
    rejected/unit-0000.jsonl       # rad etilganlar + sabab
    reports/unit-0000.json         # birlik hisoboti (davomiylik, sabablar, mavzular)
    approvals.json                 # muharrir tasdig'i (faqat `approve` yozadi)
    export/matematika.json         # fan bo'yicha bank (verified, dublikatsiz)
    export/nemis-tili.json         # har bir fan uchun alohida fayl
    export/index.json              # fanlar, sonlar, fayl yo'llari
    export/banks/7-sinf_Fizika.ndjson.xz   # server uchun: kitob = bitta arxiv
    export/banks/manifest.json             # count / raw_sha256 / archive_bytes
    shards/matematika-05/shard-0001.jsonl.xz
    audit.json                     # audit natijasi
```

`content/bank_schedule_30.json` ? 30 round x 100 000, shard 5 000, round ichida 20
shard; CLI batch hech qanday sonni o'zi o'ylamaydi, shu rejadan oladi.

**Fan tartibi:** `plan.codes` fan bo'yicha bloklab yoziladi. Bir fanning
oilalari tugasa (`coverage.gap`), `run-all` o'sha birliklarni tashlab, rejadagi
keyingi fanning oilalariga o'tadi — shu bilan "bir fanni tugatib, keyingisiga
o'tish" alohida rejim talab qilmaydi. Yangi fan rejaga faqat kod qo'shish bilan
kiradi (`plan.json` dagi mavjud kodlar o'z joyida qoladi).

**Bank eksporti:** `export` verified candidate'larni matn bo'yicha dublikatlardan
tozalab, ikki ko'rinishda yozadi (atomik, generatsiya ketayotganda ham yarim
fayl qolmaydi):

- **Fan ko'rinishi** (muharrir uchun) — `export/<fan>.json` (massiv),
  `export/<fan>.jsonl` (qatorlar), `export/index.json` (sonlar, yo'llar).
- **Kitob ko'rinishi** (serverga yuklash uchun) — `export/banks/<kitob>.ndjson.xz`
  va `export/banks/manifest.json` (`count`, `raw_bytes`, `raw_sha256`,
  `archive_bytes`). Tarix banklari (`content/tarix/banks/`) bilan bir xil shakl:
  importchi arxivni **ochmasdan** oqim bilan o'qiydi
  (`application.assessment.item_import.read_jsonl` `.xz` ni qo'llaydi), shuning
  uchun bir kitob = bitta arxiv, xotirada faqat bitta batch turadi.

`--layout subject|book|both` bilan tanlanadi (default: `both`).

**Nashr (`publish`):** barcha manbalardan (`batches/*/candidates`, `<fan>/generated/items.jsonl`,
`books/*/knowledge/quiz_items.jsonl`) savollarni yig'ib, **matnni tuzatadi va sifat
darvozasidan o'tkazadi**, keyin `batches/published/<fan>.{json,jsonl,ndjson.xz}` yozadi
(`index.json` — sonlar va sabablar, `quarantine.ndjson` — rad etilganlar sababi bilan).

Tuzatish (`content/tools/repair_bank.py`, manba fayllar **o'zgarmaydi**):
`bo4lgani` → `bo'lgani` (formuladagi `KMnO4` tegilmaydi), `+0`/`*1` atamalari,
`A)` prefiksli variantlar, ortiqcha bo'shliqlar. Raqamli variantlar 6x dan katta
farq qilsa — javobga yaqin noto'g'ri qiymatlar bilan qayta yasaladi
(`distractor_source=rebuilt_near_miss`), javob matni va mazmuni o'zgarmaydi.

Darvozadan rad etiladi: sinf 5–11 dan tashqari, savol < 25 belgi, `rasm/grafik`
havolasi (rasm yo'q), `25 - 72` kabi imkonsiz ayirish, o'qilmaydigan matn,
takror variant, javob kaliti yo'q, izoh < 40 belgi, 6x dan katta raqamli farq.

**Shard tartibi:** fan + sinf papkasi (`shards/matematika-05/`), ichida qatorlar
kitob va sahifa bo'yicha tartiblangan. Shunday qilib 5-sinf matematikasi bir
papkada turadi, lekin batch manifesti umumiy sonlarni saqlaydi.

**Bajarish birligi (unit)** — checkpoint birligi, bank tuzilmasi emas: bitta
`(fan, algoritm)` dan `--unit-size` (default 250) savol. Birlik tugagach
`PRODUCTION_STATE.json` atomik almashtiriladi; yarim birlik hech qachon qolmaydi.

## Nima tekshiriladi (`verify.py`)

1. **Kontrakt** — 4 ta noyob variant, sahifa ≥ 1, iqtibos ≥ 12 belgi, izoh ≥ 40 belgi.
2. **Teglardan qayta yechish** — algoritm validatorining o'zi (`fx`/`vals`).
3. **Matndan qayta yechish** — `curriculum.resolve_from_text` savoldagi sonlarni
   qayta o'qib, **savolda so'ralgan** kattalikni yechadi.
4. **Chalg'ituvchilar** — har bir noto'g'ri variant e'lon qilingan xato modeli
   (`d1..d5`) bilan qayta hisoblanadi; variantlar orasida "javobga juda yaqin"
   yoki nol bo'lganlari rad etiladi.
5. **Manba** — iqtibos kitobning o'sha sahifasida **so'zma-so'z** uchraydi
   (kitob matni qayta o'qiladi) va `pin=` mavzu oralig'i ichida yotadi.

Faqat pinlangan oilalar (`itemgen/curriculum.py`) to'liq chuqurlikda tekshiriladi
(mavzu oralig'i + yo'nalish tegi). `--allow-legacy` va `--allow-generic` bilan
ochiladigan qatlamlar ham kontrakt, validator, manba va balans tekshiruvlaridan
o'tadi — ular faqat pin oralig'i va e'lon qilingan distraktor modeli
tekshiruvidan ozod, shuning uchun sukut bo'yicha o'chirilgan.

**Sahifa manzili (`page_of_quote`):** `topics.json` mavzuning *boshlanish*
betini yozadi, mavzu matni esa bir necha betga cho'ziladi. Shu sababli har bir
iqtibosning haqiqiy beti `itemgen/evidence.py: page_of_quote()` bilan kitob
matnidan qidirib topiladi (mavzu, fakt, matching va eski algebra builderlari
uchun bir xil). Topilmasa qator chiqarilmaydi — noto'g'ri bet yozilmaydi.

## 3 mln reja: 30 fan × 100 000

`content/bank_schedule_30.json` 30 raundni (har biri 100 000, 20 shard) belgilaydi;
`docs/NON_HISTORY_SUBJECT_ROLLOUT.md` fan tartibini beradi. Har raund bitta fan
bo'ladi: fan algoritmlari `gap` bo'lgach `run-all` keyingi fanga o'tadi.

Sig'imni avval hisoblab olish (kitob hajmi → kutiladigan savol soni):

```bash
python content/tools/capacity_plan.py                 # jadval
python content/tools/capacity_plan.py --json content/capacity_plan.json
```

Ustunlar: `kitob` (darsliklar), `mavzu` (topics.json), `gap` (manba topilgan
gaplar), `fakt`, `native` (ro'yxatdagi algoritmlar), `real` (mavzu+fakt+native),
`kombin` (matching: C(juftlik, 4)), `reja` / `yetishmaydi` (100 000 ga nisbatan).
`book_volume` maydoni har bir kitob bo'yicha mavzu/gap/fakt kesimini beradi.

## Muharrir tasdig'i

Kod hech qachon o'z mahsulotini VERIFIED qilib belgilamaydi. Tasdiq alohida fayl
bilan beriladi:

```json
{"approver": "M. Karimov", "notes": "5-sinf 1-qism, 1-10 mavzu ko'rildi",
 "approved": ["<item_key>", "..."]}
```

`approve` faylni o'qiydi, faqat verified va noma'lum bo'lmagan kalitlarni qabul
qiladi, keyin `--package` bilan shardni yozadi. Shard **bir marta** yoziladi:
mavjud faylni qayta yozish `StorageError` beradi.

## To'xtash shartlari

- `BLOCKED_SOURCE_COVERAGE` — barcha rejalashtirilgan algoritmlar `gap` bo'ldi
  (manba yetmadi). Savol o'ylab topilmaydi, bo'shliq `coverage.json` ga yoziladi.
- `BLOCKED_AWAITING_APPROVAL` — verified candidate'lar bor, tasdiq yo'q.
- `COMPLETE` — batch shardlari to'ldi.
- `NO_UNITS_LEFT`, `UNIT_BUDGET` — reja/limit tugadi.

## Testlar

```bash
python manage.py test catalog.tests.test_production
```

15 test: kalit mosligi (app importer bilan bir xil), verifier rad etishlari,
birlik atomligi + resume, dublikat indeksi, tasdiqsiz shard chiqmasligi, shard
qayta yozilmasligi, audit butunligi, CLI `status`/`run`/`resume`/`audit`/`approve`.
