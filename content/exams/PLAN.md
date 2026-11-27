# Tadqiqot auditi va tasdiqlash rejasi

Holat: **tadqiqot tugadi, bulk generatsiya hali boshlanmagan** (protokol talabi).
Manba: `content/exams/research-report.md` (avtomatik yig'iladi), registr:
`sources.json` (25 manba), `patterns.json` (18 naqsh), kombinatsiyalar:
`content/exams/combinations/matematika.json` (24 kombinatsiya).

## 1. Nima tasdiqlandi (rasmiy manba bilan)

| Imtihon | Tasdiqlangan tuzilma | Manba |
|---|---|---|
| DTM 2025/2026 | 90 savol / 189 ball: 3 majburiy fan × 10 (1.1 ball), 1-asosiy 30 × 3.1, 2-asosiy 30 × 2.1 | `gov.uz/oz/edu/news/view/40457`, `uzbmb.uz/.../Baholash mezoni.pdf` |
| SAT (Digital) | R&W 64 daq / 54 savol, Math 70 daq / 44 savol, jami 134 daq / 98 savol, bo'lim 200–800 | `satsuite.collegeboard.org/.../structure`, `international.collegeboard.org` |
| IELTS | Listening 40 / ~30 daq, Reading 40 / 60 daq (3 bo'lim, 2150–2750 so'z), Writing 2 topshiriq / 60 daq, Speaking 3 qism / 11–14 daq, band 1–9 | `cambridgeenglish.org`, `takeielts.britishcouncil.org`, `idp.com/.../test-format` |
| TOEFL iBT 2025+ | Reading 50 / 30 daq, Listening 47 / 29, Writing 12 / 23, Speaking 11 / 8; jami 0–120 | `ets.org/toefl/.../content.html`, `in.ets.org/.../content-structure.html` |
| Cambridge B2 First | R&UoE 7 qism / 52 savol / 75 daq (40 %), Listening 4 qism / 30 savol, Writing 2 topshiriq / 80 daq, Speaking 4 qism / 14 daq | `cambridgeenglish.org/.../first/format`, test specification PDF |
| Goethe B1 | Lesen 65 daq (30 topshiriq), Hören ~40 daq (30), Schreiben 60 daq, Sprechen ~15 daq (juftlik) | `goethe.de/.../gzb1.cfm`, Durchführungsbestimmungen PDF |
| DELF B2 | 4 épreuve × 25 ball, 50/100 o'tish, har épreuve ≥5/25: CO 30 daq, CE 60 daq, PE 60 daq (250+ so'z), PO 20 daq + 30 daq tayyorlash | `france-education-international.fr/.../delf-tout-public/niveau-b2` |
| DALF C1 | CO 2 mashq / 40 daq, CE 1 / 50 daq, PE 2 / 2 soat 30 daq (220–240 + 250+ so'z), PO 2 qism / 30 daq + 1 soat tayyorlash | `france-education-international.fr/article/dalf-c1` |

## 2. Halol cheklovlar (yashirilmaydi)

1. **Milliy sertifikat** — mustaqil manbalar zid: `milliyimtihon.uz` 35 test + 5–10 yozma
   va 75 ball; `5ball.uz` 45 topshiriq va 100 xom ball (Rasch C=46+). Rasmiy fan
   bo'yicha jadval topilmadi (gov.uz bo'limi faqat gapirish mezonlarini ko'rsatdi).
   → Naqsh `inferred`, ishonch `low`; **bulk generatsiya to'xtatilgan** shu profil uchun.
2. **Maktab CHSB** — faqat hamjamiyat manbasi (`darsuchun.uz`), rasmiy mezon yo'q.
   → TestCity blueprint'i darslikdan quriladi, "rasmiy format" deb da'vo qilinmaydi.
3. **TOEFL** — ikki ETS sahifasida eski va 2025+ topshiriq to'plami aralash;
   mustaqil (nashriyotdan tashqari) manba tasdiqlanmadi → ishonch `medium`.
4. **Cambridge B2 First / DALF C1** — mustaqil ikkinchi manba topilmadi
   (faqat nashriyot hujjatlari). Reports'da shu holat ko'rsatilgan.
5. **IELTS** — uchta ham-egasi tashkilot (Cambridge, British Council, IDP) rasmiy;
   nashriyotdan tashqari uchinchi manba alohida tasdiqlanmadi.
6. `uzbmb.uz` sahifasini to'g'ridan-to'g'ri ochish transport xatosi bilan tugadi;
   raqamlar rasmiy PDF va gov.uz yangiliklari orqali olindi.

## 3. Implementatsiya rejasi (tasdiqlash uchun)

| Bosqich | Ish | Natija |
|---|---|---|
| A (bajarildi) | Registr + hisobot + 24 matematika kombinatsiyasi + validatsiya testlari | `content/exams/*`, 7 test |
| B | DTM blueprint'ini `api` dagi ExamBlueprint/TopicQuestionBlueprint ga bog'lash (30 × 3.1 va 10 × 1.1 og'irliklari) | migratsiya + seed |
| C | Mavjud 6 fan (11 881 savol) uchun imtihon-profili teglari (`generation_config.exam_profiles`) | qayta import |
| D | Matematika bo'yicha 100 000 lik partiyani bosqichma-bosqich yurgizish, darslik dalili bilan | `items.jsonl` + import |
| E | Til fanlari uchun passage/skills generatori (IELTS/TOEFL/Cambridge/Goethe/DELF naqshlari) | yangi `subjects/*` modullar |
| F | Milliy sertifikat va CHSB profillari — rasmiy jadval topilgach qo'shiladi | registr yangilanadi |

Muvaffaqiyat mezoni: har partiya `validate_item` + mustaqil qayta hisoblashdan o'tadi,
dublikat 0, har savolda haqiqiy darslik iqtibosi (`book`, `page`, `quote`) bor.

## 4. Nima qilinmaydi

- TestCity savollari "rasmiy imtihon savoli" deb atalmaydi.
- Yopiq/kontent himoyalangan banklar ko'chirilmaydi; faqat format o'rganiladi.
- Manba topilmagan joyda raqam o'ylab topilmaydi — cheklov shu faylda qayd etiladi.
