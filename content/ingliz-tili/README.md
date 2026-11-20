# Ingliz tili — kontent

Profil: [PROFILE.json](./PROFILE.json). Qoidalar: [RULES.md](../RULES.md).

## Arxetip

`skill_language` — Tinglash/o'qish/yozish/gapirish. Darslik o'rniga CEFR deskriptori va grammatika sillabusi (spec).

- Manba siyosati: `spec` (Rasmiy spetsifikatsiya / sillabus) — Darslik o'rniga rasmiy hujjat ko'rsatiladi: CEFR deskriptori, DTS bandi, sillabus bo'limi (spec_ref).
- Tavsiya etilgan fakt turlari: grammar_rule, lexis, passage, dialogue, descriptor, task, pronunciation
- Tavsiya etilgan generatorlar: passage_comprehension, skill_task
- Sifat tekshiruvlari: answer_in_options, unique_options, option_length_balance, skill_coverage

## Holat

`status: planned` — kontent hali yo'q. Keyingi qadamlar RULES.md 5-bo'limda:
PDF -> `source/` -> `facts/` -> `knowledge/` -> `validate_structure.py`.
