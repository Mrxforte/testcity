# Fizika — matn va strukturali ma’lumot

6 ta darslik (6–11-sinf) PDF’dan matnga aylantirilgan va strukturali
ma’lumotga bo‘lingan. PDF nusxalari repoda saqlanmaydi.

```
content/fizika/books/<kitob>/
  source/
    Fizika.raw.txt     xom matn (matn qatlami bor kitoblar)
    Fizika.ocr.txt     OCR natijasi (skan kitoblar: 8, 9-sinf)
    Fizika.clean.txt   OCR tozalangani
    Fizika.txt         tozalangan matn (<<<PAGE n>>> belgilari bilan)
    topics.json        mavzular: {number, title, book_page, chapter, text}
  facts/               yassi faktlar (20 tur, quyida)
    index.json         har bir turdagi yozuvlar soni
    definition.json, formula.json, law.json, ...
  knowledge/           BILIM GRAFI (faktlardan quriladi)
    entities.jsonl     obyektlar: kattalik, ta’rif, qonun, olim, asbob, birlik, ...
    relations.jsonl    tipli bog‘lanishlar (formula→kattalik, qonun→olim, ...)
    seeds.jsonl        tayyor 4 variantli savollar (javobi va izohi bilan)
    quiz_items.jsonl   kitobning o‘z savol/masala/topshiriqlari
    stats.json         qamrov raqamlari

content/fizika/knowledge/   barcha kitoblar birlashtirilgani (subject-level)
```

## Bilim grafi (knowledge graph)

Yassi faktlar «ro‘yxat», graf esa **bog‘langan ma’lumot**: test generatori
matn qidirmaydi, obyektni va uning bog‘lanishlarini oladi.

```
node:   {id, kind, name, book, grade, quality, page, topic, topic_title,
         chapter, evidence[], data{}, mentions}
edge:   {type, from, to, book, symbol?}
```

Mavjud turlar va bog‘lanishlar (6 kitob, 2026-11):

| Ko‘rsatkich | Qiymat |
|---|---|
| Obyektlar (`entities`) | 1 907 |
| Shu jumladan: `term` 566, `formula` 421, `topic` 231, `law` 163, `quantity` 163, `constant` 79, `application` 73, `scientist` 70, `phenomenon` 60, `unit` 51, `device` 26, `concept` 4 | |
| Bog‘lanishlar (`relations`) | 2 609 |
| `in_topic` 1 554, `formula_quantity` 912, `law_scientist` 64, `quantity_unit` 27, `term_phenomenon` 20, `application_of` 18, `device_measures` 14 | |
| Kontekst qamrovi | mavzu 88%, bob 70% |
| Tayyor savollar (`seeds`) | 752 |

### Bog‘lanish turlari

| `type` | Ma’nosi | Nimaga ishlatiladi |
|---|---|---|
| `in_topic` | obyekt → mavzu/bob | savol konteksti, «shu mavzudan» tanlash |
| `formula_quantity` | formula → kattalik (belgi orqali) | «qaysi formula tezlikni beradi», hisoblash |
| `quantity_unit` | kattalik → birlik | «X qanday birlikda o‘lchanadi» |
| `law_scientist` | qonun → olim | «kim kashf qilgan» |
| `device_measures` | asbob → kattalik | «qaysi asbob tok kuchini o‘lchaydi» |
| `term_phenomenon` | ta’rif → hodisa | ta’rif ↔ hodisa moslashtirish |
| `application_of` | qo‘llanish → asbob/hodisa | amaliy misol savollari |

### Tayyor savollar (`seeds.jsonl`)

Har bir yozuv — 4 variantli tayyor savol; generator uni to‘g‘ridan-to‘g‘ri
render qiladi yoki namuna sifatida ishlatadi:

| `template` | Savol shakli | Jami |
|---|---|---|
| `term_definition` | «X nima?» → 4 ta ta’rif | 399 |
| `book_mcq` | kitobning o‘z test savoli (variantlari bilan) | 153 |
| `quantity_unit` | «X qanday birlikda o‘lchanadi?» | 119 |
| `law_scientist` | «X kimning nomi bilan bog‘liq?» | 53 |
| `constant_value` | «g doimiysining qiymati?» | 28 |

Maydonlar: `question`, `options[4]`, `answer`, `answer_index`, `explanation`,
`evidence`, `page`, `topic`, `chapter`, `book`, `grade`, `quality` (text|ocr),
`difficulty`.

### Sonlarni normallashtirish

`constant` obyektlarida `raw_value` («6,022·10²³») bilan birga
`value` (float) va `unit` ma’lum bo‘lsa `si_value`/`si_unit` saqlanadi
(`km→m`, `km/soat→m/s`, `g→kg`, `cm³→m³`, ...). Shu tufayli sonli savollarni
hisoblab generatsiya qilish mumkin.

### Ishga tushirish

