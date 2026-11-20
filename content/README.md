# Kontent papkalari (fanlar bo‘yicha)

> **Qoidalar:** [RULES.md](./RULES.md) — savol/test generatsiyasi uchun majburiy
> qoidalar (darslikda uchramagan narsa bo‘yicha savol berilmaydi va h.k.).

Har bir fan alohida papkada turadi, fan ichida esa har bir kitob o‘z papkasida —
matn, faktlar va testlar bir-biriga aralashmaydi.

```
content/
  tarix/
    books/<sinf>-sinf_<Fan_nomi>/{source,facts,generated}
    banks/            (ixtiyoriy) siqilgan savol banklari
    pdfs/             (ixtiyoriy) darslik PDF nusxalari
  fizika/             mavjud fan — bilim grafi: fizika/README.md
  kimyo/              mavjud fan — 21 fakt turi, reaksiya/modda grafi: kimyo/README.md
  kimyo/              yangi fan — xuddi shu tuzilma
  informatika/        yangi fan — xuddi shu tuzilma
  tools/              umumiy skriptlar (pdf_to_text, extract_mavzu_book, ...)
```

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
  `content/tools/extract_mavzu_book.py` (mavzularga bo‘lish).
- Skan (matn qatlamisiz) PDF uchun `content/tools/ocr_pdf_book.py` ishlatiladi —
  `pdf_to_text` bunday sahifalar sonini ogohlantirib ko‘rsatadi.
- **PDF faylning o‘zi `content/` ichiga ko‘chirilmaydi** — repoda faqat matn saqlanadi.
