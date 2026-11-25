# Ona tili — matn, faktlar va bilim grafi

7 ta darslik (5–11-sinf) matnga aylantirilgan, faktlar ajratilgan va bilim grafi
qurilgan. Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

```
content/ona-tili/
  books/<kitob>/
    source/Ona_tili.txt        matn (<<<PAGE n>>>)
    facts/<kind>.json          {book, kind, count, items[]}
    knowledge/                 entities/relations/seeds/quiz_items + stats
  knowledge/                   fan darajasidagi birlashma
```

`source_requirements.topics: false` — matn mavzularga bo'linmagan; mavzular
`facts/section.json` dan quriladi (`topics_from_facts`).

## Arxetip va chetlashish

`skill_language` standarti — `spec` manba (CEFR deskriptori, sillabus). Bu fanda
**darsliklar mavjud**, shuning uchun profil `evidence_policy: textbook` va
`deviations` da sabab yozilgan: har bir fakt va savol sahifadan olingan iqtibos
bilan tasdiqlanadi (R1). Savollar `seed_templates` orqali quriladi;
`passage_comprehension` / `skill_task` hozircha ishlatilmaydi (sababi profilda).

## Matn tayyorlash (PDF → matn)

Ushbu kitoblarda ikki PDF artefakti bor va ular `pdf_to_text.py` da tuzatiladi:

- `--drop-watermark` — diagonal `testmakon.uz` suv belgisi so'z ichiga tushadi.
- `--repair-glyphs` — false-bold sarlavhalar ikki marta chiziladi
  (`2200--mmaasshhqq` → `20-mashq`) va `fi`/`fl` ligaturalari ichida soxta
  bo'shliq qoladi (`grafi ka` → `grafika`).

6–9-sinf kitoblarida shrift ToUnicode jadvali buzuq: `qo‘shimñhalari`,
`gaðlar`, `NISBAÒI`, `tång` kabi matn chiqadi. Ekstraktor buni yuklashda
tuzatadi (`FONT_FIXES`): `ñ→c`, `ð→p`, `Ò→T`, `Õ→X`, `å→e`, `à→a`, `î→o`,
`ê→k`, `À→A`. 11-sinfda urg'u belgilari (`diréktor`) olib tashlanadi.

## Fakt turlari (7, jami 3 711)

| Tur | Maydonlar | Jami |
|---|---|---|
| `rule` | `statement`, `box` (`BILIB OLING` / `ESDA SAQLANG` / bo'sh) | 1 022 |
| `exercise` | `number`, `task` (`N-mashq`) | 694 |
| `task` | `number`, `task` (`N-topshiriq`) | 665 |
| `question` | `number`, `question` (savol va topshiriqlar) | 624 |
| `section` | `title`, `number`, `marker` (`dars`/`mavzu`/`caps`) | 412 |
| `definition` | `term`, `definition` | 200 |
| `example` | `marker`, `text` (`Namuna:` / `Misol:`) | 94 |

Sifat filtrlari: ta'rif faqat tilshunoslik markeri (`so'z`, `gap`, `tovush`,
`qo'shimcha`, `uslub`, …) bor va kitobda kamida ikki marta uchraydigan atama
uchun yoziladi; mashq/savol matni ta'rif deb olinmaydi; sarlavhalar
`MUNDARIJA`/nashriyot qatorlaridan tozalanadi; qayta chizilgan (running header)
sarlavhalar tashlab yuboriladi.

## Bilim grafi

| Ko'rsatkich | Qiymat |
|---|---|
| Obyektlar | 4 056 |
| Bog'lanishlar | 4 896 (`in_topic`, `explains`, `defined_in`) |
| Seedlar | 614 (`rule_topic` 262, `term_definition` 176, `definition_term` 176) |

Kitoblar bo'yicha:

| Kitob | Sahifa | Fakt | Mavzu | Obyekt | Seed |
|---|---|---|---|---|---|
| 5-sinf | 192 | 460 | 67 | 522 | 113 |
| 6-sinf | 208 | 965 | 82 | 1 042 | 140 |
| 7-sinf | 160 | 517 | 49 | 563 | 90 |
| 8-sinf | 144 | 716 | 93 | 790 | 119 |
| 9-sinf | 130 | 504 | 46 | 539 | 104 |
| 10-sinf | 96 | 280 | 42 | 308 | 28 |
| 11-sinf (2-qism) | 96 | 269 | 33 | 292 | 20 |

## Yo'nalishlar (5)

`TERM` (ta'riflar), `RULE` (qoidalar), `TOPIC` (mavzular), `PRACTICE`
(mashq/topshiriq/savollar), `EXAMPLE` (namunalar) — har biri profilda
`source_kinds` bilan bog'langan.

## Cheklovlar

- 10–11-sinf kitoblari uslub va nutq madaniyatiga bag'ishlangan: ta'riflar kam
  (10-sinfda 12 ta, 11-sinfda 4 ta), shuning uchun seedlar asosan `rule_topic`.
- `question`, `exercise`, `task`, `example` inventar turlari
  (`questionable: false`) — ulardan 4 variantli savol qurilmaydi; ular mashq
  banki uchun saqlanadi.
- Ba'zi `section` sarlavhalari ustun/sahifa chegarasida bo'linadi
  (`GAP BO'LAKLARI BO'YICHA`); ular mavzu sifatida qoladi.
- `rule` ko'p (6-sinfda 508) — bu `BILIB OLING` qutilaridagi har bir jumla;
  `rule_topic` savoli har sahifada bittadan olinadi.

## Buyruqlar

```bash
python content/tools/pdf_to_text.py --pdf <pdf> --subject ona-tili --book <kitob> \
  --drop-watermark --repair-glyphs
python content/tools/extract_ona_tili_facts.py --book 9-sinf-ona-tili
python content/tools/build_knowledge_graph.py --subject ona-tili
python content/tools/validate_structure.py --subject ona-tili
```
