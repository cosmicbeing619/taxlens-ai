# Code Summary - u2-tax-rag-api

Stories: US1.1, US2.1, US3.1, US4.1, US5.1, US7.1. All 17 plan steps are complete; `make check` passes.

## Files created

Application source (workspace root):

| Path | Purpose |
|---|---|
| `u2_api/__init__.py` | Package identity and version |
| `u2_api/config.py` | Environment settings (`LOCAL_LLM_BASE_URL`, `LOCAL_QWEN_MODEL`, `LOCAL_EMBEDDING_MODEL`, DB path) and the loopback refusal |
| `u2_api/errors.py` | `ApiErrorCode` (the nine contract codes) and `ApiException` |
| `u2_api/models.py` | Entities from entities.md (CalculationResult, TaxBucket, YoYDiff, BracketDelta, DocumentChunk, EmbeddingRecord, ConversationTurn, ToolCall, Citation, ApiError) plus Contract 2 DTOs; strict `Money` and boundary `InputMoney` |
| `u2_api/engine.py` | BR2.1-BR2.5: Decimal money helpers, `calculate_tax`, `yoy_diff`, marginal/effective rates, bucket reconciliation |
| `u2_api/store.py` | SQLite persistence port (WAL, idempotent migrations, transactional replace), chunks + FTS5 + sqlite-vec, turns/tool calls/citations |
| `u2_api/retrieval.py` | BR2.6/BR2.6b: chunker, embedding through the model port, FTS + vector queries, RRF (k=60), relevance floor, top-5 |
| `u2_api/copilot.py` | BR2.7-BR2.10/BR2.13: data-framed prompt, calculate_tax tool, two-iteration loop, citation check, abstention, 4-turn memory |
| `u2_api/model_client.py` | Contract 3: the local OpenAI-compatible client (httpx, 60 s/30 s timeouts, one retry, typed errors) |
| `u2_api/main.py` | FastAPI composition root: request-id middleware, CORS, single-request semaphore, all routes, Error-envelope handlers, JSON logging |

Project configuration: `pyproject.toml` (fastapi, uvicorn, httpx, sqlite-vec, python-multipart; ruff, black, mypy strict over both packages; pytest over both suites; eval/benchmark markers; coverage), `requirements.txt` (uv-compiled, pinned with hashes), `Makefile` (`install`, `check`, `lint`, `format`, `typecheck`, `test`, `test-u1`, `test-u2`, `serve`).

Tests:

| Path | Purpose |
|---|---|
| `tests_u2/__init__.py` | Makes the suite a package |
| `tests_u2/conftest.py` | Fixtures: migrated temp store, fake model, fake U1 pipeline, sample slab set, TestClient app |
| `tests_u2/helpers.py` | Shared doubles (model, pipeline), mockup slab sets and reply builders |
| `tests_u2/test_models.py` | Required fields, enums, float rejection in money fields, chunk bounds, history limit, error envelope |
| `tests_u2/test_store.py` | Migration idempotency, replace transaction and rollback, FTS + vector reads, re-index, turns/citations, second-connection durability |
| `tests_u2/test_engine.py` | Mockup golden case ($120,000 -> $17,760, 14.8%, 22%), exact boundary, below-deduction, zero/negative income, reconciliation, YoY, half-up display, import guard, p95 benchmark |
| `tests_u2/test_retrieval.py` | Chunk bounds, RRF scores, deterministic order, tie-break, floor, re-index replacement, embedding-count mismatch |
| `tests_u2/test_copilot.py` | Tool path, uncited number, no sources, 4-history limit, reset, injection framing, invalid args, forced third reply, unknown tool, missing slabs, seed-vs-persisted history, citations, model outage |
| `tests_u2/test_api.py` | Every endpoint plus 413/409/422/429/500/503/504/404 envelopes, CORS, request id, loopback refusal, settings |
| `tests_u2/test_integration.py` | Upload -> slabs -> simulate -> chat -> diff, restart persistence, LocalModelClient retries/timeouts/typing |

## Key implementation decisions

- **Test-after, layer by layer**: models and their tests, then the store and
  its tests, then the engine, retrieval and copilot with theirs, then the API
  and integration tests, using the exact unit-scoped command from
  `unit-test-instructions.md`.
- **U1's schema is imported, never redefined**: `FilingStatus`, `SlabSet`,
  `TaxBracket`, `TaxDocument`, the ports and the typed errors come from
  `u1_extraction`. `Store` satisfies `PersistencePort` structurally.
- **Decimal end to end**: domain models refuse a float in any money field
  (`Money`); U1's float `SlabSet` is unwrapped once with `Decimal(str(value))`;
  the engine never quantizes, and `round_display` applies half-up cents only
  when a response is assembled. DTOs serialize Decimal as a JSON number.
