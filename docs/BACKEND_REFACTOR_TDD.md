# Backend modernization: TDD, Clean Architecture and SOLID

## Current state (audit started 2026-11-29)

The repository **already has** `domain/`, `application/`, `data/`,
`presentation/http/`, `infrastructure/`, and `catalog/tests/`.
It also carries the legacy `api/` Django REST v1 interface. This is a
**strangler migration**, not a greenfield rewrite: Android clients may depend
on existing JSON fields, routes, response codes and ordering.

Concrete findings from the initial audit:

1. `api/views.py` is a ~25 KB legacy DRF controller containing routing,
   filtering, orchestration and HTTP cache handling in one module.
2. `application/assessment/subject_tickets.py` used to own verification,
   source checks, deduplication and randomized selection together.
3. Both `api/views.py::_etag_response` and
   `presentation/http/caching.py::etag_response` implement similar ETag
   behavior. **Do not delete either until endpoint-level compatibility tests
   confirm exact response parity.**
4. `catalog/tests/test_architecture.py` already guards against outer-layer
   imports in `domain/` and `application/`. Preserve and strengthen it.
5. History's legacy bank and API are operational constraints, not cleanup
   targets. Preserve history content, migrations, IDs and v1 routes.

## Completed vertical slice

**Subject tickets:** `domain/assessment/subject_ticket_policy.py` now owns
framework-free review status, source, MCQ structural eligibility and exact
filtering. `application/assessment/subject_tickets.py` orchestrates seeded
sampling and deduplication while preserving the public
`build_subject_ticket(items, request)` contract and `NON_HISTORY` alias.

**Safety contract:** a record with conflicting review statuses, a boolean
answer index, repeated options, a missing source page or an unrelated topic
cannot be used in a verified ticket. The policy does **not** independently
prove the mathematical or scientific truth of a supplied answer.

**Tests (written first):**

- `catalog.tests.test_subject_tickets` — compatibility + new failure modes.
- `catalog.tests.test_subject_ticket_policy` — pure domain eligibility.
- `catalog.tests.test_architecture` — dependency direction.

## Dependency rules

```text
presentation/http (REST input, serialization)
        |
        v
application (use cases, transactions, orchestration) --> domain (policy, ports)
        ^                                             ^
        |                                             |
data adapters (Django ORM, external provider clients) -+
        ^
        |
infrastructure/container (composition root)
```

- **S:** one source of truth for each policy, use case or adapter.
- **O:** add subject policies through the domain contract rather than modifying
  each controller.
- **L:** adapters must honor domain port contracts and ordering.
- **I:** narrowly scoped `Protocol` interfaces for readers and writers.
- **D:** application accepts interfaces; adapters are created outside it.

## Incremental migration plan and acceptance gates

1. **Baseline:** capture URL inventory, Android payload samples, Django
   migrations, question bank counts, response latency and production error
   rates. No deletion before this baseline exists.
2. **Characterization tests:** pin the API's response shape, authorization,
   ETag/304, pagination, caching, grade/book/topic/direction selectors,
   correct-answer visibility and source metadata.
3. **Domain extraction:** pure validation, dedup, ticket constraints and
   answer/explanation provenance. Add unit tests before each extraction.
4. **Application extraction:** use cases for question discovery, ticket
   assembly, answer checking, progress and adaptive learning. No ORM/HTTP
   imports in inner layers.
5. **Adapter migration:** move ORM reads/writes behind repositories; use
   select_related/prefetch where justified by measured query counts.
6. **Presentation:** thin versioned views and serializers. Protect v1 while
   introducing v2 endpoints only where required.
7. **Dead-code removal:** run repository reference search, URL/import search,
   tests, migrations and production telemetry. Remove code **only when**
   unreachable and verified unused; migrations and data-management scripts
   must be treated as compatibility assets.
8. **Release:** require passing tests, schema/Android contract parity and
   representative bank snapshots before merging each batch.

## Development and test commands

```bash
python -m pip install -r requirements.txt
python manage.py check
python manage.py test \
  catalog.tests.test_architecture \
  catalog.tests.test_subject_ticket_policy \
  catalog.tests.test_subject_tickets
```

Do not claim test success unless the commands actually pass. No test runner or
production database verification was available during this connector-only
refactor; CI is needed to confirm it.

## English code documentation standard

- Short module docstrings explain **responsibility and allowed dependencies**.
- Public policy and use case classes describe invariants, not implementation
  trivia.
- Comments explain **why** a decision was made (e.g. fail-closed verification,
  strict source metadata, legacy parity), not what a self-explanatory line does.
- Never comment out unused code as a substitute for deletion.
- Prefer type hints, descriptive names, parameterized tests and small
  components to oversized documentation blocks.

## Out of scope for the first slice

No changes to History bank, Django migrations, URLs, API serializers or Android
request contracts; no assertion that all 30 subject generators are ready.
