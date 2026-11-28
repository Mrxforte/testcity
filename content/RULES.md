# Kontent qoidalari — GLOBAL (majburiy)

> **Versiya:** 2.9.0 · **Oxirgi o'zgarish:** 2026-11-25 · **Holat:** OCHIQ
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

## 1. Universal invariants — U1–U10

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
| **U10** | Har bir kitob fan arxetipiga mos **to'liq data struktura**ga bo'linadi: `source` → `facts` → `knowledge` → `structure` (manifest + chunklar). Qamrov `min_page_coverage`/`min_fact_kinds` dan past bo'lsa kitob tayyor emas. | `validate_structure.py`, `build_book_structure.py` |

**Muhim:** U1 "darslik sahifasi" degani **siyosatga bog'liq**. Har fan o'z
`evidence_policy` ni tanlaydi (3.7): tarix/kimyo — `textbook`, til fanlari —
`spec`, SAT/IELTS — `original`. Busiz "hamma fan kimyo kabi" bo'lib qolardi.

**U10 nima uchun:** struktura faqat hisobot emas — u **AI training, deep
thinking va internet-research** uchun o'qish formati. Har bir chunk kitob
sahifasiga (`page_start..page_end`), manba matniga (`char_start..char_end`) va
faktlarga (`facts`, `keywords`) qaytariladi, shuning uchun model javobi doim
tekshiriladigan manbaga tayanadi (U1 bilan birga ishlaydi). Batafsil — 3.8.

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
  schema/                        REGISTRLAR (3.5–3.6): fan turlari, generatorlar, imtihon turlari
    archetypes.json              fan arxetiplari + evidence siyosatlari + sifat tekshiruvlari
    generators.json              savol ishlab chiqarish strategiyalari
    certificate_kinds.json       milliy/xalqaro oilalar va turlar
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
| `archetype` | Fan turi (3.5): `fact_extraction` \| `problem_solving` \| `skill_language` \| `data_interpretation`. |
| `family` | Domen oilasi (3.5): `problem` \| `language` \| `science` \| `humanities` \| `arts` \| `economics` — matndan qanday fakt turlari olinishini belgilaydi. |
| `catalog` | `true` — fan app katalogida (`application/seeds.py`); `false` — faqat kutubxona kitoblari uchun struktura. |
| `evidence_policy` | Ixtiyoriy override (3.7). Bo'lmasa arxetip standarti ishlatiladi. |
| `grades` | Qamralgan sinflar (1–11). |
| `facts_layout` | `kind_files` \| `chapter_files`. |
| `books` | Papkadagi barcha kitoblar ro'yxati (farq = xato). |
| `source_requirements` | `{text, topics, note}` — `topics: false` faqat sabab bilan. |
| `deviations` | Arxetip standartidan ataylab chetlashishlar: `[{code, value, reason}]` (7.2). |
| `record_contract` | `required[]`, `evidence_min_chars`, `blocked_quality[]` (+ `topic_required[]` chapter layout uchun). |
| `fact_kinds` | Har fakt turi: `{required: [...], questionable: bool}`. `questionable: false` — inventar yozuv (savol manbasi emas). |
| `directions` | Yo'nalishlar ro'yxati (3.3). `status ≥ questions` bo'lsa bo'sh bo'lmaydi. |
| `generators` | Savol generatorlari (3.6): registrdagi kodlar ro'yxati. |
| `knowledge` | `{layout, artifacts[], book_artifacts[], seed_templates[]}` yoki `{layout: "banks", manifest}` yoki `{layout: "none"}`. |
| `structure` | U10 (3.8): `{artifact, chunks, index, chunk_unit, min_page_coverage, min_fact_kinds}` — kitobning AI strukturasi. |
| `references` | Ma'lumotnoma fayllari + qaysi qoidaga tayanishi (`R1`…`R6`). |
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
| `family`, `kind` | **Registrdan** (`content/schema/certificate_kinds.json`): hozir `national` → `national_certificate`/`attestation`, `international` → `sat`/`ielts`/`toefl`/`cefr`. |
| `subject` | Fan kodi yoki `null` (xalqaro imtihonlar). `subject_required` oila uchun majburiy. |
| `sections[]` | `{code, name, max_score, question_count, time_limit_minutes, source{kinds[], directions[], external}}`. |
| `score_mode`, `total_score` | `sum` (yig'indi = total) yoki `overall_band` (har bo'lim = total). Tur registrda qaysi rejimni talab qilishi yozilgan. |
| `content` | `{status: planned|ready, policy: textbook|spec|original, required_artifacts[], note}`. |
| `gates` | Qo'llanadigan qoidalar: `U1`…`U9`, `R1`…`R6`. |

- Bo'lim `source.kinds` / `source.directions` faqat fan profilida mavjud bo'lganlarini ko'rsatadi.
- Fan `certificates` ro'yxati va sertifikat fayli **ikki tomondan** mos bo'ladi.
- `policy: original` (SAT/IELTS/TOEFL/CEFR) — darslikdan savol olinmaydi, spetsifikatsiyaga mos original savol yoziladi (U7).
- Yangi imtihon turi (masalan DTM, olimpiada, Duolingo) **avval registrga** yoziladi
  (`certificate_kinds.json`), keyin `--new-certificate` bilan profil yaratiladi.

### 3.5 Fan arxetiplari va domen oilalari

Fan turi **qanday manbadan** va **qanday savol** yasashini belgilaydi. Har fan
o'z arxetipini tanlaydi, shu sababli "hamma fan kimyo kabi" bo'lishi shart emas.

