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
  tools/                   pdf_to_text, extract_*_facts, build_knowledge_graph, validate_structure
```

## Amaldagi fanlar (app katalogi = 11 fan)

Har fan **arxetip** bilan yoziladi — "hamma fan kimyo kabi" bo'lishi shart emas:
manba siyosati (`textbook` / `spec` / `original`) va generatorlar fanga qarab tanlanadi.

| Fan | Arxetip | Manba | Savol manbasi | `status` |
|---|---|---|---|---|
| `tarix` | `fact_extraction` | `textbook` | `banks/*.ndjson.xz` + `manifest.json` | `active` |
| `kimyo` | `fact_extraction` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `fizika` | `fact_extraction` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `biologiya` | `fact_extraction` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `adabiyot` | `fact_extraction` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `matematika` | `problem_solving` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `informatika` | `problem_solving` | `textbook` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `geografiya` | `data_interpretation` | `textbook` | `knowledge/seeds.jsonl` (graf, `map_table`) | `questions` |
| `ingliz-tili` | `skill_language` | `textbook` | `knowledge/seeds.jsonl` (graf, seed yo'q) | `graph` |
| `rus-tili` | `skill_language` | `textbook` | `knowledge/seeds.jsonl` (graf, `rule_topic`) | `graph` |
| `ona-tili` | `skill_language` | `textbook` | `knowledge/seeds.jsonl` (graf, `seed_templates`) | `questions` |

`status` faqat haqiqiy holatni ko'rsatadi: `active` bo'lish uchun barcha sifat
qarzlari (gate-ogohlantirishlar) yopilgan bo'lishi shart.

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

- `structure.json` — arxetip, qatlamlar, `page_coverage`, `fact_kind_coverage`,
  `training.ready`; qamrov `min_page_coverage`/`min_fact_kinds` dan past bo'lsa
  validator xato beradi. `knowledge` qatlami bo'sh bo'lsa ham kitob `ready` bo'lishi
  mumkin — G4 (bilim grafi) alohida darvoza; glif-kod manbada `training.blocked`
  qo'yiladi va `ready=false` bo'ladi.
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
  `pdf_to_text` bunday sahifalar sonini ogohlantirib ko'rsatadi.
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
