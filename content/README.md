# Kontent papkalari (fanlar va sertifikatlar bo'yicha)

> **Qoidalar:** [RULES.md](./RULES.md) — global majburiy shartnoma (U1–U8, R1–R5,
> profil sxemasi, status sikli, o'zgartirish protokoli).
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
    knowledge/             fan darajasidagi birlashma
    banks/                 siqilgan savol banklari + manifest.json
    reference/             ma'lumotnoma (masalan, periodic_table.json)
  certificates/<kod>.json  milliy sertifikat / attestatsiya / SAT / IELTS / TOEFL / CEFR
  tools/                   pdf_to_text, extract_*_facts, build_knowledge_graph, validate_structure
```

## Amaldagi fanlar

| Fan | `facts_layout` | Savol manbasi | `status` |
|---|---|---|---|
| `tarix` | `chapter_files` | `banks/*.ndjson.xz` + `manifest.json` | `active` |
| `kimyo` | `kind_files` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `fizika` | `kind_files` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `biologiya` | `kind_files` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `adabiyot` | `kind_files` | `knowledge/seeds.jsonl` (graf) | `questions` |
| `matematika` | `kind_files` | hali yo'q (reja) | `planned` |

`status` faqat haqiqiy holatni ko'rsatadi: `active` bo'lish uchun barcha sifat
qarzlari (gate-ogohlantirishlar) yopilgan bo'lishi shart.

## Profil bilan ishlash

```bash
# shartnomani tekshirish (xato bo'lsa exit code 1)
python content/tools/validate_structure.py
python content/tools/validate_structure.py --strict --subject kimyo

# yangi fan uchun PROFILE.json skeletini yaratish (mavjud fayllarga tegmaydi)
python content/tools/validate_structure.py --subject informatika --write-profiles
```

Yangi fan qo'shish tartibi — [RULES.md](./RULES.md) 5-bo'lim; yangi sertifikat
yoki yo'nalish — 6-bo'lim. PDF kelganda avval profil yangilanadi (7-bo'lim).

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
- Skan (matn qatlamisiz) PDF uchun `content/tools/ocr_pdf_book.py` ishlatiladi —
  `pdf_to_text` bunday sahifalar sonini ogohlantirib ko'rsatadi.
- **PDF faylning o'zi `content/` ichiga ko'chirilmaydi** — repoda faqat matn saqlanadi (U6).