- **Reconciliation is an invariant**: the engine sums bucket widths and taxes
  and raises `ReconciliationError` (a 500 with its reason) instead of ever
  returning a figure that does not tile.
- **Mockup golden case**: the mockup's own comment (`12,000@10% +
  39,000@12% + 54,000@22% = $17,760`) is the test's bracket data, so the
  headline numbers are reproduced exactly.
- **One connection, WAL, transactional writes**: each multi-row write is a
  single `with connection` block; a failed replace rolls back to the previous
  slab set, which the rollback test proves with a duplicate bracket id.
- **sqlite-vec as a `vec0` table**: `chunk_id TEXT PRIMARY KEY` with
  `distance_metric=cosine`, so cosine similarity is `1 - distance`; `chunks_fts`
  is a regular FTS5 table kept in the same transaction as `chunks`.
- **RRF ties are deterministic**: scores sort by `(-score, chunk_id)`; the
  relevance floor keeps a chunk only when cosine >= 0.5 or it matched FTS.
- **The copilot cannot do arithmetic**: the only tool is `calculate_tax`
  backed by the same engine; every number in an answer must appear in a tool
  result or in a retrieved chunk, else the abstention replaces it. Document
  text is wrapped in `<document source="year page">` and the system prompt
  declares it data.
- **One request at a time**: an `asyncio.Semaphore(1)` middleware returns 429
  with `Retry-After` when held; the request-id middleware is outermost and
  stamps `X-Request-ID` plus one JSON log line per request.
- **Errors are one envelope**: a handler per exception family renders
  `{code, message, detail?}`; FastAPI validation errors are mapped to
  `VALIDATION_ERROR`, and no traceback ever reaches the body.
- **Loopback or refuse**: `LOCAL_LLM_BASE_URL`'s host must be `localhost`,
  `127.0.0.1`, `::1` (or resolve only to loopback) or `create_app` raises
  `ConfigError`; the only HTTP target in the package is that base URL.

## Test coverage summary

Command: `pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q`

- 116 tests pass; total coverage 90.84% line+branch (floor 80%).
- Per module: `errors.py` 100%, `__init__.py` 100%, `engine.py` 94%,
  `store.py` 92%, `copilot.py` 91%, `main.py` 91%, `models.py` 90%,
  `retrieval.py` 90%, `config.py` 89%, `model_client.py` 84%.
- `make check` also passes `ruff check .`, `black --check .`, strict
  `mypy u1_extraction u2_api`, and the U1 suite (92.63%, unchanged and green).

## Tests written but not executed in this stage

None. Every test in the suite ran locally.

## Deviations from the plan

- `u2_api/model_client.py` was added: the logical-components design names a
  `model_client` component and Contract 3 needs a concrete implementation of
  U1's `ModelClientPort`; the plan's step list did not enumerate the file.
- `Settings.embedding_dimensions` (`LOCAL_EMBEDDING_DIMENSIONS`, default 768)
  was added because a sqlite-vec `vec0` table needs a fixed vector width; the
  plan named only four config values.
- `tests_u2/helpers.py` was added beside `conftest.py` so the doubles and
  sample data are importable by every test module (mirroring U1's suite).
- `requirements.txt` was regenerated with `uv pip compile pyproject.toml
  --extra dev --generate-hashes`; fastapi, uvicorn, httpx, sqlite-vec and
  python-multipart were installed into the project `.venv` so the checks run.
- The package's `.venv` is environment, not application source, and is not
  listed in `source-manifest.json`.
- `make serve` starts uvicorn with `--factory` (`create_app`), so importing
  `u2_api.main` never opens a database.

## Issues

- The bundled sample PDFs are still absent (U1's note), so `POST /documents`
  with `sample=true` returns the 422 refusal until they are dropped into
  `u1_extraction/assets/`; the trigger and error mapping are implemented and
  tested with a stubbed asset path.
- Contract 2 exposes no reset endpoint, so `Copilot.reset()` (AC5.1.6's
  "Reset clears the conversation") is implemented and unit-tested but not
  reachable over HTTP; U3 will need one added to the contract.
- The `eval` marker (15-query golden suite) is configured but no golden
  dataset exists in this workspace yet; the `benchmark` marker carries the
  NFR1.1 p95 test.
- The sqlite-vec table width is fixed at migration time; changing the embedding
  model to a different dimension needs a fresh database or a matching
  `LOCAL_EMBEDDING_DIMENSIONS`.

## Next Steps

- Build and Test on U2 (`make check`), then U3 generates its TypeScript types
  from Contract 2 and builds the split-pane UI.
- Add the bundled sample PDFs and a golden eval dataset when they are available.
