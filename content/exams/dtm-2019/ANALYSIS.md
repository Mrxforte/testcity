# DTM 2019 variantlari — tuzilish tahlili

Manba: **167 PDF**, **5090 savol** (5005 tasi 4 variantli, 5010 tasida to'plam sahifasi ko'rsatilgan).

## Fanlar kesimi

| fan | savol | variant | yo'nalishlar | eng katta mavzular |
|---|---|---|---|---|
| biologiya | 537 | 12 | CALCULATION:364, CONCEPT:151, DIAGRAM:15, MULTI_SELECT:7 | odam:208, boshqa:182, genetika:87 |
| fizika | 510 | 12 | CALCULATION:328, CONCEPT:109, DIAGRAM:62, COMPARISON:8, MULTI_SELECT:3 | elektr:144, mexanika:125, molekulyar:59 |
| fransuz-tili | 480 | 12 | CONCEPT:479, CALCULATION:1 | boshqa:354, reading:110, grammar:15 |
| geografiya | 540 | 13 | CONCEPT:422, CALCULATION:110, DIAGRAM:4, GRAPH:3, COMPARISON:1 | boshqa:313, suv:95, iqlim:47 |
| ingliz-tili | 480 | 12 | CONCEPT:480 | grammar:288, reading:136, boshqa:52 |
| kimyo | 510 | 12 | CALCULATION:421, CONCEPT:85, MULTI_SELECT:4 | boshqa:142, organik:96, eritma:77 |
| matematika | 510 | 11 | CALCULATION:325, CONCEPT:154, DIAGRAM:27, COMPARISON:2, MULTI_SELECT:2 | boshqa:190, algebra:163, geometriya:94 |
| nemis-tili | 511 | 12 | CONCEPT:505, CALCULATION:6 | boshqa:301, reading:205, grammar:5 |
| ona-tili | 520 | 13 | CONCEPT:415, CALCULATION:103, MULTI_SELECT:2 | sintaksis:216, boshqa:132, adabiyot:80 |
| tarix | 492 | 15 | CONCEPT:295, CALCULATION:177, DIAGRAM:14, MULTI_SELECT:6 | boshqa:271, o'rta_asrlar:139, shaxslar:37 |

## Testlar qanday tuzilgan (algoritm asosi)

- **CALCULATION** — qiymat beriladi, formula tanlanadi, javob hisoblanadi. Buni formula oilasi bilan cheksiz variantga aylantirish mumkin.
- **CONCEPT** — ta'rif/qoida bilimi (matn, termin, qonun). Cloze/topic qatlami bilan qoplanadi, lekin savol matni o'zbekcha bo'lishi shart.
- **DIAGRAM / GRAPH** — rasm, sxema yoki grafik talab qiladi; matn shabloni buni to'liq qoplamaydi, rasm generatori kerak.
- **FORMULA_SELECT / MULTI_SELECT / COMPARISON** — formula tanlash, bir nechta to'g'ri javob, taqqoslash; alohida shablon talab qiladi.

## Bizning bank bilan qamrov

| fan | real savollar | bizning algoritmlar | holat |
|---|---|---|---|
| biologiya | 537 | 20 native | qisman |
| fizika | 510 | 29 native + 9 imtihon oilasi | qisman |
| fransuz-tili | 480 | yo'q (faqat topics/matching) | bo'shliq |
| geografiya | 540 | 20 native | qisman |
| ingliz-tili | 480 | yo'q (faqat topics/matching) | bo'shliq |
| kimyo | 510 | 22 native | qisman |
| matematika | 510 | 30 native + 3 ko'p bosqichli | qisman |
| nemis-tili | 511 | yo'q (faqat topics/matching) | bo'shliq |
| ona-tili | 520 | yo'q (faqat topics/matching) | bo'shliq |
| tarix | 492 | yo'q — tarix arxivi tegilmagan | bo'shliq |

## Cheklovlar (halol ro'yxat)

- PDFlarda **javob kaliti chop etilmagan**: `answer = null`. Javoblar o'ylab topilmaydi; kalit alohida manbadan yoki mustaqil yechimdan olinadi.
- `topic` — kalit so'z qoidasi bo'yicha taxmin (`boshqa` ulushi qoladi).
- `direction` — savol matnidagi belgilar bo'yicha taxmin.
- Mualliflik huquqi: DTM materiallaridan foydalanish huquqini foydalanuvchi tekshiradi.
