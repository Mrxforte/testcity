# Live external exam source adapters (v2)

These endpoints are **uncached** and do not create IELTS/TOEFL mock exams by themselves.
The app must use its existing JWT authentication.

## Endpoints

- `GET /api/v2/external-exams/providers/`
- `GET /api/v2/external-exams/sources/word_atlas/?level=B2&limit=10&offset=0`
- `GET /api/v2/external-exams/sources/squad/?limit=10&offset=0`
- `GET /api/v2/external-exams/sources/openvlt/`
- `GET /api/v2/external-exams/sources/common_voice/`
- `GET /api/v2/external-exams/sources/librispeech/`

Each response has `provider`, `kind`, and `results`; some include `license`,
`total`, `source`, `archives`, or `requires_credentials`.
The auth and URL format of the existing v1 API are unchanged.

## Provider behavior and limitations

| Provider | Live response | Caveat |
|---|---|---|
| Word Atlas | GitHub-hosted JSON vocabulary entries | Entire JSON is downloaded on every request; not IELTS questions; credit **Word Atlas contributors（词光）**, CC BY 4.0 |
| SQuAD | Hugging Face dataset viewer `rows` | Reading QA, not an IELTS passage; CC BY-SA 4.0; verify derived-content obligations |
| OpenVLT | GitHub repository metadata | MIT software; **no verified public questions endpoint** |
| Common Voice | Access requirements and official source | Releases 23+ require Mozilla Data Collective account and dataset terms; no anonymous clip API |
| LibriSpeech | Official OpenSLR archive download URLs | CC BY 4.0 audio archives; not an individual clip/question API |

Do not feed these outputs into official IELTS/TOEFL scoring or badge them as
real examination questions. A later separate generator and assessment module must
build and validate original exercises. Never distribute Common Voice content
without checking Mozilla Data Collective permissions.

## Safety

- Providers use hardcoded allowlisted hosts (no user-controlled URL / SSRF).
- HTTP timeout, response-size cap, no redirects, input validation, and authenticated routes.
- No caching or question persistence is introduced by this change.
- Before public release, add per-user rate limits and upstream availability monitoring.
- Large Word Atlas JSON fetches per request are costly; this is temporary for the
  requested cache-free pilot.

## Tests

```bash
python manage.py check
python manage.py test catalog.tests.test_external_exam_sources
```

Network interactions in contract tests are mocked. For genuine live smoke
verification use authenticated endpoints on a staging deployment and verify
Word Atlas and SQuAD responses independently; never interpret mocked tests as
proof the upstream service is online.
