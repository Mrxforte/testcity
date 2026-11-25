# Kontent papkalari (fanlar va sertifikatlar bo'yicha)

> **Qoidalar:** [RULES.md](./RULES.md) — global majburiy shartnoma (U1–U10, R1–R6,
> arxetiplar, profil sxemasi, status sikli, o'zgartirish protokoli).
> **Registrlar:** [schema/](./schema) — fan turlari, generatorlar, imtihon turlari.
> **Tekshiruv:** `python content/tools/validate_structure.py` (0 xato — majburiy;
> `--strict` faqat `status: active` uchun)

Har bir fan alohida papkada turadi va **o'z profili** bilan yoziladi — matn,
faktlar, bilim grafi va savollar bir-biriga aralashmaydi. Sertifikatlar ham
alohida profil bilan app'dagi `ExamProgram` ga bog'lanadi.

```
content/
  RULES.md                 global qoida (yagona manba)
  <fan>/
    PROFILE.json           fan shartnomasi: fakt turlari, yo'nalishlar, manbalar, sifat
    README.md              inson uchun izoh (nima bor, nima yo'q)
    books/<sinf>_<Nomi>/
      source/              matn (<<<PAGE n>>>) + topics.json
      facts/               strukturali faktlar (kind_files yoki chapter_files)
      knowledge/           entities/relations/seeds/quiz_items + stats.json
      structure/
        structure.json     U10 manifest: arxetip, qamrov, chunk statistikasi
        chunks.jsonl       AI uchun bo'laklar (sahifa + manba oralig'i + fakt teglari)
    knowledge/             fan darajasidagi birlashma
      structure/index.json fan bo'yicha barcha kitoblar qamrovi va chunk soni
    banks/                 siqilgan savol banklari + manifest.json
    reference/             ma'lumotnoma (masalan, periodic_table.json)
  certificates/<kod>.json  milliy sertifikat / attestatsiya / SAT / IELTS / TOEFL / CEFR
  schema/                  registrlar: archetypes.json, generators.json, certificate_kinds.json
  library/books.json       PDF inventari: fan/sinf/nashr yili/nashr raqami/sahifa (PDF'siz)
  library/text_quality.json  har PDF ning matn sifati (belgi/bet, glif kodlari, OCR holati)
  tools/                   pdf_to_text, extract_*_facts, build_knowledge_graph,
                           build_book_structure, book_library, compare_book_editions,
                           sync_content, sync_profiles, sync_readmes, validate_structure
```

## Amaldagi fanlar (31 fan, 219 kitob)

Har fan **oila** (`family` — matndan qanday fakt turlari olinadi) va **arxetip**
(`archetype` — savol qanday yasaladi) bilan yoziladi. Shu sababli "hamma fan kimyo
kabi" bo'lishi shart emas: tarixda voqea/shaxs/qonun, matematikada formula/masala,
texnologiyada asbob/material/xavfsizlik olinadi (RULES.md 3.5).

Jami: **219 kitob**, **172 843 fakt**, **89 611 entity**, **6 875 seed**;
42 kitob OCR kutmoqda (matn qatlami yoki shrift xaritasi yo'q).

| Fan | Oila | Arxetip | Kitob | Tayyor | Bloklangan | Fakt | Entity | Seed | `status` | Katalog |
|---|---|---|---|---|---|---|---|---|---|---|
| `informatika` | `problem` | `problem_solving` | 7 | 6 | 1 | 6 711 | 3 236 | 165 | `questions` | ha |
| `matematika` | `problem` | `problem_solving` | 17 | 12 | 5 | 25 198 | 4 486 | 496 | `questions` | ha |
| `fransuz-tili` | `language` | `skill_language` | 15 | 8 | 7 | 10 721 | 8 410 | 0 | `graph` | — |
| `ingliz-tili` | `language` | `skill_language` | 16 | 9 | 7 | 31 253 | 23 076 | 0 | `graph` | ha |
| `nemis-tili` | `language` | `skill_language` | 14 | 10 | 4 | 15 513 | 12 056 | 0 | `graph` | — |
| `ona-tili` | `language` | `skill_language` | 21 | 15 | 3 | 5 605 | 6 193 | 704 | `questions` | ha |
| `ozbek-tili` | `language` | `skill_language` | 4 | 3 | 1 | 5 238 | 4 398 | 0 | `graph` | — |
| `rus-tili` | `language` | `skill_language` | 10 | 10 | 0 | 11 661 | 10 430 | 9 | `questions` | ha |
| `astronomiya` | `science` | `fact_extraction` | 1 | 1 | 0 | 952 | 230 | 104 | `questions` | — |
| `biologiya` | `science` | `fact_extraction` | 7 | 7 | 0 | 3 135 | 2 062 | 1 082 | `questions` | ha |
| `fizika` | `science` | `fact_extraction` | 7 | 7 | 0 | 3 540 | 2 166 | 609 | `questions` | ha |
| `geografiya` | `science` | `data_interpretation` | 6 | 6 | 0 | 3 771 | 3 807 | 1 805 | `questions` | ha |
| `kimyo` | `science` | `fact_extraction` | 5 | 5 | 0 | 4 532 | 3 422 | 785 | `questions` | ha |
| `tabiatshunoslik` | `science` | `fact_extraction` | 4 | 4 | 0 | 1 142 | 173 | 58 | `questions` | — |
| `tabiiy-fanlar` | `science` | `fact_extraction` | 1 | 1 | 0 | 532 | 117 | 40 | `questions` | — |
| `adabiyot` | `humanities` | `fact_extraction` | 10 | 2 | 0 | 3 069 | 3 290 | 474 | `questions` | ha |
| `dunyo-dinlari-tarixi` | `humanities` | `fact_extraction` | 2 | 2 | 0 | 1 203 | 105 | 5 | `questions` | — |
| `huquq` | `humanities` | `fact_extraction` | 4 | 4 | 0 | 4 397 | 160 | 68 | `questions` | — |
| `manaviyat-asoslari` | `humanities` | `fact_extraction` | 2 | 2 | 0 | 1 076 | 60 | 16 | `questions` | — |
| `milliy-istiqlol-goyasi` | `humanities` | `fact_extraction` | 3 | 3 | 0 | 1 202 | 97 | 12 | `questions` | — |
| `odobnoma` | `humanities` | `fact_extraction` | 4 | 3 | 1 | 655 | 57 | 8 | `questions` | — |
| `tarbiya` | `humanities` | `fact_extraction` | 7 | 5 | 1 | 2 329 | 92 | 0 | `graph` | — |
| `tarix` | `humanities` | `fact_extraction` | 11 | 0 | 0 | 8 934 | — | — | `questions` | ha |
| `vatan-tuygusi` | `humanities` | `fact_extraction` | 2 | 2 | 0 | 980 | 55 | 12 | `questions` | — |
| `chaqiruv-tayyorgarligi` | `arts` | `fact_extraction` | 3 | 3 | 0 | 1 410 | 270 | 86 | `questions` | — |
| `chizmachilik` | `arts` | `fact_extraction` | 2 | 1 | 1 | 818 | 49 | 38 | `questions` | — |
| `jismoniy-tarbiya` | `arts` | `fact_extraction` | 8 | 7 | 1 | 5 106 | 276 | 39 | `questions` | — |
| `musiqa` | `arts` | `fact_extraction` | 7 | 2 | 5 | 490 | 39 | 2 | `questions` | — |
| `tasviriy-sanat` | `arts` | `fact_extraction` | 7 | 3 | 4 | 1 091 | 120 | 16 | `questions` | — |
| `texnologiya` | `arts` | `fact_extraction` | 9 | 8 | 1 | 7 217 | 490 | 96 | `questions` | — |
| `iqtisod` | `economics` | `fact_extraction` | 3 | 3 | 0 | 3 362 | 189 | 146 | `questions` | — |

- **Katalog** ustuni — fan app katalogida (`application/seeds.py`) bormi. `—` bo'lsa
  `PROFILE.json` da `catalog: false`: struktura va faktlar tayyor, lekin app savol
  generatsiyasini talab qilmaydi.
- **Tayyor** — `training.ready=true`; **Bloklangan** — `training.blocked` (3.8):
  matn qatlami (`no_text_layer`) yoki glif kodlari (`glyph_cipher`).
- `tarix` banklari (`banks/`) alohida yig'iladi, shuning uchun kitob darajasida
  entity/seed ko'rsatilmaydi.
- `status` faqat haqiqiy holatni ko'rsatadi: `active` bo'lish uchun barcha sifat
  qarzlari (gate-ogohlantirishlar) yopilgan bo'lishi shart.

## Kutubxona → `content/` sinxronizatsiyasi

Butun kutubxona bir quvurdan o'tadi (qo'lda kitob qo'shilmaydi):

```bash
# qaysi kitoblar hali quvurda yo'q
python content/tools/sync_content.py --list
# matn → metadata → faktlar → struktura (fan yoki hammasi)
python content/tools/sync_content.py --subject huquq
python content/tools/sync_content.py --all
python content/tools/sync_content.py --all --force
# profillarni diskdagi haqiqiy holatga keltirish (kitoblar, fakt turlari,
# knowledge, yo'nalishlar, generatorlar, struktura, status, catalog)
python content/tools/sync_profiles.py
# README'larni haqiqiy raqamlardan qayta yozish
python content/tools/sync_readmes.py --all
# matn qatlami yo'q (skan) kitoblarni OCR qilib quvurga qaytarish
python content/tools/ocr_blocked_books.py --list
python content/tools/ocr_blocked_books.py --all --probe 4 --workers 2   # arziydimi?
python content/tools/ocr_blocked_books.py --all --install --dpi 150 --workers 2
# hammasini bir buyruqda yangilash: graf → struktura → profil → README → validator
python content/tools/sync_all.py
```

Batafsil qoidalar: [RULES.md](./RULES.md) 7.2. Bitta nashrning yangi varianti
kelganda eski nashr ustiga yozilmaydi (`...-<yil>-<N>nashr` papkasi) va
`compare_book_editions.py` bilan farqi ko'rsatiladi.

## Sertifikatlar

| Oila | Turlar | Profillar |
|---|---|---|
| `national` (milliy) | `national_certificate`, `attestation` | tarix (2), matematika (1) |
| `international` (xalqaro) | `sat`, `ielts`, `toefl`, `cefr` | 4 ta reja profili |

Yangi imtihon (DTM, olimpiada, Duolingo, GRE…) **registrga** yozuv qo'shib
ochiladi — [schema/README.md](./schema/README.md).

## Profil bilan ishlash

```bash
# shartnomani tekshirish (xato bo'lsa exit code 1)
python content/tools/validate_structure.py
python content/tools/validate_structure.py --strict --subject kimyo

# katalog ↔ kontent qamrovi (qaysi fanga profil yo'q)
python content/tools/validate_structure.py --coverage

# yangi fan skeleti (arxetip bilan) — mavjud fayllarga tegmaydi
python content/tools/validate_structure.py --new-subject informatika --archetype problem_solving --name "Informatika"
python content/tools/validate_structure.py --new-subject yangi-fan --archetype skill_language

# yangi imtihon skeleti (tur registrda bo'lishi kerak)
python content/tools/validate_structure.py --new-certificate dtm --family national --kind national_certificate --subject tarix

# mavjud papkadan profilni qayta tiklash
python content/tools/validate_structure.py --subject informatika --write-profiles
```

Yangi fan qo'shish tartibi — [RULES.md](./RULES.md) 5-bo'lim; yangi sertifikat
yoki yo'nalish — 6-bo'lim. PDF kelganda avval arxetip va profil yangilanadi (7-bo'lim).

## Kitob struktura (U10) — AI uchun

Har bir kitob **maksimal** data strukturaga bo'linadi va shu format AI training,
deep thinking va internet-research uchun ishlatiladi:

```bash
# har kitob: structure/structure.json + structure/chunks.jsonl, fan indeksi
python content/tools/build_book_structure.py --subject geografiya

# matnni takrorlamaslik uchun (app source faylidan char_start..char_end bilan kesadi)
python content/tools/build_book_structure.py --subject kimyo --no-text
```

- `structure.json` — arxetip, qatlamlar, `page_coverage`, `text_page_coverage`,
  `fact_kind_coverage`, `training.ready`; qamrov `min_page_coverage`/`min_fact_kinds`
  dan past bo'lsa validator sifat qarzi yozadi (gate), `status: active` da xatoga
  aylanadi. `knowledge` qatlami bo'sh bo'lsa ham kitob `ready` bo'lishi mumkin —
  G4 (bilim grafi) alohida darvoza.
- **Rasmli kitob:** `page_coverage` butun kitobga nisbatan hisoblanadi, shuning uchun
  matni kam kitob (boshlang'ich sinf, san'at, musiqa) past ko'rsatkich beradi.
  `text_page_coverage` esa faqat **matni bor** sahifalarni hisobga oladi — qamrov
  `max(page_coverage, text_page_coverage)` bo'yicha baholanadi. Suv belgisi/URL
  qatorlari matn sahifasi hisoblanmaydi.
- **Bloklangan kitob:** matn qatlami yaroqsiz bo'lsa (o'qiladigan sahifa 3 tadan yoki
  5% dan kam → `no_text_layer`; boshqaruv belgilari 2% dan ko'p → `glyph_cipher`)
  `training.blocked` yoziladi, `ready=false` bo'ladi va validator U10 talab qilmaydi —
  kitob `ocr_pdf_book.py` dan keyin qayta yig'iladi (RULES.md G1, 7.2).
- `chunks.jsonl` — har bo'lak `title`, `chapter`, `page_start..page_end`,
  `char_start..char_end`, `facts`, `keywords` va `text` bilan; `id` deterministik.
- `structure/index.json` — fan bo'yicha yagona kirish nuqtasi
  (`subject → books → chunks`), kitob qamrovi va chunk soni.
- Birlik registrdan: [schema/book_structure.json](./schema/book_structure.json)
  (arxetip → `section` yoki `page_band`, chegaralar).

## PDF → matn

PDF berilganda matn ajratib olinadi va fan papkasiga **faqat matn** saqlanadi:

```bash
# fan va kitob papkasi avtomatik yaratiladi: content/<fan>/books/<kitob>/source/
python content/tools/pdf_to_text.py --pdf D:\kitoblar\kimyo-9.pdf --subject kimyo
# -> content/kimyo/books/kimyo-9/source/kimyo-9.txt

# yoki Django buyrug'i bilan
python manage.py pdf_to_text D:\kitoblar\kimyo-9.pdf --subject kimyo --book 9-sinf_Kimyo

# aniq manzil kerak bo'lsa
python content/tools/pdf_to_text.py --pdf book.pdf --out content/informatika/books/10-sinf_Informatika/source/Informatika.txt
```

Qoidalar:

- `--subject` berilmasa va `--out` ham berilmasa — matn ekranga chiqadi.
- Natija `<<<PAGE n>>>` belgilari bilan yoziladi: keyingi qadam
  `content/tools/extract_mavzu_book.py` (mavzularga bo'lish).
- Kimyo/fizika formulalari uchun `--engine pymupdf` (indekslar saqlanadi).
- Agregator sayt suv belgisi matn sifatida bosilgan bo'lsa `--drop-watermark`
  (RULES.md R6) — aks holda so'zlar `i//qtisodiyotining` kabi buziladi.
- Skan (matn qatlamisiz) PDF uchun `content/tools/ocr_pdf_book.py` ishlatiladi —
  `pdf_to_text` bunday sahifalar sonini ogohlantirib ko'rsatadi. Butun kitobni OCR
  qilib quvurga qaytarish uchun `content/tools/ocr_blocked_books.py --all --install`
  (RULES.md 7.2).
- Matnning >2% i boshqaruv belgisi bo'lsa (PDF shriftida ToUnicode xaritasi yo'q,
  glif kodlari) — `extract_structural_facts.py` ishlashdan bosh tortadi; avval
  `ocr_pdf_book.py` (RULES.md G1). Bunday kitob `structure.json` da
  `training.blocked=glyph_cipher` bilan belgilanadi.
- **PDF faylning o'zi `content/` ichiga ko'chirilmaydi** — repoda faqat matn saqlanadi (U6).

## Kutubxona inventari (nashr yili)

PDF'lar tashqarida turadi, lekin ularning nashr metama'lumoti repoda yig'iladi:

```bash
# barcha PDF: fan/sinf/yil/nashr/sahifa -> content/library/books.json
python content/tools/book_library.py --root "C:/Users/Azamat/Desktop/Darsliklar"
# skanerlangan sarlavha sahifasini OCR qilib yilni aniqlash
python content/tools/book_library.py --root "C:/Users/Azamat/Desktop/Darsliklar" --ocr-missing
# kitoblar ro'yxati: yil / nashr / ishonch darajasi
python content/tools/book_library.py --list
python content/tools/book_library.py --list --subject matematika
# kontentdagi kitoblarga yilni bog'lash: source/metadata.json
python content/tools/book_library.py --write-content-meta
```

Yangi nashr kelganda avvalgi nashr(lar) bilan taqqoslash:

```bash
python content/tools/compare_book_editions.py --subject matematika --grade 5
python content/tools/compare_book_editions.py --subject tarix --grade 8 --all-previous
python content/tools/compare_book_editions.py --old eski.pdf --new yangi.pdf --out farq.json
```

Hisobot: nashr yili/raqami, bet va belgi farqi, bo'limlar diffi, matn o'xshashligi,
ikkala kitob tayyor bo'lsa fakt/knowledge sonlari. Batafsil: [RULES.md](./RULES.md) 7.1.
