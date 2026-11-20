# Adabiyot — matn, faktlar va bilim grafi

8 ta darslik (5–11-sinf) matnga aylantirilgan, faktlar ajratilgan va bilim grafi
qurilgan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/adabiyot/
  books/<kitob>/
    source/Adabiyot.txt        matn (<<<PAGE n>>>)
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/                 entities/relations/seeds/quiz_items + stats
  knowledge/                   fan darajasidagi birlashma
  reference/genres.json        janrlar ma'lumotnomasi (R1)
  reference/prosody.json       vazn/bahr/turoq ma'lumotnomasi
```

`source_requirements.topics: false` — matn mavzularga bo'linmagan
(`topics.json` yo'q): mavzular faktlardan (`section`) quriladi.

## Fakt turlari (15, jami 2 050)

| Tur | Maydonlar | Jami |
|---|---|---|
| `exercise` | `number`, `task` (qatorga bo'lingan savol birlashtiriladi) | 516 |
| `history` | `year`, `statement` | 453 |
| `poem` | `lines[]`, `text`, `line_count` | 400 |
| `work` | `title`, `mentions` | 299 |
| `section` | `title` (KATTA HARFLI sarlavha) | 217 |
| `author` | `name`, `born`, `died` | 56 |
| `prosody` | `name`, `statement` | 33 |
| `genre` | `name`, `statement` | 32 |
| `translation` | `statement` | 19 |
| `movement` | `name`, `statement` | 8 |
| `memorize` | `task` | 7 |
| `work_genre` | `title`, `genre` | 4 |
| `definition` | `term`, `definition` | 4 |
| `hero` | `name`, `statement` | 1 |
| `scholar` | `name`, `statement` | 1 |

Sifat filtrlari: she'riy band — ketma-ket ≥3 qator, har biri katta harf bilan
boshlanadi, qo'shtirnoq/raqam yo'q; sarlavhalar va nasriy qatorlar banddan
chiqarib tashlanadi. Asar nomi `“…”`/`«…»` ichidan olinadi va kamida 2 marta
uchrashi shart. Muallif ismi PDF qoldiqlaridan tozalanadi (`Mil ABDULLA
QODIRIY` → `ABDULLA QODIRIY`), kirill-lotin ko'rinishidagi harflar
normallashtiriladi.

## Bilim grafi (fan darajasida)

| Ko'rsatkich | Qiymat |
|---|---|
| Obyektlar | 2 272 |
| Bog'lanishlar | 2 386 (`in_topic` 2 026, `wrote` 175, `authored_poem` 175, `in_movement` 6, `in_genre` 4) |
| Seedlar | 460 (`work_author` 175, `poem_author` 175, `author_born` 56, `genre_definition` 26, `prosody_reference` 24, `work_genre` 4) |
| Reference seedlar | 50 (13 uchragan janr + 13 uchragan nazm atamasi, har biri 2 yo'nalishda) |

`wrote`/`authored_poem` bog'lanishi eng yaqin muallifga quriladi (bir bo'lim
yoki bir sahifa) — shu sababli «asar → muallif» va «misra → ijodkor»
savollarida chalg'ituvchi variantlar bir xil kitobdan olinadi.

## Yo'nalishlar (7)

`AUTHOR`, `WORK`, `GENRE`, `POETRY`, `TERM`, `HISTORY`, `PRACTICE` — har biri
profilda `source_kinds` bilan bog'langan.

## Cheklovlar

- `work` va `definition` yozuvlari sarlavha/ta'rif chegarasida shovqinli
  bo'lishi mumkin — savolga faqat to'liq yozuvlar chiqadi (R4).
- `definition` deyarli bo'sh (4 ta): adabiyot darsliklari atamalarni
  «X deb ataladi» shaklida kam tushuntiradi. Janr/nazm ta'riflari
  reference fayllardan olinadi.
- Janr/vazn savollari reference'ga tayanadi (`source: reference`).
- She'r matni `poem.lines[]` da; qatorlar soni `line_count` bilan solishtiriladi.
- **8-sinf — skan**, hozircha OCR qilinmagan (fakt yo'q).
- Muallif ismlari kitobdagidek (KATTA HARFLAR yoki aralash) saqlanadi —
  faqat ortiqcha bo'laklar tozalanadi.

## Buyruqlar

```bash
python content/tools/extract_literature_facts.py --book 9-sinf-adabiyot
python content/tools/build_knowledge_graph.py --subject adabiyot
python content/tools/validate_structure.py --subject adabiyot
```
