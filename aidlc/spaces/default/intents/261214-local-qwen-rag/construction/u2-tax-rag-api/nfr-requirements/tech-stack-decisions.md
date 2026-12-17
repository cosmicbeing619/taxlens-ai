# Tech Stack Decisions - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

| Area | Choice | Rationale | Alternative rejected |
|---|---|---|---|
| Language | Python 3.11+ | U1 is Python; one language across backend | Node/TS (would duplicate the extraction stack) |
| Web framework | FastAPI + Uvicorn | OpenAPI generation (Contract 2), Pydantic integration, async | Flask (no typed models/OpenAPI), Django (too heavy) |
| Models | Pydantic v2 | Contract 1/2 types, validation at the boundary | dataclasses |
| DB | SQLite + sqlite-vec + FTS5 | One local file, vector + BM25 in one engine | LanceDB (kept as an alternative; SQLite chosen at Q2) |
| HTTP client | httpx | Timeouts and retry; OpenAI-compatible calls | requests (no async) |
| Tests | pytest + coverage | Team-affirmed | unittest |
| Lint/format/types | Ruff, Black, mypy | Team-affirmed | flake8 |
| Embeddings | LOCAL_EMBEDDING_MODEL via the model client | Local-only | cloud APIs (forbidden) |

## Derived Quality Requirements

- **NFR2.1** Exact Decimal tax math with reconciled buckets and golden calculator cases (from BR2.1, BR2.4).
- **NFR3.1** 80% line + branch coverage and the 15-query golden eval in make check.
- **NFR7.1** Ruff + Black clean.
- **NFR7.2** mypy strict clean.

## Assumptions & Open Questions

None.
