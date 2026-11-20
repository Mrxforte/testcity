# Kontent generatsiyasi qoidalari (majburiy)

Bu fayl — kontent quvuri uchun **qat'iy qoidalar**. Kod shu qoidalarga mos
ishlaydi; qoidani buzadigan o'zgarish kiritilsa, testlar yiqiladi.

## R1. Darslikda uchramagan narsa bo'yicha savol berilmaydi

Savol faqat darslik matnida mavjud bo'lgan faktga tayanishi mumkin
(`evidence` — kitobdan aynan iqtibos, `page` — sahifa raqami).

**Elementlar bo'yicha aniq qoida:** `content/kimyo/reference/periodic_table.json`
118 elementni saqlaydi, lekin **darsliklarda umuman uchramaydigan elementlar
uchun test yoki savol tuzilmaydi** — foydalanuvchi alohida so'ramaguncha.

- Uchraydigan elementlar to'plami har bir kitobning `facts/element_mention.json`
  faylidan olinadi (belgi matnda kamida 3 marta uchrasa).
- Standart holat: reference savollari faqat shu to'plam bo'yicha quriladi.
- Istisno (faqat foydalanuvchi so'rasa):
  `python content/tools/build_knowledge_graph.py --subject kimyo --include-unmentioned-elements`

Holat (2026-11): darsliklarda **65 element** uchraydi, **53 element**
(Ce, Nd, Sm, Gd, Th, Pu, Rf, …) uchramaydi — ular bo'yicha savollar yo'q.

## R2. Skan (OCR) kitoblardan savol generatsiya qilinmaydi

OCR formulalarni buzadi (`I1I`, `HOishqori`). Bunday kitoblarda faktlar va graf
quriladi, savollar esa faqat matn qatlami bor kitoblardan olinadi.
Istisno: `--include-ocr-seeds`.

## R3. Har bir savolda manba bo'ladi

Har bir `seed`/savol yozuvida `evidence` (iqtibos) yoki `source: reference`
(ma'lumotnoma) bo'lishi shart. Savol izohisiz (explanation) savol chiqmaydi.

## R4. To'liq bo'lmagan fakt savolga aylanmaydi

- Reaksiya matnda kesilgan bo'lsa (`partial: true`) — savol berilmaydi.
- Ta'rif 20–160 belgi oralig'ida va savol shaklida bo'lmasligi kerak.
- Chalg'ituvchi variantlar bir turdagi bo'lishi shart (birlik ↔ birlik,
  modda ↔ modda), aks holda savol tashlab yuboriladi.

## R5. Har bir o'zgarish tekshiriladi

Kontent quvuri o'zgargach: `python manage.py test` (hozir 129 test) va
`python manage.py check` yashil bo'lishi kerak.
