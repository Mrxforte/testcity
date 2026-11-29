# Exam inbox

Bu papka Telegram'dan yuklangan real test fayllari uchun. `content/exams/_inbox/*`
git'ga tushmaydi (`content/tools/telegram_fetch` orqali yuklanadi).

## 1. Yuklash (bir marta login)

```bat
cd content\tools\telegram_fetch
pip install -r requirements.txt
set TG_API_ID=<my.telegram.org dan>
set TG_API_HASH=<my.telegram.org dan>
python download_channel.py --channel <havola> --output ..\..\exams\_inbox --all-media
```

Yoki `START_WINDOWS.bat` ni ikki marta bosing — u havolani so'raydi, avval
20 postlik ro'yxatni (`--dry-run`) ko'rsatadi, keyin tasdiqlaganingizda yuklaydi.
Havola sifatida `@username`, `t.me/username`, `t.me/s/username`, `t.me/c/<id>`
va `t.me/+taklif` qabul qilinadi.

Telefon raqami va Telegram kodini **faqat o'zingiz** kiritasiz. `telegram_user_session`
fayli akkauntingizga kirish huquqini beradi — uni hech kimga yubormang, git'ga qo'shmang.

## 2. Savollarni ajratish (matnli PDF/DOCX)

```bat
python content\tools\exam_extract.py content\exams\_inbox --recursive
```

Har bir fayl uchun `<nomi>.draft.json` yoziladi: savollar, variantlar,
`subject_guess`, `grade_guess`, `direction_guess`, `needs_review`.

## 3. Spetsifikatsiya (qo'lda tasdiqlangandan keyin)

`draft.json` ni `questions.json` ga aylantirib (javoblar va mavzular to'ldiriladi):

```bat
python content\tools\exam_ingest.py content\exams\<imtihon-papkasi>
```

Natija: `analysis.json` (mavzu/yo'nalish kesimi) va `specs.json` (algoritm talablari,
`implemented_as` bilan).

## Cheklovlar

- Skanerlangan (rasmli) PDF/DOCX da matn qatlami bo'lmaydi — OCR kerak
  (`exam_extract` bunday faylni `text_layer: false` deb belgilaydi, savol o'ylab topmaydi).
- Grafik/sxema savollari (`GRAPH`, `DIAGRAM`) rasm talab qiladi; matn shabloni ularni
  to'liq qoplamaydi.
- Mualliflik huquqi: yuklangan materialdan foydalanish huquqini o'zingiz tekshirasiz.
