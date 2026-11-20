# Kontent qoidalari — GLOBAL (majburiy)

> **Versiya:** 2.1.0 · **Oxirgi o'zgarish:** 2026-11-21 · **Holat:** OCHIQ
>
> Bu fayl — kontent quvurining **yagona qoida manbai** (single source of truth).
> Kod, `content/schema/*.json` registrlari, `PROFILE.json` fayllari va testlar shu
> fayldan kelib chiqadi. Qoida **doimo o'zgarish uchun ochiq**: har bir yangi fan,
> fan turi, PDF yoki sertifikat amaliyotidan keyin 7-bo'limdagi tartib bilan yangilanadi.
>
> **Tekshiruv:**
>
> ```bash
> python content/tools/validate_structure.py           # 0 xato bo'lishi shart
> python content/tools/validate_structure.py --strict  # faqat status: active uchun
> python content/tools/validate_structure.py --coverage # katalog qamrovi
> python manage.py test catalog                        # qoida testlari
> ```

---

## 0. Qamrov va atamalar

| Atama | Ma'nosi |
|---|---|
| **Fan** | `content/<fan>/` papkasi. `code` = app'dagi `Subject.code` (`application/seeds.py`). |
| **Kitob** | `content/<fan>/books/<sinf>_<Nomi>/` — bitta darslik: matn, faktlar, bilim. |
| **Fakt** | Darslikdan olingan strukturali yozuv: `kind` + turning maydonlari + `page` + `evidence`. |
| **Yo'nalish** | Bilet/karta kodi (`EVENT`, `PERSON`, `SUBSTANCE`, …). Har fan o'z yo'nalishlarini profilda e'lon qiladi. |
| **Sertifikat** | `ExamProgram`: milliy sertifikat, attestatsiya, SAT, IELTS, TOEFL, CEFR. |
| **Profil** | `content/<fan>/PROFILE.json` yoki `content/certificates/<kod>.json` — fan/yo'nalish/sertifikatning **o'ziga xos** shartnomasi. |
| **Arxetip** | Fan **turi**: `fact_extraction`, `problem_solving`, `skill_language`, `data_interpretation`. Fan qanday manbadan, qanday savol yasashini belgilaydi. |
| **Generator** | Savol ishlab chiqaruvchi strategiya (`seed_templates`, `book_bank`, `numeric_variants`, `passage_comprehension`, `skill_task`, `map_table`). |
| **Registr** | `content/schema/*.json` — arxetiplar, generatorlar va sertifikat turlari ro'yxati. Yangi tur = registrga yozuv, kod o'zgarmaydi. |
| **Siyosat (`evidence_policy`)** | Savol nimaga tayanishi: `textbook` (darslik + sahifa), `spec` (rasmiy spetsifikatsiya/sillabus), `original` (o'zimiz yozgan, spetsifikatsiyaga mos savol). |
| **Seed** | Tayyor 4 variantli savol: `question`, `options[4]`, `answer`, `answer_index`, `explanation` + siyosat maydonlari. |
| **Sifat qarzi (gate)** | Validator ogohlantirishi; `status: active` bo'lganda **xatoga** aylanadi. |

---

## 1. Universal invariants — U1–U9

Har fan, har yo'nalish va har sertifikat uchun **istisnosiz** amal qiladi.

| Kod | Qoida | Tekshiruv |
|---|---|---|
| **U1** | Har bir savol darslik/iqtibosga tayanadi: `evidence` (kamida 12 belgi) + `page`. Manbasiz savol yo'q. | `validate_structure.py` |
| **U2** | Har bir savolda izoh (`explanation`) bor va u manbani ko'rsatadi. | seed tekshiruvi |
| **U3** | Har bir savolda **aniq bitta** to'g'ri javob: 4 ta takrorlanmaydigan variant, `answer == options[answer_index]`. | seed tekshiruvi |
| **U4** | Chalg'ituvchi variantlar bir turdagi bo'ladi (birlik ↔ birlik, modda ↔ modda, shaxs ↔ shaxs). Aks holda savol chiqmaydi. | generator + testlar |
| **U5** | Determinizm: bir xil `seed` → bir xil bilet. Tasodifiylik faqat `seed` orqali. | testlar |
| **U6** | Repoda PDF saqlanmaydi — faqat matn va strukturali ma'lumot. | `.gitignore` + validator |
| **U7** | Manba — o'z darsligimiz yoki **original** savol. Birovning imtihon savollari ko'chirilmaydi (mualliflik huquqi). | ko'rib chiqish |
| **U8** | Profilsiz fan/yo'nalish/sertifikat yo'q: papka, kod, test va app bir xil `code` ga tayanadi. | `validate_structure.py` |
| **U9** | Fan va sertifikat **turi** registrda (`content/schema/`) e'lon qilinadi. Yangi fan turi yoki imtihon qo'shilsa **kod o'zgarmaydi** — registr yozuvi + profil yetarli. | `validate_structure.py`, `test_content_structure.py` |

**Muhim:** U1 "darslik sahifasi" degani **siyosatga bog'liq**. Har fan o'z
`evidence_policy` ni tanlaydi (3.7): tarix/kimyo — `textbook`, til fanlari —
`spec`, SAT/IELTS — `original`. Busiz "hamma fan kimyo kabi" bo'lib qolardi.

---

## 2. Papka tuzilishi — shartnoma

```
content/
  <fan>/                         fan papkasi (code = app'dagi Subject.code)
    PROFILE.json                 MAJBURIY — fan shartnomasi (3.1)
    README.md                    MAJBURIY — inson uchun izoh (nima bor, nima yo'q)
    books/<sinf>_<Nomi>/
      source/                    <Nomi>.txt, <Nomi>.ocr.txt, <Nomi>.clean.txt, topics.json, titles.json
      facts/                     kind_files: <kind>.json + index.json
                                 chapter_files: chA.json, chB.json, … (topics[].items[])
      knowledge/                 (ixtiyoriy) entities/relations/seeds/quiz_items (.jsonl) + stats.json
    knowledge/                   fan darajasidagi birlashma (graph layout)
    banks/                       (banks layout) *.ndjson.xz + manifest.json
    reference/                   ma'lumotnoma (masalan, periodic_table.json)
  certificates/<kod>.json        sertifikat shartnomasi (3.4)
  tools/                         skriptlar (ekstraktor, graf, validator)
```

- Fan papkasi nomi = `PROFILE.json.code` = `catalog_subject`. Boshqa nom bilan papka ochilmaydi.
- Kitob papkasi nomi `<sinf>_<Nomi>` yoki amaldagi `<sinf>-<nomi>` uslubi — bitta fanda bitta uslub.
- `facts_layout` ikki xil bo'ladi va profilda qat'iy belgilanadi:
  - `kind_files` — har fakt turi alohida fayl (`{book, kind, count, items[]}`);
  - `chapter_files` — bob fayli (`{chapter, topics:[{number, title, page, items[]}]}`), fakt `page` i mavzudan olinadi.

---

## 3. Profil shartnomasi

### 3.1 Fan profili — `content/<fan>/PROFILE.json`

Majburiy kalitlar (validator tekshiradi):

| Kalit | Ma'nosi |
|---|---|
| `code`, `name` | Fan kodi (papka nomi bilan bir xil) va nomi. |
| `version`, `updated` | `X.Y.Z` va `YYYY-MM-DD` — har o'zgarishda yangilanadi. |
| `status` | `planned` → `facts` → `graph` → `questions` → `active` (4.1). |
| `category` | `exact` \| `natural` \| `humanities` \| `language`. |
| `catalog_subject` | App'dagi `Subject.code`. |
| `grades` | Qamralgan sinflar (1–11). |
| `facts_layout` | `kind_files` \| `chapter_files`. |
| `books` | Papkadagi barcha kitoblar ro'yxati (farq = xato). |
| `source_requirements` | `{text, topics, note}` — `topics: false` faqat sabab bilan. |
| `record_contract` | `required[]`, `evidence_min_chars`, `blocked_quality[]` (+ `topic_required[]` chapter layout uchun). |
| `fact_kinds` | Har fakt turi: `{required: [...], questionable: bool}`. `questionable: false` — inventar yozuv (savol manbasi emas). |
| `directions` | Yo'nalishlar ro'yxati (3.3). `status ≥ questions` bo'lsa bo'sh bo'lmaydi. |
| `knowledge` | `{layout, artifacts[], book_artifacts[], seed_templates[]}` yoki `{layout: "banks", manifest}` yoki `{layout: "none"}`. |
| `references` | Ma'lumotnoma fayllari + qaysi qoidaga tayanishi (`R1`…`R5`). |
| `certificates` | Shu fan bo'yicha sertifikat kodlari. |
| `sources` | `{extractor, graph, commands[]}` — qayta yaratish yo'li. |
| `quality` | `{ocr_books[], notes[]}` — ma'lum cheklovlar. |
| `change_log` | `[{version, date, change}]` — bo'sh bo'lmaydi. |

### 3.2 Fakt turi yozuvi

```json
"equation": {"required": ["equation", "reactants", "products"], "questionable": true}
```

- `required` — turning mazmuniy maydonlari. Bo'sh maydon = sifat qarzi (R4: savolga aylanmaydi).
- `questionable: false` — `section`, `element_mention` kabi inventar turlar: `evidence`/`page` talab qilinmaydi.
- Yangi fakt turi faqat **ekstraktor va profil birga** o'zgarganda qo'shiladi.

### 3.3 Yo'nalish yozuvi

```json
{"code": "REACTION", "name": "Reaksiyalar", "source_kinds": ["equation", "ion"]}
```

- `code` — `^[A-Z][A-Z0-9_]*$`, takrorlanmaydi.
- `source_kinds` — faqat profilda e'lon qilingan fakt turlari.
- `status ≥ questions` bo'lsa har yo'nalishda kamida bitta manba turi bo'ladi.
- Tarixda karta kodlari `domain/assessment/directions.py` bilan **aynan** mos bo'lishi shart (test tekshiradi).

### 3.4 Sertifikat profili — `content/certificates/<kod>.json`

| Kalit | Ma'nosi |
|---|---|
| `code`, `name`, `version`, `updated`, `status` | `status`: `planned` \| `active`. |
| `family`, `kind` | `national` → `national_certificate`/`attestation`; `international` → `sat`/`ielts`/`toefl`/`cefr`. |
| `subject` | Fan kodi yoki `null` (xalqaro imtihonlar). |
| `sections[]` | `{code, name, max_score, question_count, time_limit_minutes, source{kinds[], directions[], external}}`. |
| `score_mode`, `total_score` | `sum` (yig'indi = total) yoki `overall_band` (har bo'lim = total). |
| `content` | `{status: planned|ready, policy: textbook|original, required_artifacts[], note}`. |
| `gates` | Qo'llanadigan qoidalar: `U1`…`U8`, `R1`…`R5`. |

- Bo'lim `source.kinds` / `source.directions` faqat fan profilida mavjud bo'lganlarini ko'rsatadi.
- Fan `certificates` ro'yxati va sertifikat fayli **ikki tomondan** mos bo'ladi.
- `policy: original` (SAT/IELTS/TOEFL/CEFR) — darslikdan savol olinmaydi, spetsifikatsiyaga mos original savol yoziladi (U7).

---

## 4. Holat, sifat darvozalari va quvur

### 4.1 Status hayot sikli

| `status` | Talab |
|---|---|
| `planned` | Papka/profil bor, kontent yo'q. |
| `facts` | Kamida bitta kitobda matn + `facts/` bor. |
| `graph` | `knowledge` artefaktlari mavjud. |
| `questions` | `seeds.jsonl` yoki `banks/manifest.json` bor; `directions` to'ldirilgan. |
| `active` | **Barcha sifat qarzlari yopilgan**: gate-ogohlantirishlar xatoga aylanadi. |

### 4.2 Quvur va darvozalar

| Darvoza | Qadam | Buyruq |
|---|---|---|
| **G0** | PDF → matn (`<<<PAGE n>>>`) | `python content/tools/pdf_to_text.py --pdf <pdf> --subject <fan> --book <kitob>` |
| **G1** | Skan bo'lsa OCR + tozalash | `ocr_pdf_book.py` → `clean_ocr.py` |
| **G2** | Matn → mavzular | `extract_mavzu_book.py` → `source/topics.json` |
| **G3** | Mavzu → faktlar | `extract_<fan>_facts.py --book <kitob>` |
| **G4** | Faktlar → bilim grafi / savollar | `build_knowledge_graph.py --subject <fan>` yoki `build_book_bank.py <kitob>` |
| **G5** | Shartnoma tekshiruvi | `validate_structure.py` (0 xato); `active` uchun `--strict` (0 ogohlantirish) |

Qoida: **G5 da xato bo'lsa** keyingi kitob/fan qo'shilmaydi. `--strict` faqat
`status: active` ga o'tishda talab qilinadi — u barcha sifat qarzlarini yopadi.

---

## 5. Yangi fan qo'shish — checklist

1. `content/<fan>/` papkasini oching; `code` ni `application/seeds.py` dagi `Subject` bilan bir xil qiling.
2. `python content/tools/validate_structure.py --subject <fan> --write-profiles` — profil skeletini ol.
3. Profilni to'ldiring: `category`, `grades`, `directions`, `sources`, `references`, `quality`, `change_log`.
4. Har kitob uchun G0–G4 ni bajaring (`source/` → `facts/` → `knowledge/`).
5. `knowledge.seed_templates` ni haqiqiy shablonlar bilan solishtiring; `fact_kinds` ni ekstraktorga moslang.
6. `README.md` yozing: mavjud kitoblar, fakt turlari, graf, cheklovlar.
7. G5 + `python manage.py test catalog` yashil bo'lsin; `status` ni haqiqiy holatga qo'ying.

**Misol:** adabiyot/biologiya — faktlar, graf va seeds bor (`questions`), lekin
hali `active` emas: sifat qarzlari (to'liq bo'lmagan faktlar, javobsiz `book_mcq`)
yopilmagan. Matematika — `planned` (sertifikat bor, darslik PDF hali yo'q).

---

## 6. Yangi sertifikat yoki yo'nalish qo'shish

### 6.1 Yo'nalish

1. Fan profilidagi `directions` ga yozuv qo'shing (`code`, `name`, `source_kinds`).
2. Manba fakt turlari mavjudligini tekshiring — yo'q tur bilan yo'nalish ochilmaydi.
3. Tarix uchun `domain/assessment/directions.py` ni ham yangilang (karta nomi, kombinatsiyalar, aliases).
4. `python manage.py test catalog` — karta kodlari mosligi testi yashil bo'lsin.

### 6.2 Sertifikat

1. `content/certificates/<kod>.json` yarating (3.4 sxema bo'yicha).
2. `application/seeds.py` dagi `ExamProgram` bilan kod, bo'limlar, `max_score` va `question_count` ni **aynan** moslang.
3. Fan profilining `certificates` ro'yxatiga kodni qo'shing.
4. Kontent siyosatini tanlang: `textbook` (milliy/attestatsiya) yoki `original` (xalqaro).
5. G5 yashil bo'lsin; sertifikat testi `ExamProgram` bilan moslikni tekshiradi.

---

## 7. O'zgartirish protokoli — qoida doimo ochiq

Qoida muzlatilmaydi. Har bir yangi PDF yoki amaliyot uni **boyitadi**, lekin tartib bilan:

1. **Avval profil, keyin qoida.** Yangi holat avval fan/sertifikat profiliga yoziladi.
2. **Bir martalik istisno** — profil maydoni bilan ifodalanadi (`source_requirements`, `questionable`, `seed_templates`, `quality.notes`). Sabab va sana yoziladi.
3. **Umumiy naqsh** — bir nechta fanda takrorlansa, `RULES.md` ga yangi qoida (`U9`, `R6`, …) qo'shiladi.
4. **Versiya:** qoida qo'shilsa/o'zgarsa `MINOR`, faqat aniqlik kirsa `PATCH`, mavjud strukturani buzsangiz `MAJOR` + migratsiya qadami.
5. **Uch joy birga o'zgaradi:** `RULES.md` (qoida + changelog), `PROFILE.json` (`version`, `change_log`), `validate_structure.py`/test (tekshiruv).
6. **Yashillik sharti:** `validate_structure.py` (0 xato) va `python manage.py test catalog` o'tadi. `status: active` qilinsa — `--strict` ham. O'tmasa — o'zgarish qabul qilinmaydi.

**PDF kelganda tartib:** fan profilini oching → `books` ga kitob qo'shing → G0–G4 → yangi fakt turlarini `fact_kinds` ga yozing → agar yangi tur boshqa fanlarga ham tegishli bo'lsa, 7.3 bo'yicha qoidaga ko'taring → changelog.

---

## 8. Amaldagi amaliy qoidalar R1–R5

Bu qoidalar amaliyotdan chiqqan va **o'zgarmagan holda** amal qiladi.

### R1. Darslikda uchramagan narsa bo'yicha savol berilmaydi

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

**Boshqa ma'lumotnomalar ham shu qoidaga bo'ysunadi.** Vitaminlar
(`biologiya/reference/vitamins.json`), janrlar va nazm atamalari
(`adabiyot/reference/*.json`) reference sifatida saqlanadi, lekin savol faqat
darsliklarda uchraganlari bo'yicha quriladi. Istisno:
`--include-unmentioned-reference`.

### R2. Skan (OCR) kitoblardan savol generatsiya qilinmaydi

OCR formulalarni buzadi (`I1I`, `HOishqori`). Bunday kitoblarda faktlar va graf
quriladi, savollar esa faqat matn qatlami bor kitoblardan olinadi.
Istisno: `--include-ocr-seeds`.

### R3. Har bir savolda manba bo'ladi

Har bir `seed`/savol yozuvida `evidence` (iqtibos) yoki `source: reference`
(ma'lumotnoma) bo'lishi shart. Savol izohsiz (explanation) savol chiqmaydi.

### R4. To'liq bo'lmagan fakt savolga aylanmaydi

- Reaksiya matnda kesilgan bo'lsa (`partial: true`) — savol berilmaydi.
- Ta'rif 20–160 belgi oralig'ida va savol shaklida bo'lmasligi kerak.
- Chalg'ituvchi variantlar bir turdagi bo'lishi shart (birlik ↔ birlik,
  modda ↔ modda), aks holda savol tashlab yuboriladi.

### R5. Har bir o'zgarish tekshiriladi

Kontent quvuri o'zgargach: `python content/tools/validate_structure.py` (0 xato),
`python manage.py test` va `python manage.py check` yashil bo'lishi kerak.
`status: active` bo'lgan fan uchun `--strict` ham talab qilinadi.

---

## 9. Changelog

| Versiya | Sana | O'zgarish |
|---|---|---|
| 2.1.0 | 2026-11-21 | Biologiya (22 fakt turi, 1 658 obyekt, 744 savol) va adabiyot (15 fakt turi, 2 272 obyekt, 460 savol) quvurga qo'shildi: `extract_biology_facts.py`, `extract_literature_facts.py`, `biologiya/reference/vitamins.json`, `adabiyot/reference/{genres,prosody}.json`. R1 ma'lumotnoma qoidasi vitamin/janr/nazm uchun ham amal qiladi. Testlar: 174. |
| 2.0.0 | 2026-11-21 | Global shartnoma: U1–U8 invariants, fan/sertifikat profillari, status sikli, sifat darvozalari, o'zgartirish protokoli. R1–R5 saqlandi. `validate_structure.py` + testlar qo'shildi. |
| 1.0.0 | 2026-11 | R1–R5 amaliyotdan yozildi (kimyo/tarix quvuri). |
