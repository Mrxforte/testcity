# Matematika — reja holatida

Fan app katalogida bor (`matematika`) va `milliy-sertifikat-matematika` dasturi
e'lon qilingan, lekin **kontent hali yo'q**: darslik PDF berilmagan.

Profil: [PROFILE.json](./PROFILE.json) — `status: planned`.

## Keyingi qadamlar (RULES.md 5-bo'lim)

1. Darslik PDF → `python content/tools/pdf_to_text.py --pdf <pdf> --subject matematika`
2. `extract_mavzu_book.py` → `source/topics.json`
3. `fact_kinds` ni aniqlang (masalan: `definition`, `formula`, `theorem`,
   `problem`, `property`, `figure`, `table`, `scientist`, `history`) va ekstraktor yozing.
4. `directions` ni belgilang (masalan: `ALGEBRA`, `GEOMETRY`, `FUNCTION`,
   `PROBABILITY`, `CALCULATION`).
5. `build_knowledge_graph.py --subject matematika` → `knowledge/seeds.jsonl`
6. `python content/tools/validate_structure.py --subject matematika` — 0 xato.

Fan `active` bo'lishi uchun sertifikat dasturi bo'limlari (`test` 70, `amaliy` 30)
bilan mos savol manbasi va barcha sifat darvozalari yopilgan bo'lishi kerak.