```bash
python content/tools/extract_physics_facts.py --book 10-sinf_Fizika   # yassi faktlar
python content/tools/build_knowledge_graph.py                          # graf + seeds (barcha kitoblar)
```


## Strukturali ma’lumot turlari (20 xil)

Har bir yozuvda `page` (sahifa), `evidence` (darslikdan aynan iqtibos) va
turning o‘z maydonlari bor — shu sababli savol izohi va javob tasdig‘i
kitobga tayanadi.

| Tur | Maydonlar | Nimaga asos bo‘ladi (test generatori) |
|---|---|---|
| `definition` | `term`, `definition` | «X nima?», ta’rif → tushuncha, to‘g‘ri/noto‘g‘ri |
| `quantity` | `name`, `description`, `unit` | «qaysi kattalik … bilan o‘lchanadi», kattalik ↔ birlik |
| `formula` | `lhs`, `rhs`, `expression` | «qaysi formula …», formula tanlash, sonli hisoblash |
| `constant` | `symbol`, `value`, `unit` | «g ning qiymati?», birlik va kattalikni bog‘lash |
| `unit` | `name`, `symbol`, `equivalence` | «1 J = ?», birliklarni moslashtirish |
| `law` | `name`, `statement` | qonun nomi ↔ ta’rif, «qaysi qonun», muallif |
| `scientist` | `name`, `statement` | «qaysi olim … kashf qilgan», hissa → olim |
| `device` | `name`, `usage` | «qanday asbob … o‘lchaydi», asbob ↔ vazifa |
| `phenomenon` | `name`, `description` | hodisa ta’rifi, «bu qanday hodisa» |
| `classification` | `concept`, `items` | «turlari», «qaysi biri ortiqcha» |
| `figure` | `number`, `caption` | «N-rasmda nima tasvirlangan» (captionsiz rasmlar ham bor) |
| `table` | `number`, `caption` | «N-jadvalda …» |
| `lab_work` | `title` | «laboratoriya ishida nima aniqlanadi» |
| `problem` | `number`, `statement`, `answer` | hisoblash masalalari («javob» bilan) |
| `mcq` | `number`, `question`, `options[4]` | darslikning o‘z bob testlari (4 variantli, tayyor savollar) |
| `task` | `task` | «Amaliy topshiriq» — amaliy mashqlar |
| `experiment` | `description` | «tajriba o‘tkazish …» — kuzatish/tajriba izohi |
| `history` | `year`, `statement` | «qaysi yilda …», kashfiyotlar xronologiyasi |
| `application` | `statement` | «qayerda qo‘llaniladi» — texnika/amaliyot |
| `relationship` | `law`, `formula` | qonun ↔ formula bog‘lanishi (sahifada bitta formula bo‘lsa) |

Qo‘shimcha kombinatsiyalar shu turlardan yig‘iladi: moslashtirish
(ta’rif ↔ tushuncha, formula ↔ kattalik, birlik ↔ kattalik, olim ↔ hissa),
«to‘g‘ri/noto‘g‘ri» bayonlar, qiyoslash, `mcq` dan tayyor testlar.

## Ishga tushirish

```bash
# matn ajratib olish (PDF → <<<PAGE n>>>)
python content/tools/pdf_to_text.py --pdf <pdf> --subject fizika --book 10-sinf_Fizika
# skan PDF uchun
python content/tools/ocr_pdf_book.py --pdf <pdf> --out content/fizika/books/<kitob>/source/Fizika.ocr.txt --dpi 150
python content/tools/clean_ocr.py --in .../Fizika.ocr.txt --out .../Fizika.clean.txt

# mavzularga bo‘lish
python content/tools/extract_mavzu_book.py --in .../Fizika.clean.txt --out-dir .../source --name Fizika

# strukturali ma’lumot
python content/tools/extract_physics_facts.py --book 10-sinf_Fizika
```

## Cheklovlar

- **8/9-sinf — skan (OCR).** Matnda xatolar bor (`elektr` → `clcktr`, `§` → `$`),
  shuning uchun bu kitoblarning `problem` javoblari va `constant` qiymatlari
  ishonchsizroq. Test yozishdan oldin shu ikki kitob yozuvlarini filtrlab olish
  tavsiya etiladi.
- **Formulalar.** Ba’ru PDF’larda matematik belgilar (⌐, indekslar) matn
  qatlamida yo‘q — shunday qatorlar tashlab yuboriladi. Qolgan `formula`
  yozuvlari toza ASCII/yunon belgilaridan iborat.
- **Sarlavhalar.** TOC to‘liq o‘qilmagan kitoblarda mavzu nomi `N-mavzu`
  ko‘rinishida qoladi; `source/titles.json` bilan qo‘lda to‘ldirish mumkin.
- `figure` yozuvlarining bir qismida caption yo‘q (rasm ostidagi matn PDF’da
  alohida blok bo‘lmagan).