| Arxetip | Manba siyosati | Nimaga mos | Hozirgi fanlar |
|---|---|---|---|
| `fact_extraction` | `textbook` | Matn → fakt → savol | tarix, kimyo, fizika, biologiya, adabiyot, huquq, iqtisod, texnologiya, … |
| `problem_solving` | `textbook` (yoki `spec`) | Formula/qoida → parametrli masala | matematika, informatika |
| `skill_language` | `spec` | Tinglash/o'qish/yozish/gapirish, CEFR deskriptorlari | ingliz-tili, rus-tili, ona-tili, nemis-tili, fransuz-tili, ozbek-tili |
| `data_interpretation` | `textbook` | Xarita, jadval, statistika → hukm | geografiya |

Arxetip — **savol qanday yasaladi**; **domen oilasi** (`family`) esa — **matndan
qanday fakt turlari olinadi**. Ikkisi bog'liq, lekin bir xil emas: `huquq` ham,
`biologiya` ham `fact_extraction`, lekin birinchisi qonun/persona/voqea, ikkinchisi
organizm/jarayon/qonuniyat yig'adi. Shu sababli "tarix bilan matematika bir xil
bo'lib qolmaydi": har fan o'z `family` siga mos ekstraktorga tushadi
(`extract_structural_facts.py` → `FAMILY_EXTRACTORS`).

| Oila (`family`) | Fakt turlari (`fact_kinds`) | Fanlar |
|---|---|---|
| `problem` | definition, rule, formula, problem, unit, theorem, algorithm, command, figure | matematika, informatika |
| `language` | vocabulary, grammar_rule, exercise, passage, phrase, dialogue, caption, figure | ingliz-tili, rus-tili, ona-tili, ozbek-tili, nemis-tili, fransuz-tili |
| `science` | definition, law, process, quantity, experiment, table, figure, exercise | kimyo, fizika, biologiya, geografiya, astronomiya, tabiatshunoslik, tabiiy-fanlar |
| `humanities` | definition, event, person, date, rule, concept, exercise | tarix, adabiyot, huquq, odobnoma, tarbiya, dunyo-dinlari-tarixi, ma'naviyat-asoslari, milliy-istiqlol-goyasi, vatan-tuygusi |
| `arts` | definition, tool, material, technique, safety, figure, exercise | texnologiya, tasviriy-sanat, musiqa, chizmachilik, jismoniy-tarbiya, chaqiruv-tayyorgarligi |
| `economics` | definition, indicator, statistic, law, process, exercise | iqtisod |

- Oila `PROFILE.json` dagi `family` maydonida yoziladi. `extract_structural_facts.py`
  oilani `SUBJECT_RULES` dan oladi (`FAMILY_BY_SUBJECT` — maxsus ekstratori bor
  fanlar uchun zaxira xarita, `sync_profiles.py`).
- Maxsus ekstratori bor fanlar (`kimyo`, `fizika`, `biologiya`, `geografiya`,
  `adabiyot`, `ona-tili`) oilasi bilan bir xil **shaklda** ishlaydi, lekin fakt
  turlari o'z faylida (masalan `extract_chemistry_facts.py`) aniqlanadi — oila
  hujjatlashtirish va yo'nalish tanlash uchun, faktlar to'plami esa fan uchun.
- Yangi fan qo'shganda oila `SUBJECT_RULES` ga (yoki `FAMILY_BY_SUBJECT` ga)
  yoziladi; yangi **oila** kerak bo'lsa `FAMILY_EXTRACTORS` ga ekstraktor
  qo'shiladi va shu jadval yangilanadi.

Arxetip yozuvi (registr):

```json
"problem_solving": {
  "name": "Masala va hisoblash",
  "evidence_policy": "textbook",
  "default_category": "exact",
  "default_facts_layout": "kind_files",
  "generators": ["numeric_variants", "seed_templates"],
  "checks": ["answer_in_options", "numeric_tolerance", "unit_consistency"],
  "fact_kinds_hint": ["formula", "theorem", "problem", "constant", "unit"]
}
```

- `generators` — **tavsiya**; profil `deviations` bilan sabab ko'rsatib chetlashishi mumkin.
- `checks` — shu arxetipda majburiy sifat tekshiruvlari (registrdagi `checks` dan).
- `fact_kinds_hint` — yangi fan uchun taxminiy fakt turlari (skelet yaratishda ishlatiladi).
- Yangi tur (masalan `proof_based`, `audio_transcript`) registrga yozuv qo'shish bilan
  ochiladi — **validator va test kodi o'zgarmaydi** (U9).

### 3.6 Generatorlar — `content/schema/generators.json`

```json
"seed_templates": {
  "layout": "graph", "artifact": "knowledge/seeds.jsonl",
  "produces": "seeds", "tool": "content/tools/build_knowledge_graph.py",
  "modes": ["mcq"]
}
```

| Kod | Nima qiladi | Talab |
|---|---|---|
| `book_bank` | Kitob bo'yicha yirik deterministik bank | `knowledge.layout=banks` |
| `seed_templates` | Graf obyektlaridan tayyor savollar | `graph` |
| `numeric_variants` | Formuladan sonlarni almashtirib masala | `graph` |
| `passage_comprehension` | Matn/dialog bo'yicha tushunish savoli | `graph` |
| `skill_task` | Yozish/gapirish topshirig'i + baholash mezoni | `graph` |
| `map_table` | Xarita/jadval/statistika savoli | `graph` |
| `curriculum_pinned` | Darslik mavzusi + sahifasiga bog'langan yo'nalishli masala (`forward`/`reverse`), chalg'ituvchilar e'lon qilingan xato modellari | `graph` + `source/topics.json` |

Qoida: `status ≥ questions` bo'lsa `generators` ichida kamida bitta
`produces: seeds|question_bank` bo'lishi shart. Generator `layout` i profil
`knowledge.layout` bilan mos bo'lmasa — xato.

