# `content/exams` — imtihon tadqiqoti va savol naqshlari

Bu papka **tadqiqot natijasi**, generatsiya kodi emas. Fayllar:

| Fayl | Nima saqlanadi |
|---|---|
| `sources.json` | Har bir manba: URL, nashriyot, sana, turi (`official`/`independent`/`community`), qaysi imtihonga tegishli, tasdiqlagan da'vo(lar), ishonch darajasi, konfliktlar |
| `patterns.json` | `QuestionPatternRegistry`: savol naqshi (tuzilish, kompetensiya, fikrlash strategiyasi, chalg'ituvchi mantiqi, tekshirish usuli) + manba havolalari |
| `research-report.md` | `python content/tools/build_exam_report.py` bilan yig'iladigan majburiy hisobot (manbalar matritsasi, cheklovlar, qoidalar) |

## Buzilmas qoidalar

1. **Rasmiy manba ustuvor.** Format, savol soni, ball va reglament bo'yicha
   ziddiyat bo'lsa — rasmiy hujjat tanlanadi.
2. **Uch manba.** Har profil uchun kamida 3 mustaqil manba; kam bo'lsa hisobotda
   "cheklov" sifatida chiqadi. **Manba o'ylab topilmaydi.**
3. **Ikki xil naqsh.** `official_spec` — faqat rasmiy manbaga tayanadi;
   uchinchi tomon tayyorgarlik saytidan olingan naqsh `inferred` bo'ladi.
4. **Mualliflik.** TestCity savollari hech qachon "rasmiy imtihon savoli" deb
   atalmaydi; yopiq yoki mualliflik huquqi bilan himoyalangan banklar
   ko'chirilmaydi — faqat **format** o'rganiladi.
5. **Darslik ustuvor.** Maktab mavzusi savollari `content/<fan>` dalillaridan
   quriladi (`Subject → Grade → Book → Chapter → Topic → Page → Evidence`);
   imtihon tadqiqoti faqat generatsiya strategiyasini beradi.

## Yangi manba yoki naqsh qo'shish

1. `sources.json` ga yozuv: `id`, `url` (http/https), `publisher`, `classification`,
   `verified_at` (YYYY-MM-DD), `scope`, `claims`, `confidence` (high/medium/low).
2. `patterns.json` ga naqsh: `id`, `exam`, `subject`, `classification`,
   `sources` (mavjud id'lar), `structure`, `validation`, ixtiyoriy
   `grades`/`levels`, `competency`, `reasoning_strategy`, `distractor_logic`.
3. `python content/tools/build_exam_report.py` — hisobot qayta yig'iladi.
4. `python manage.py test catalog.tests.test_exam_registry` — kontrakt tekshiriladi
   (rasmiy naqsh rasmiy manbasiz qabul qilinmaydi, mavjud bo'lmagan havola rad etiladi).

## Bog'liq joylar

- `content/certificates/*.json` — imtihon profillari (bo'limlar, ball, vaqt).
  Tadqiqot topilmalari shu profillardagi raqamlarni **tasdiqlaydi** yoki tuzatadi.
- `content/schema/certificate_kinds.json` — imtihon oilalari registri.
- `content/tools/ARCHITECTURE.md` §4 — generatsiya arxitekturasi.
