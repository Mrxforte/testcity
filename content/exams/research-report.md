# Imtihon tadqiqoti — manbalar matritsasi va savol naqshlari

> Bu fayl `python content/tools/build_exam_report.py` bilan **avtomatik** yig'iladi.
> Manbalar: `content/exams/sources.json`, naqshlar: `content/exams/patterns.json`.
> Har qanday o'zgarish avval JSON'ga, keyin shu hisobotga tushadi.

- Hisobot sanasi: 2026-11-28
- Tekshirilgan manbalar: **25**
- Registrdagi naqshlar: **18** (rasmiy spetsifikatsiya: 16, uchinchi tomon asosida: 2)


## 1. Manbalar matritsasi (imtihon profili bo'yicha)

| Imtihon | Versiya | Rasmiy manba | Mustaqil manba 1 | Mustaqil manba 2 | Naqshlar | Rasmiy / xulosa | Konflikt | Ishonch |
|---|---|---|---|---|---|---|---|---|
| Cambridge B2 First | B2 First | https://www.cambridgeenglish.org/exams-and-tests/qualifications/first/format/ | — | — | 2 | 2 / 0 | — | high |
| DALF C1 | DALF C1 | https://www.france-education-international.fr/article/dalf-c1?langue=fr | — | — | 1 | 1 / 0 | — | high |
| DELF B2 | DELF tout public B2 | https://www.france-education-international.fr/index%2ephp/diplome/delf-tout-public/niveau-b2 | https://www.godalf.com/article/candidate-guide-delf-b2/MTE=?lang=fr | — | 1 | 1 / 0 | — | high |
| DTM | 2025/2026 | https://uzbmb.uz/upload/file/pdf/qabul2026/Baholash%20mezoni.pdf | https://testportal.uz/blog/abituriyent-dtm-test-2026-tuzilishi | https://infoedu.uz/maksimal-ball-bu-yil-ham-189-0-boladi | 3 | 3 / 0 | — | high |
| Goethe B1 | Goethe-Zertifikat B1 | https://www.goethe.de/ins/de/en/prf/gzb1.cfm | https://www.beyondgerman.com/goethe-b1-pruefung | — | 2 | 2 / 0 | — | high |
| IELTS | Academic/General 2025-2026 | https://www.cambridgeenglish.org/exams-and-tests/ielts/test-format/ | — | — | 3 | 3 / 0 | — | high |
| Maktab CHSB | 2025/2026 | — | — | — | 1 | 0 / 1 | Rasmiy mezon (savollar soni, ball) bu manbada ko'rsatilmagan | low |
| Milliy sertifikat | 2026 | https://gov.uz/oz/uzbmb/sections/view/49531 | https://5ball.uz/milliy-sertifikat-savollari/ | https://milliyimtihon.uz/milliy-sertifikat | 1 | 0 / 1 | 5ball.uz 45 topshiriq va 100 xom ball deydi — raqamlar mos kelmaydi; Fan bo'yicha savollar soni va ballar jadvali bu sahifada ko'rinmadi; milliyimtihon.uz: 35 test + 5–10 yozma, 75 ball — 45 va 100 bilan zid | low |
| SAT | Digital SAT | https://satsuite.collegeboard.org/sat/whats-on-the-test/structure | https://www.khanacademy.org/digital-sat | — | 2 | 2 / 0 | Hamkorlik tufayli mustaqil manba sifatida cheklangan | high |
| TOEFL iBT | 2025+ | https://www.ets.org/toefl/test-takers/ibt/about/content.html | — | — | 2 | 2 / 0 | Bir nashriyotning ikki sahifasida eski va 2025+ topshiriq to'plami aralash keltirilgan | medium |
## 2. Savol naqshlari (QuestionPatternRegistry)