### 3.7 Manba siyosati (`evidence_policy`)

| Siyosat | Majburiy maydonlar (fakt / seed) | Ma'nosi |
|---|---|---|
| `textbook` | `evidence` (≥12 belgi) + `page` | Darslik sahifasidan iqtibos. |
| `spec` | `evidence` + `spec_ref` | Rasmiy hujjat: CEFR deskriptori, DTS bandi, sillabus. |
| `original` | `rationale` + `skill` | Imtihon spetsifikatsiyasiga mos **o'zimiz yozgan** savol (U7). |

- Siyosat profilда (`evidence_policy`) yoki arxetipda belgilanadi; profil override qiladi.
- Siyosat **savol turiga** qarab javob beradi: matematikada `page`, til fanlarida
  `spec_ref`, SAT/IELTS da `rationale` — shu bilan U1 hamma fanda bajariladi.
- Yangi siyosat kerak bo'lsa registrga (`evidence_policies`) qo'shiladi va U1 shu
  siyosat bilan qayta yoziladi.

### 3.8 Kitob struktura shartnomasi — `structure/` (U10)

Kitob "faktlar bor" degani bilan tugamaydi: u **maksimal** data strukturaga
bo'linadi va shu struktura AI uchun o'qish formati bo'ladi.

```
books/<kitob>/
  source/<Nomi>.txt          to'liq matn (yagona manba, U6)
  facts/<kind>.json          strukturali faktlar (evidence + page)
  knowledge/*.jsonl          entities / relations / seeds / quiz_items
  structure/
    structure.json           manifest: arxetip, qatlamlar, qamrov, chunk statistikasi
    chunks.jsonl             AI uchun bo'laklar (section yoki page_band)
content/<fan>/structure/
  index.json                 fan bo'yicha barcha kitoblar: qamrov + chunk soni
```

**Manifest (`structure.json`) majburiy maydonlari:** `book`, `subject`,
`archetype`, `grade`, `source{pages,chars}`, `layers{facts{records,kinds,kinds_total,
pages_with_facts}, knowledge{...}}`, `chunks{unit,count,file}`, `coverage{page_coverage,
text_page_coverage,fact_kind_coverage}`, `training{ready, blocked?}` va (nashr
ma'lumoti bo'lsa) `edition{year, edition}`.

**Chunk yozuvi:** `id`, `book`, `subject`, `archetype`, `grade`, `unit`, `title`,
`number`, `chapter`, `page_start`, `page_end`, `char_start`, `char_end`, `chars`,
`facts`, `fact_total`, `keywords`, `text` (`--no-text` bilan matn saqlanmaydi —
app `source` dan `char_start..char_end` orqali kesadi) va `research.queries` —
shu bo'lak bo'yicha internet-research uchun tayyor qidiruv so'rovlari.

Qoidalar:

- **Birlik arxetipdan** (`content/schema/book_structure.json`): hozir hamma
  arxetipda `section`; sarlavha yo'q kitobda `page_band` (standart 8 bet).
