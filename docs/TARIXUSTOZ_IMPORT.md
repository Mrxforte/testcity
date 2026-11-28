# TarixUstoz → TestCity historical question bank sync

## Source and ownership
- Source repository: `Mrxforte/TarixUstoz`, historical backend under `testcity/`.
- Target repository: `Mrxforte/testcity`, root Django backend.
- Existing identical archives: `content/tarix/banks/*.ndjson.xz`.
- Manifest: `content/tarix/banks/manifest.json`.
- Declared archive size: 11 textbooks × 100,000 rows = **1,100,000 archived questions**.
- This is **not** a claim that 1,100,000 valid records are present in production PostgreSQL.

## Why no file copy is necessary
The target repository already tracks the 11 source archive blobs and their manifest.
The missing operation (if the target database has not already been initialized) is
loading them into its Django `Question` / `Topic` tables.

## First run: target database only
Run in the deployed TestCity backend directory with the correct Django settings
and database connection. Before large imports, create and test a database backup.

```bash
python manage.py migrate
python manage.py sync_tarixustoz_banks --dry-run
python manage.py sync_tarixustoz_banks --book 7-sinf_Jahon_tarixi
python manage.py audit_tarixustoz_import --sample 200
```

After checking the single-book result, import all remaining books:

```bash
python manage.py sync_tarixustoz_banks
python manage.py audit_tarixustoz_import --sample 200 --strict
python manage.py refresh_direction_counts
```

The importer validates the archive SHA-256 and declared record count before
modifying data; it requires the corresponding textbook topic structure.

## Safety and recovery
- **No destructive replacement**: this workflow never passes `--replace`.
- **Idempotent by legacy content_hash**: existing bank rows are skipped.
- Incomplete books can resume if their existing rows have matching source IDs.
- A book transaction rolls back if its final stored count differs from its manifest.
- If existing rows differ from the bank or a book already has too many records, the
  command stops rather than deleting or overwriting unrelated questions.
- `--dry-run` does not perform any database writes.
- Re-running `sync_tarixustoz_banks` should not add previously imported rows.

**Do not** run `restore_content --force` for migration: the legacy restore
path uses replacement logic and can delete preexisting questions.

## Production checks
- Check `GET /api/questions/` with the supported grade and subject filters.
- Check book/topic APIs: `GET /api/books/` and `GET /api/topics/`.
- Confirm Android TestCity's subject mapping for `Tarix` covers
  `Qadimgi dunyo tarixi`, `Jahon tarixi` and `O'zbekiston tarixi`.
- Confirm requested grade/topic and quiz endpoints return actual imported items.
- Archive checksum validates file integrity, **not historical factual accuracy**:
  perform a separate sample editorial quality audit.

## Other subjects
Only after History is persisted and the Android flow reads it correctly, pilot
one other subject (for example mathematics) using its own source-grounded
generators and `import_generated_items`. Do not copy History templates into
math, chemistry, languages or other subjects.
