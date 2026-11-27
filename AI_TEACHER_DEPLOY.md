# AI Teacher deployment

Use a staging database and backup before migrating. PostgreSQL must have pgvector installed and the migration/indexing role must be authorized to create the extension.

Environment:
- DJANGO_CACHE_BACKEND=redis
- REDIS_URL (private Redis connection URL)
- TEACHER_CACHE_ENABLED=1 (only for non-personal textbook questions)
- TEACHER_CONTENT_VERSION (increment on content changes)
- GEMINI_API_KEY (server secret)
- GEMINI_MODEL (supported generation model)
- TEACHER_EMBEDDING_MODEL (supported 768-dimensional embedding model)
- TEACHER_SEMANTIC_ENABLED=1 (only after indexing)

Run:
```sh
python manage.py check
python manage.py migrate
python manage.py test api.test_teacher_contract
python manage.py index_teacher --limit 10
python manage.py index_teacher
python manage.py check --deploy
```

Verify retrieval per subject, authentication, rate limiting, cache sharing and camera uploads on staging before production. Indexing processes existing chunks, not unimported PDFs. Embedding requests may incur costs. Disable semantic retrieval for rollback; keyword retrieval remains available.