- **Qamrov chegarasi:** `max(page_coverage, text_page_coverage, section_coverage) ≥
  min_page_coverage` va `layers.facts.kinds_total ≥ min_fact_kinds`. Past bo'lsa
  `training.ready=false` va validator sifat qarzi (gate) yozadi — `status: active`
  bo'lsa xatoga aylanadi. To'rt ko'rsatkich:
  - `page_coverage` — fakt `page` tegi turgan sahifalar / barcha sahifa (qat'iy);
  - `text_page_coverage` — o'sha, faqat **matni bor** sahifalar ichida: rasmli kitob
    (boshlang'ich sinf, san'at, musiqa) 200 betdan 40 tasida matn bo'lsa ham to'g'ri
    baholanadi;
  - `section_coverage` — fakt teggan chunk (bo'lim/mavzu) ulushi: `chapter_files`
    kitoblarda fakt **mavzuning birinchi beti** bilan teglanadi, shuning uchun bet
    hisobi kam ko'rsatadi (masalan tarix: 37 mavzuning hammasida fakt bor = 1.00);
  - `chunk_page_coverage` — faktli chunklar qamragan betlar ulushi (ma'lumot uchun).
- **Matni yo'q kitob bloklanadi:** suv belgisi/URL qatorlari matn hisoblanmaydi
  (`build_book_structure.page_text`); bet `< 100` belgi yoki `< 40` harf bo'lsa matn
  sahifasi emas. Skanerlangan kitobda o'qiladigan sahifa 3 tadan yoki 5% dan kam
  bo'lsa → `training.blocked=no_text_layer`, glif kodlari 2% dan ko'p bo'lsa →
  `training.blocked=glyph_cipher`, faqat rasm/raqam bo'lsa (1-sinf daftarlari) →
  `training.blocked=image_only_workbook`. Bloklangan kitobdan validator U10 talab
  qilmaydi, faqat `quality` ogohlantirishi yoziladi; birinchi ikkisi OCR bilan
  tiklanadi (7.2), uchinchisi esa savol manbasi emas.
- **Bog'lanish uzilmaydi:** har chunk sahifa oralig'i, manba belgilar oralig'i va
  fakt turlari bilan bog'langan — shuning uchun deep-research javobi iqtibosga
  qaytadi (U1). `char_start..char_end` `source` bilan aynan mos bo'lishi shart.
- **Determinizm (U5):** chunk `id` — `<fan>:<kitob>:chunk:NNNN`, tartib barqaror.
- **Profil e'lon qiladi:** `structure{artifact, chunks, index, chunk_unit,
  min_page_coverage, min_fact_kinds}`. `structure` bo'lmasa validator tekshirmaydi
  (7.2 bo'yicha migratsiya istisnosi), lekin yangi fan uni darhol yozadi.
- **Buyruq:** `python content/tools/build_book_structure.py --subject <fan>`
  (`--no-text` — matnni takrorlamaslik uchun).

**Nima uchun shunday:** `chunks.jsonl` — fine-tuning/RAG uchun tayyor namuna
(kontekst + manba + fakt teglari); `structure.json` — qaysi kitob qanchalik
qamralganini ko'rsatadigan audit; `index.json` — AI app uchun yagona kirish
nuqtasi (`subject → books → chunks`).

---

## 4. Holat, sifat darvozalari va quvur

### 4.1 Status hayot sikli

| `status` | Talab |
|---|---|
| `planned` | Papka/profil bor, kontent yo'q. |
| `facts` | Kamida bitta kitobda matn + `facts/` bor. |
| `graph` | `knowledge` artefaktlari mavjud. |
| `questions` | `seeds.jsonl` yoki `banks/manifest.json` bor; `directions` to'ldirilgan; kamida bitta `seeds`/`question_bank` generatori e'lon qilingan. |
| `active` | **Barcha sifat qarzlari yopilgan**: gate-ogohlantirishlar xatoga aylanadi. |

### 4.2 Quvur va darvozalar

| Darvoza | Qadam | Buyruq |
|---|---|---|
| **G0** | PDF → matn (`<<<PAGE n>>>`) | `python content/tools/pdf_to_text.py --pdf <pdf> --subject <fan> --book <kitob>` |
| **G1** | Skan bo'lsa OCR + tozalash | `ocr_pdf_book.py` → `clean_ocr.py`. Matnning >2% i boshqaruv belgisi bo'lsa (shriftda ToUnicode yo'q, glif kodlari) — OCR **majburiy**; bunday kitob `structure.json` da `training.blocked=glyph_cipher` bilan belgilanadi va `facts/` talab qilinmaydi. |
| **G2** | Matn → mavzular | `extract_mavzu_book.py` → `source/topics.json` |
| **G3** | Mavzu → faktlar | `extract_<fan>_facts.py --book <kitob>` |
| **G4** | Faktlar → bilim grafi / savollar | `build_knowledge_graph.py --subject <fan>` yoki `build_book_bank.py <kitob>` |
| **G4b** | Kitob → data struktura + chunklar (U10) | `build_book_structure.py --subject <fan>` |
| **G5** | Shartnoma tekshiruvi | `validate_structure.py` (0 xato); `active` uchun `--strict` (0 ogohlantirish) |

Qoida: **G5 da xato bo'lsa** keyingi kitob/fan qo'shilmaydi. `--strict` faqat
`status: active` ga o'tishda talab qilinadi — u barcha sifat qarzlarini yopadi.

---

## 5. Yangi fan qo'shish — checklist

1. Fan uchun **arxetip** tanlang (3.5). Yangi tur kerak bo'lsa — avval registrga yozing.
2. `python content/tools/validate_structure.py --new-subject <kod> --archetype <arxetip> --name "<Nom>"`
   — profil + README + `books/` skeleti yaratiladi (mavjudini buzmaydi).
3. Profilni to'ldiring: `grades`, `directions`, `sources`, `references`, `quality`,
   `deviations` (agar standartdan chetlashsangiz), `change_log`.
4. Har kitob uchun G0–G4 ni bajaring (`source/` → `facts/` → `knowledge/`).
5. **U10 (3.8):** har bir kitob uchun `build_book_structure.py --subject <fan>` —
   `structure/structure.json` + `chunks.jsonl`, qamrov chegarasidan past bo'lmasin;
   profilga `structure{...}` bloki yozilsin.
6. `fact_kinds` ni ekstraktorga, `knowledge.seed_templates` ni haqiqiy shablonlarga moslang;
   `generators` ni 3.6 bo'yicha tekshiring.
7. README'ni to'ldiring: kitoblar, fakt turlari, graf raqamlari, chunk qamrovi, cheklovlar.
8. `validate_structure.py` (0 xato) + `python manage.py test catalog`; `status` ni haqiqiy holatga qo'ying.

**Misol:** `--new-subject informatika --archetype problem_solving` → `planned` profil,
`numeric_variants` generatori va `formula/theorem/problem` fakt turlari tavsiyasi bilan.

**Holat (2026-11):** app katalogida **11 fan** bor; hammasining profili mavjud —
tarix `active`; kimyo/fizika/biologiya/adabiyot/geografiya/ona-tili/matematika/informatika
`questions`; ingliz-tili/rus-tili `graph` (graf tayyor, savollar hali to'liq emas).
To'liq ro'yxat: `validate_structure.py --coverage`.

---

## 6. Yangi sertifikat yoki yo'nalish qo'shish

### 6.1 Yo'nalish

1. Fan profilidagi `directions` ga yozuv qo'shing (`code`, `name`, `source_kinds`).
2. Manba fakt turlari mavjudligini tekshiring — yo'q tur bilan yo'nalish ochilmaydi.
3. Tarix uchun `domain/assessment/directions.py` ni ham yangilang (karta nomi, kombinatsiyalar, aliases).
4. `python manage.py test catalog` — karta kodlari mosligi testi yashil bo'lsin.

### 6.2 Sertifikat

1. **Registr:** `content/schema/certificate_kinds.json` dagi `kinds` ga yangi yozuv
   qo'shing (`family`, `name`, `score_mode`). Oilasi yangi bo'lsa `families` ga ham.
2. `application/seeds.py` dagi `ExamProgram` ga xuddi shu kod bilan dastur qo'shing.
3. `python content/tools/validate_structure.py --new-certificate <kod> --family <oila> --kind <tur> --subject <fan>`
   — profil skeleti (`placeholder` bo'limlar bilan) yaratiladi.
4. Imtihon sxemasini to'ldiring: bo'limlar, `max_score`, `question_count`, `source`.
5. Fan profilining `certificates` ro'yxatiga kodni qo'shing (milliy turlar uchun).
6. Kontent siyosatini tanlang: `textbook`/`spec` (milliy) yoki `original` (xalqaro).
7. `validate_structure.py` (0 xato) + `manage.py test catalog` yashil bo'lsin.
   `placeholder` bo'limlar `active` bo'lishga yo'l qo'ymaydi.

**Misol:** `--new-certificate dtm --family national --kind national_certificate --subject tarix`
→ `planned` profil; registrda `dtm` turi bo'lsa darhol ishlaydi.

---

## 7. O'zgartirish protokoli — qoida doimo ochiq

Qoida muzlatilmaydi. Har bir yangi PDF yoki amaliyot uni **boyitadi**, lekin tartib bilan:

1. **Avval profil/registr, keyin qoida.** Yangi holat avval fan/sertifikat profiliga, yangi **tur** esa `content/schema/` registriga yoziladi.
2. **Bir martalik istisno** — profil maydoni bilan ifodalanadi: `source_requirements`, `questionable`, `seed_templates`, `quality.notes`, `deviations` (arxetip standartidan chetlashish, `reason` bilan). Sabab va sana yoziladi.
3. **Umumiy naqsh** — bir nechta fanda takrorlansa, `RULES.md` ga yangi qoida (`U10`, `R6`, …) qo'shiladi yoki registrga yangi arxetip/siyosat kiritiladi.
4. **Versiya:** qoida/registr qo'shilsa `MINOR`, faqat aniqlik kirsa `PATCH`, mavjud strukturani buzsangiz `MAJOR` + migratsiya qadami.
5. **To'rt joy birga o'zgaradi:** `RULES.md` (qoida + changelog), `content/schema/*.json` (yangi tur bo'lsa), `PROFILE.json` (`version`, `change_log`), `validate_structure.py`/test (tekshiruv).
6. **Yashillik sharti:** `validate_structure.py` (0 xato) va `python manage.py test catalog` o'tadi. `status: active` qilinsa — `--strict` ham. O'tmasa — o'zgarish qabul qilinmaydi.

**PDF kelganda tartib:** avval kitobni inventarga yozing — `book_library.py` nashr yili va
raqamini aniqlaydi; oldingi nashr bo'lsa `compare_book_editions.py` bilan farqni ko'ring →
fan profilini oching → arxetipni va `evidence_policy` ni tanlang →
`books` ga kitob qo'shing → G0–G4 → yangi fakt turlarini `fact_kinds` ga yozing →
agar yangi tur boshqa fanlarga ham tegishli bo'lsa, 7.3 bo'yicha qoidaga ko'taring → changelog.

### 7.1 Kutubxona inventari va nashr tahlili

PDF'lar repoda saqlanmaydi (U6), lekin ularning **faktik metama'lumoti** saqlanadi:
`content/library/books.json` — fan/sinf/nashr yili/nashr raqami/sahifa soni.

```bash
# barcha PDF'larni inventarga yozish (skanerlarda sarlavha sahifasini OCR qiladi)
python content/tools/book_library.py --root "C:/Users/Azamat/Desktop/Darsliklar" --ocr-missing
# yil/nashr ro'yxati va bitta fan bo'yicha filtr
python content/tools/book_library.py --list
python content/tools/book_library.py --list --subject matematika
# nashr yilini content/<fan>/books/<kitob>/source/metadata.json ga bog'lash
python content/tools/book_library.py --write-content-meta
# yangi nashrni oldingi nashr(lar) bilan taqqoslash
python content/tools/compare_book_editions.py --subject matematika --grade 5
python content/tools/compare_book_editions.py --subject tarix --grade 8 --all-previous
```

Qoidalar:

- Nashr yili **sarlavha sahifasi va kolofon**dan olinadi (birinchi 2 va oxirgi 2 bet);
  asosiy matndagi tarixiy yillar hisobga olinmaydi. Topilmasa — PDF yaratilgan yili
  `year_source=pdf_metadata`, `year_confidence=low` bilan (taxminiy) yoziladi.
- Kitobning `source/metadata.json` fayli `structure.json` ga `edition{year, edition}`
  bo'lib tushadi; `structure/index.json` da har kitob yili ko'rinadi.
- Taqqoslash `(part, kind)` bo'yicha guruhlanadi: `1-qism` va `2-qism` — nashr emas.
  Hisobot: bet/belgi farqi, bo'limlar diffi, matn o'xshashligi va (ikkala kitob
  tayyor bo'lsa) fakt/knowledge sonlari.

**Yangi imtihon kelganda tartib:** `certificate_kinds.json` → `ExamProgram` →
`--new-certificate` → bo'limlar sxemasi → fan `certificates` ro'yxati → test.

### 7.2 Kutubxona → `content/` sinxronizatsiyasi

Butun kutubxona (230 PDF, 31 fan) bir xil quvurdan o'tadi; qo'lda takrorlash yo'q.
Har bir kitob **o'z fanining oilasiga** mos faktlarga ajratiladi (3.5), shuning uchun
tarix matematikaga o'xshab qolmaydi.

```bash
# 1) qaysi kitoblar hali quvurda yo'q
python content/tools/sync_content.py --list
# 2) bitta fan yoki hammasini yig'ish (matn → metadata → faktlar → struktura)
python content/tools/sync_content.py --subject huquq
python content/tools/sync_content.py --all
python content/tools/sync_content.py --all --force        # matn ham qayta olinadi
# 3) profillarni diskdagi haqiqiy holatga keltirish (kitoblar, fakt turlari,
#    knowledge, yo'nalishlar, generatorlar, struktura, status, catalog, deviations)
python content/tools/sync_profiles.py
# 4) README'larni haqiqiy raqamlardan qayta yozish (qo'lda yozilganlari tegilmaydi)
python content/tools/sync_readmes.py --all
# 5) matn qatlami yaroqsiz (skan) kitoblarni OCR qilib quvurga qaytarish
python content/tools/ocr_blocked_books.py --list
python content/tools/ocr_blocked_books.py --all --install --dpi 150 --workers 2
# 6) hammasini bir buyruqda yangilash: graf -> struktura -> profil -> README -> validator
python content/tools/sync_all.py
```

Qoidalar:

- Kitob papkasi nomi `<sinf>-sinf-<fan>[-<qism>][-<nashr>]`; bir xil nomli yangi
  nashr `...-<yil>-<N>nashr` qo'shimchasi bilan alohida papkaga tushadi
  (`find_book_dir`/`unique_book_dir`), shuning uchun eski nashr ustiga yozilmaydi.
- Boshqa fanning kodi sarlavhada bo'lsa kitob o'sha fanga ketadi
  (`fizika/11-sinf-astronomiya.pdf` → `astronomiya`); qisqaroq kod to'qnashuv
  hisoblanmaydi (`jismoniy-tarbiya` ≠ `tarbiya`).
- Matn qatlami yaroqsiz kitob **bloklanadi**, bo'sh struktura yozilmaydi:
  `training.blocked = no_text_layer | glyph_cipher` (3.8). Bunday kitobni
  `ocr_blocked_books.py` tiklaydi: `ocr_pdf_book.py` bilan sahifama-sahifa OCR
  (`.ocr.txt`, `--resume` bilan davom etadi) → `clean_ocr.py` tozalaydi → tozalangan
  matn kitobning `source/<Nomi>.txt` i bo'ladi (eskisi `<Nomi>.raw.txt` ga o'tadi) →
  faktlar/struktura qayta yig'iladi. OCR — eng sekin qadam (sahifasiga ~2–8 s),
  shuning uchun kitoblar `--workers` bilan parallel olinadi, tartib esa
  **avval app katalogi fanlari, keyin eng qisqa kitoblar** (yarim qolgan ish emas,
  tugagan kitob ko'p bo'lsin), uzilishdan keyin `--resume` o'sha joydan davom etadi.
- **Avval sinab ko'rish:** `--probe 4` har kitobdan 4 betni OCR qilib `belgi/bet`
  hisoblaydi (`yaroqli` ≥200, `o'rtacha` ≥80, `yaroqsiz` <80) — 42 kitobdan 38 tasi
  1000+ belgi/bet berdi, ya'ni to'liq OCR arziydi. Faqat raqam/harf yoziladigan
  daftarlar tiklanmaydi: 300 dpi da ham matn chiqmadi
  (`matematika/1-sinf-matematika-daftari` 48 belgi/bet,
  `ona-tili/1-sinf-yozuv-daftari` 34 belgi/bet), shuning uchun ular
  `training.blocked=image_only_workbook` deb belgilanadi (3.8) va vosita ularni
  `--include-image-only` berilmaguncha o'tkazib yuboradi.
- App katalogida yo'q fanlar `PROFILE.json` da `catalog: false` bilan yoziladi:
  struktura va faktlar tayyor bo'ladi, lekin `catalog` testlari ulardan savol
  generatsiyasini talab qilmaydi.
- Oila bo'yicha yo'nalishlar `FAMILY_DIRECTIONS` dan olinadi (fan/voqea, asbob/material,
  qonun/kattalik, formula/masala, lug'at/grammatika, ko'rsatkich/qonun) — qo'lda
  yozilgan `directions` hech qachon ustidan yozilmaydi.

### 7.3 Kod arxitekturasi

Quvur vositalari **qatlamlarga** bo'lingan, va bu qatlamlar test bilan qo'riqlanadi
(to'liq izoh: [tools/ARCHITECTURE.md](./tools/ARCHITECTURE.md)):

```
CLI (adapter)  ->  domen qoidalari  ->  contentlib/ (primitivlar)
```

- **`contentlib/`** ? `paths`, `jsonio`, `pages`, `loader`, `pipeline`. Unda
  `print`/`exit`/`argparse` yo'q; hamma funksiya yo'lni argument sifatida oladi,
  shuning uchun vaqtinchalik papka bilan test qilinadi.
- **Domen qatlami** ? fan oilalari, arxetip/qamrov qoidalari (`SUBJECT_RULES`,
  `FAMILY_EXTRACTORS`, U10 hisobi). Yangi fan ? bu **ma'lumot** (`PROFILE.json`),
  kod o'zgarmaydi (U9).
- **CLI** ? faqat argumentlar, chiqish matni va exit code.

Qoidalar:

- **Bitta umumiylik ? bitta joyda.** `load_json`, `PAGE_MARK`, `SUBJECT_SKIP`
  kabi narsalar `contentlib` da; tool ichida nusxa ko'chirilmaydi
  (`test_contentlib.py` buni tekshiradi).
- **Yangi quvur qadami** ? `sync_all.py` dagi `build_steps()` ro'yxatiga
  `SubjectStep`/`BatchStep` qo'shish; mavjud qadamlar o'zgarmaydi (OCP).
- **Tool'lar bir-birini nom bilan chaqiradi** (`loader.call_tool`), import emas ?
  shuning uchun qadamni testda almashtirish oson.
- Har tool `main(argv) -> int` shartnomasini saqlaydi (testdan ham chaqiriladi).

---

## 8. Amaldagi amaliy qoidalar R1–R6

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

### R2. Skan (OCR) kitoblardan savol generatsiyasi fan turiga bog‘liq

- **`fizika`, `kimyo`** — formula fanlari: OCR belgilarni buzadi
  (`H2SO4` → `HOishqori`, `I1I`), shuning uchun bunday kitoblarda faqat faktlar
  va graf quriladi, **savol chiqmaydi**.
- **`biologiya`, `adabiyot`** — nasriy/she’riy matn: 150 dpi OCR o‘qiladigan
  matn beradi (asar nomi, muallif ismi, `N-§` sarlavhalari saqlanadi), shuning
  uchun OCR kitoblardan ham savol quriladi. Yozuvlarda `quality: "ocr"` belgisi
  qoladi — qaysi kitobdan olingani ko‘rinib turadi.

Majburiy istisno (barcha fanlar): `--include-ocr-seeds`.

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

### R6. Raqamli PDF suv belgisi va shrift artefaktlari

Agregator saytlardan olingan raqamli darsliklarda suv belgisi **matn** sifatida
chiziladi va so'z ichiga tushadi (`i//qtisodiyotining`, `b//archa`), ba'zi
kitoblarda esa shriftda ayrim harflar umuman yo'q (`(cid:3444)` → `i`).

- **G0:** `pdf_to_text.py --drop-watermark` ishlatiladi — katta (≥20 pt)
  dekorativ gliflar hamda `testmakon.uz · bepul darsliklar` qatori tashlanadi.
- **G0 (til fanlari):** `--repair-glyphs` qo'shimcha ravishda bir xil
  koordinatada ikki marta chizilgan false-bold gliflarni (`2200--mmaasshhqq`)
  va ligatura ichidagi soxta bo'shliqni (`grafi ka`) olib tashlaydi.
- **G3:** qolgan artefaktlar (`(cid:N)`, yumshoq defis, kirill ko'rinishidagi
  lotin harflari, shrift ToUnicode xatosi: `ñ→c`, `ð→p`, `Ò→T`, `Õ→X`) ekstraktorda `fix_artifacts()` bilan tiklanadi; manba PDF
  qayta yozilmaydi.
- Tuzatishlar fan profilining `quality.notes` ida qayd etiladi, `evidence` va
  savol matni **tuzatilgan** matndan olinadi.

Holat (2026-11): barcha geografiya darsliklari shu rejimda o'qildi; 8-sinfda
`(cid:3444)` va kirill homogliflari, 6-sinfda `(cid:39)` (`→`), 5-sinfda
yumshoq defis uchradi. Ona tili darsliklari (5–11-sinf) `--repair-glyphs` bilan
o'qildi: 6–9-sinf shrift xatosi `fix_artifacts()` da tuzatiladi, 11-sinfda
urg'u belgilari (`diréktor`) olib tashlanadi.

---

## 9. Changelog

| Versiya | Sana | O'zgarish |
|---|---|---|
| 2.8.0 | 2026-11-25 | **Butun kutubxona fanlar bo'yicha strukturalandi** (230 PDF → 31 fan, 219 kitob): `extract_structural_facts.py` da 6 domen oilasi (`problem`, `language`, `science`, `humanities`, `arts`, `economics`) va har oila uchun alohida fakt turlari — tarix matematikaga o'xshamaydi. `build_knowledge_graph.py` da oila/language/problem shoxobchalari entity/relation/seed qurishi. Yangi vositalar: `sync_content.py` (matn → metadata → faktlar → struktura, bloklangan kitob manifesti, nashr bo'yicha papka), `sync_profiles.py` (profillarni diskdagi holatga keltirish), `sync_readmes.py`, `sync_all.py` (graf → struktura → profil → README → validator), `ocr_blocked_books.py` (skan kitoblarni OCR qilib quvurga qaytarish). U10 qamrovi `text_page_coverage` va `section_coverage` bilan baholanadi (rasmli kitob, `chapter_files`), qamrov/fakt-turi kamchiligi **sifat qarzi**ga aylandi, matni yo'q (OCR), glif-kod (`glyph_cipher`) va faqat rasm/raqam (`image_only_workbook`) kitoblar `training.blocked` bilan ajratildi. `catalog: false` — faqat kutubxona fanlari. |
| 2.9.0 | 2026-11-27 | **Kod arxitekturasi**: umumiy primitivlar `content/tools/contentlib/` ga yig'ildi (`paths`, `jsonio`, `pages`, `loader`, `pipeline`) ? `load_json` 5 joydan, `SUBJECT_SKIP` 4 joydan, `PAGE_MARK` 4 joydan bittaga tushdi. `sync_all.py` qadamlar ro'yxatiga o'tdi (`SubjectStep`/`BatchStep`), yangi bosqich qo'shish bitta satr. `content/tools/ARCHITECTURE.md` (qatlamlar, kengaytirish nuqtalari) va `test_contentlib.py` (13 test + arxitektura qo'riqchisi). |
| 3.0.0 | 2026-11-28 | **Ishlab chiqarish quvuri + darslik mavzusiga qat'iy bog'langan generatorlar**: `content/tools/production/` — `status`/`run`/`resume`/`audit`/`run-all`/`approve` CLI, bajarish birligi (unit) kesimida atomik checkpoint (`content/batches/PRODUCTION_STATE.json`), 4 ta halol hisoblagich (candidate → verified → approved → released, faqat oxirgisi 3 mln ga kiradi), muharrir tasdig'i alohida fayl bilan (kod o'zi VERIFIED qilmaydi), fan+sinf bo'yicha `.jsonl.xz` shardlar (bir marta yoziladi, sha256 manifestda), batchlararo `item_key` indeksi, manba qamrovi bo'shlig'ida to'xtash. `itemgen/curriculum.py` — `TopicPin` (kitob + mavzu nomi + sahifa oralig'i), `Case` (yo'nalish), iqtibos faqat shu mavzu sahifalaridan, javob uch marta (builder, teg, matn) tekshiriladi, chalg'ituvchilar e'lon qilingan xato modeli bilan qayta hisoblanadi. Matematika 5-sinf uchun 6 oila: `matematika-25..30` (harakat, yuza, yuz birliklari, hajm, o'nli kasrlar, perimetr) — generatorlar registriga `curriculum_pinned` qo'shildi. |
| 2.8.1 | 2026-11-26 | **42 bloklangan kitob OCR bilan qaytarildi**: `ocr_blocked_books.py` 38 kitobni to'liq OCR qilib manba qildi (`.ocr.txt` → `clean_ocr` → `<Nomi>.txt`, eskisi `<Nomi>.raw.txt`), `--probe` bilan avval arziydimi tekshirildi, `--skip`/`image_only_workbook` bilan 2 ta daftar manba emas deb belgilandi. Fakt ekstraktori imprint/kolontitul qatorlarini va raqamli "so'zlarni" tashlab yuboradi (`is_imprint`, `plausible_word`). Natija: 212 tayyor kitob, 193 232 fakt, 103 293 entity, 10 076 seed. |
| 2.7.0 | 2026-11-25 | **Kutubxona inventari va nashr tahlili**: `book_library.py` 230 PDF dan nashr yili/nashr raqamini oladi (`content/library/books.json`, skanerlarda OCR), `compare_book_editions.py` yangi nashrni oldingi nashr bilan taqqoslaydi (bet/bo'lim/matn/fakt). `source/metadata.json` → `structure.json` dagi `edition` bloki. |
| 2.6.0 | 2026-11-25 | **Matematika, informatika, ingliz tili, rus tili quvurga qo'shildi** (27 darslik): yangi generic ekstraktor `extract_structural_facts.py`, `build_knowledge_graph.py` da `problem_solving` va `skill_language` shoxobchalari (entity/relation/seed). G4 endi bu fanlarda ham bajariladi. Glif-kod manbalar uchun qo'riqchi: `control_ratio > 2%` → OCR talab, kitob `training.blocked=glyph_cipher` (5-sinf ingliz tili). Ta'rif termini va minglik ajratgichli birlik ekstraktsiyasi tuzatildi. |
| 2.5.0 | 2026-11-22 | **U10 — kitob data strukturasi**: har bir kitob arxetipiga mos `structure/structure.json` + `structure/chunks.jsonl` ga bo'linadi (qamrov, `char_start..char_end`, fakt teglari, keywordlar), fan bo'yicha `structure/index.json` yig'iladi. Yangi registr `content/schema/book_structure.json`, yangi vosita `build_book_structure.py`, G4b darvozasi. Maqsad: AI training, deep thinking va internet-research uchun tekshiriladigan manba formati. Geografiya: 313 chunk, qamrov 82–95%. |
| 2.4.0 | 2026-11-22 | **Ona tili quvurga qo'shildi** (5–11-sinf, 7 darslik): `extract_ona_tili_facts.py` (7 fakt turi), `pdf_to_text.py --repair-glyphs`, `seed_templates` (614 seed). `skill_language` arxetipi darslik manbasida (`deviations`), R6 shrift/ligatura artefaktlariga kengaytirildi. |
| 2.3.0 | 2026-11-22 | **Geografiya quvurga qo'shildi** (5–10-sinf, 6 darslik): `extract_geography_facts.py` (14 fakt turi, PDF jadval qatorlari), `data_interpretation` amaliyoti — 7 yo'nalish, `map_table` generatori. `pdf_to_text.py --drop-watermark` qo'shildi; yangi **R6** (suv belgisi va shrift artefaktlari). Geografiya `questions`, 9 savol shabloni (7 yo'nalishning hammasi savol beradi). |
| 2.2.0 | 2026-11-21 | **Arxetip tizimi**: fan turlari (`content/schema/archetypes.json`), generatorlar registri, manba siyosatlari (`textbook`/`spec`/`original`), sertifikat turlari registri, U9, `deviations`, `--new-subject` / `--new-certificate` / `--coverage`. Barcha 11 katalog faniga profil. |
| 2.2.0 | 2026-11-21 | 3 ta skan kitob OCR qilindi (8-sinf adabiyot, 6-sinf botanika, 8-sinf odam va salomatligi) — barcha 15 kitob quvurda. R2 fan turiga bog'landi: `fizika`/`kimyo` OCR kitoblardan savol qurmaydi, `biologiya`/`adabiyot` quradi. `ocr_pdf_book.py` ga `--resume` va sahifama-sahifa yozish qo'shildi. Savollar: biologiya 1 092, adabiyot 530. Testlar: 187. |
| 2.1.0 | 2026-11-21 | Biologiya (22 fakt turi, 1 658 obyekt, 744 savol) va adabiyot (15 fakt turi, 2 272 obyekt, 460 savol) quvurga qo'shildi: `extract_biology_facts.py`, `extract_literature_facts.py`, `biologiya/reference/vitamins.json`, `adabiyot/reference/{genres,prosody}.json`. R1 ma'lumotnoma qoidasi vitamin/janr/nazm uchun ham amal qiladi. Testlar: 174. |
| 2.0.0 | 2026-11-21 | Global shartnoma: U1–U8 invariants, fan/sertifikat profillari, status sikli, sifat darvozalari, o'zgartirish protokoli. R1–R5 saqlandi. `validate_structure.py` + testlar qo'shildi. |
| 1.0.0 | 2026-11 | R1–R5 amaliyotdan yozildi (kimyo/tarix quvuri). |