| ID | Imtihon | Fan | Sinf/daraja | Kompetensiya | Fikrlash strategiyasi | Tasdiqlash | Manbalar | Turi |
|---|---|---|---|---|---|---|---|---|
| `dtm-asosiy-fan-30x31` | DTM | matematika | 9/10/11 | profil-fani.chuqur | multi_step_symbolic | sympy bilan qayta yechish + o'lchov birligi tekshiruvi | https://uzbmb.uz/upload/file/pdf/qabul2026/Baholash%20mezoni.pdf<br>https://gov.uz/oz/edu/news/view/40457 | official_spec |
| `dtm-majburiy-fan-10x11` | DTM | matematika | 9/10/11 | majburiy-fan.asosiy | single_step_recall | mustaqil qayta hisoblash; faktik savollarda manba iqtibosi | https://uzbmb.uz/upload/file/pdf/qabul2026/Baholash%20mezoni.pdf<br>https://gov.uz/oz/edu/news/view/40457<br>https://testportal.uz/blog/abituriyent-dtm-test-2026-tuzilishi | official_spec |
| `dtm-90-savol-189-ball` | DTM | umumiy | 11 | imtihon-tuzilmasi | time_management | tuzilma testlari (savol soni, ball yig'indisi) uchun avtomatik tekshiruv | https://gov.uz/oz/edu/news/view/40457<br>https://infoedu.uz/maksimal-ball-bu-yil-ham-189-0-boladi<br>https://talabamakon.uz/en/test-tayyorgarlik | official_spec |
| `milliy-sertifikat-yopiq-moslashtirish` | Milliy sertifikat | matematika | 9/10/11 | sertifikat.test-qismi | mixed_closed_open | yopiq qism uchun kalit, ochiq qism uchun qadam-baqadam yechim | https://5ball.uz/milliy-sertifikat-savollari/<br>https://milliyimtihon.uz/milliy-sertifikat<br>https://gov.uz/oz/uzbmb/sections/view/49531 | inferred |
| `sat-math-modul-44` | SAT | matematika | 9/10/11 | math.algebra-advanced | multi_step_symbolic | sympy qayta hisoblash; javob formati (butun/kasr/o'nlik) alohida tekshiriladi | https://satsuite.collegeboard.org/sat/whats-on-the-test/structure<br>https://international.collegeboard.org/toolkit/sat-policy/understanding-sat/format-digital-content-scoring<br>https://www.khanacademy.org/digital-sat | official_spec |
| `sat-reading-writing-passage-54` | SAT | ona-tili | 9/10/11 | reading.information-ideas | evidence_based_reading | javob matndagi aniq jumla bilan asoslanishi (evidence span) | https://satsuite.collegeboard.org/sat/whats-on-the-test/structure<br>https://international.collegeboard.org/toolkit/sat-policy/understanding-sat/format-digital-content-scoring | official_spec |
| `ielts-listening-40` | IELTS | ingliz-tili | A2, B1, B2, C1 | listening.detail | listen_and_locate | javob kaliti + so'z chegarasi (word limit) tekshiruvi | https://www.cambridgeenglish.org/exams-and-tests/ielts/test-format/<br>https://takeielts.britishcouncil.org/what-is-ielts/how-it-works/test-format<br>https://www.idp.com/indonesia/ielts/prepare-for-ielts/test-format/?lang=en | official_spec |
| `ielts-reading-academic-40` | IELTS | ingliz-tili | B1, B2, C1 | reading.academic | skimming_scanning_inference | javob matn bo'lakchasiga bog'lanadi; T/F/NG uchun uch holatli kalit | https://www.cambridgeenglish.org/exams-and-tests/ielts/test-format/<br>https://takeielts.britishcouncil.org/what-is-ielts/how-it-works/test-format<br>https://www.idp.com/indonesia/ielts/prepare-for-ielts/test-format/?lang=en | official_spec |
| `ielts-writing-task2-250` | IELTS | ingliz-tili | B2, C1 | writing.argument | essay_argumentation | band deskriptorlari bo'yicha rubrika (task response, coherence, lexis, grammar) | https://www.cambridgeenglish.org/exams-and-tests/ielts/test-format/<br>https://takeielts.britishcouncil.org/what-is-ielts/how-it-works/test-format | official_spec |
| `toefl-2025-reading-50` | TOEFL iBT | ingliz-tili | B1, B2, C1 | reading.academic | task_based_reading | kalit + topshiriq turiga xos format tekshiruvi | https://www.ets.org/toefl/test-takers/ibt/about/content.html<br>https://www.in.ets.org/toefl/institutions/ibt/about/content-structure.html | official_spec |
| `toefl-2025-writing-discussion` | TOEFL iBT | ingliz-tili | B2, C1 | writing.academic-discussion | opinion_with_support | rubrika + topshiriq talabi (so'z soni, fikr asosi) | https://www.ets.org/toefl/test-takers/ibt/about/content.html<br>https://www.in.ets.org/toefl/institutions/ibt/about/content-structure.html | official_spec |
| `cambridge-b2-rue-52` | Cambridge B2 First | ingliz-tili | B2 | use-of-english.grammar-lexis | gap_fill_transformation | kalit + transformatsiya topshirig'ida majburiy so'z tekshiruvi | https://www.cambridgeenglish.org/exams-and-tests/qualifications/first/format/<br>https://pages.cambridgeenglish.org/hubfs/B2%20First%20test%20specification%20and%20mark%20scheme.pdf | official_spec |
| `cambridge-b2-listening-30` | Cambridge B2 First | ingliz-tili | B2 | listening.detail-attitude | listen_for_gist_and_detail | kalit (A/B/C, 8 variantdan 5 tasini tanlash) | https://www.cambridgeenglish.org/exams-and-tests/qualifications/first/format/ | official_spec |
| `goethe-b1-lesen-5teile` | Goethe B1 | nemis-tili | B1 | lesen.detail-meinung | task_based_reading | kalit; har modul 60/100 (Lesen 18/30) | https://www.goethe.de/ins/de/en/prf/gzb1.cfm<br>https://www.goethe.de/pro/relaunch/prf/my/Durchfuehrungsbestimmungen_B1.pdf<br>https://www.beyondgerman.com/goethe-b1-pruefung | official_spec |
| `goethe-b1-sprechen-paar` | Goethe B1 | nemis-tili | B1 | sprechen.interaktion | paired_interaction | baholash mezonlari (ravonlik, aniqlik, vazifani bajarish) | https://www.goethe.de/ins/de/en/prf/gzb1.cfm<br>https://www.goethe.de/pro/relaunch/prf/my/Durchfuehrungsbestimmungen_B1.pdf | official_spec |
| `delf-b2-4-epreuves` | DELF B2 | fransuz-tili | B2 | comprehension-production | integrated_skills | 50/100 o'tish, har épreuve'dan kamida 5/25 (eliminatsiya qoidasi) | https://www.france-education-international.fr/index%2ephp/diplome/delf-tout-public/niveau-b2<br>https://www.godalf.com/article/candidate-guide-delf-b2/MTE=?lang=fr | official_spec |
| `dalf-c1-production-ecrite` | DALF C1 | fransuz-tili | C1 | production-ecrite.synthese | document_synthesis | hajm chegarasi + sintez mezonlari (manbaga sodiqlik, tuzilma) | https://www.france-education-international.fr/article/dalf-c1?langue=fr | official_spec |
| `maktab-chsb-chorak` | Maktab CHSB | umumiy | 5/6/7/8/9/10/11 | chorak-baholash | curriculum_aligned | darslik mavzusi va sahifa daliliga bog'lanish | https://darsuchun.uz/bsb-va-chsb-savollari-va-javoblari/5-11-sinflar-barcha-fandan-2-chorak-chsb-2025-2026/ | inferred |
## 3. Cheklovlar va tasdiqlanmagan qismlar
- Cambridge B2 First: 2 manba (<3) — cheklov sifatida qayd etiladi
- DALF C1: 1 manba (<3) — cheklov sifatida qayd etiladi
- DELF B2: 2 manba (<3) — cheklov sifatida qayd etiladi
- Maktab CHSB: 1 manba (<3) — cheklov sifatida qayd etiladi
- Maktab CHSB: rasmiy manba yo'q — pattern'lar faqat 'inferred' bo'lishi kerak
- TOEFL iBT: 2 manba (<3) — cheklov sifatida qayd etiladi
## 4. Qoidalar (buzilmasligi kerak)

1. **Rasmiy manba ustuvor** — format, ball, savol soni va reglament bo'yicha
   ziddiyat bo'lsa, rasmiy hujjat tanlanadi; uchinchi tomon sayti dalil bo'lmaydi.
2. **Uch manba** — har profil uchun kamida 3 mustaqil manba; kam bo'lsa shu yerda
   cheklov sifatida yoziladi (o'ylab topilgan manba qo'shilmaydi).
3. **Rasmiy vs xulosa** — `official_spec` faqat rasmiy manbaga tayanadi;
   uchinchi tomondan olingan naqsh `inferred` deb belgilanadi.
4. **Mualliflik** — TestCity savollari hech qachon "rasmiy imtihon savoli" deb
   atalmaydi; yopiq/kontent himoyalangan banklar ko'chirilmaydi.
5. **Darslik ustuvor** — maktab mavzusi savollari `content/<fan>` dalillaridan
   quriladi; imtihon tadqiqoti faqat **generatsiya strategiyasini** beradi.
