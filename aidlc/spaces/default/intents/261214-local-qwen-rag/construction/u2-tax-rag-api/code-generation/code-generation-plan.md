# Code Generation Plan - u2-tax-rag-api

Stories: US1.1 (upload), US2.1 (API), US3.1, US4.1 (API), US5.1 (service), US7.1 | Kind: service | Directory: `u2-tax-rag-api` (code at workspace root under `u2_api/`)

## Story to Step Traceability

| Story | Steps |
|---|---|
| US1.1 | 13, 14 |
| US2.1 | 5, 7, 13 |
| US3.1 | 7, 8, 11, 12 |
| US4.1 | 7, 13, 14 |
| US5.1 | 9, 10, 11, 12 |
| US7.1 | 1, 13, 16 |

## Steps

- [x] 1. Project skeleton and production configuration: `u2_api/__init__.py`, `u2_api/config.py` (reads LOCAL_LLM_BASE_URL with the loopback check, LOCAL_QWEN_MODEL, LOCAL_EMBEDDING_MODEL, DB path), extend `pyproject.toml` (fastapi, uvicorn, httpx, sqlite-vec), `Makefile` targets, `requirements.txt` update.
- [x] 2. Bootstrap the test runner: `tests_u2/conftest.py` with fixtures (TestClient app, temp SQLite, fake model client, fake U1 pipeline).
- [x] 3. Data model (`u2_api/models.py`, source: entities.md + Contract 2): `CalculationResult` (calc_id, income, filing_status, tax_year, deduction, taxable_income, tax, effective_rate, marginal_rate, buckets), `TaxBucket` (calc_id, rate_pct, lower, upper, in_bucket, owed), `YoYDiff` (diff_id, prior_year, uploaded_year, filing_status, deduction_delta, brackets), `BracketDelta` (diff_id, rate_pct, threshold_delta), `DocumentChunk` (chunk_id, document_id, tax_year, page, section_title, text), `EmbeddingRecord` (embedding_id, chunk_id, model_name, dimensions), `ConversationTurn` (turn_id, role, content, tool_calls, created_at), `ToolCall` (turn_id, name, args, result), `Citation` (citation_id, turn_id, doc_year, page, target_row), `ApiError` (code, message, detail). `u2_api/errors.py`: ApiErrorCode enum (MODEL_UNAVAILABLE, MODEL_TIMEOUT, PERSISTENCE_ERROR, VALIDATION_ERROR, NOT_FOUND, TOO_MANY_REQUESTS, PAYLOAD_TOO_LARGE, CONFLICT, EXTRACTION_REFUSED).
- [x] 4. Data model tests (`tests_u2/test_models.py`): required fields, enum values, Decimal rejection of floats, error envelope shape.
- [x] 5. Storage (`u2_api/store.py`): SQLite connection with WAL, idempotent migrations creating `slab_sets`, `brackets`, `chunks`, `embeddings` (sqlite-vec virtual table), `chunks_fts` (FTS5), `turns`, `citations`, `tool_calls`; typed repository methods; transactional replace of a slab set (BR2.11/BR2.12 persistence side).
- [x] 6. Storage tests (`tests_u2/test_store.py`): migration idempotency, replace transaction, rollback on error, FTS + vector insert/read, restart durability.
- [x] 7. Tax engine (`u2_api/engine.py`, BR2.1-BR2.5): Decimal money helpers, `calculate_tax(income, filing_status, year, slabs)` returning CalculationResult with reconciled buckets, `yoy_diff(...)`, marginal/effective rates, boundary semantics, negative income rejection.
- [x] 8. Engine tests (`tests_u2/test_engine.py`): golden cases from the mockup ($120,000 -> $17,760, 14.8%, 22%), exact boundary, income below deduction, zero income, negative income, bucket reconciliation, YoY deltas.
- [x] 9. Retrieval (`u2_api/retrieval.py`, BR2.6/BR2.6b): chunker, embed through the model port, FTS5 + sqlite-vec queries, RRF fusion (k=60), relevance floor, top-5.
- [x] 10. Retrieval tests (`tests_u2/test_retrieval.py`): deterministic fusion order, tie-break by chunk id, floor behaviour, re-index replacement.
- [x] 11. Copilot (`u2_api/copilot.py`, BR2.7-BR2.10, BR2.13): system prompt with document data framing, tool definition for calculate_tax, bounded 2-iteration loop, citation check, abstention, 4-turn memory and reset.
- [x] 12. Copilot tests (`tests_u2/test_copilot.py`): tool call path, uncited number -> abstention, no sources -> abstention, >4 history rejected, reset clears, prompt-injection text stays data.
- [x] 13. API (`u2_api/main.py`): FastAPI app with request-id middleware, CORS for http://localhost:3000, single-request semaphore (429 + Retry-After), routes POST /documents (caps 413/409, U1 refusals 422), GET /slabs, POST /simulate, POST /chat, GET /diff, GET /health, exception handlers returning ApiError.
- [x] 14. API tests (`tests_u2/test_api.py`): every endpoint happy path plus each error code (413, 409, 422, 429, 503, 504, 500, 404), envelope shape on all, no stack traces.
- [x] 15. Integration tests (`tests_u2/test_integration.py`): upload -> slabs -> simulate -> chat -> diff with fakes, plus restart persistence.
- [x] 16. Test configuration and coverage: markers (eval, benchmark), coverage config, `make check` runs lint, types, tests.
- [x] 17. Documentation and record: module docstrings, `code-summary.md`, `traceability.json`, `source-manifest.json`.

## Assumptions

- Step 3 adds `ApiError.code` as an enum-backed string (nothing upstream asks for the enum, but the contract's error codes need one source).
- Step 5 adds `turns.created_at` and `citations` tables (needed to persist the conversation entity; the contract lists the fields but not the physical tables).
- Step 13 adds `GET /health` (no upstream artifact asks for it; needed for the single-command startup check).

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.",
  "scope": "feature",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "Tests are a first-class deliverable in every Bolt.\n\n- **Methodology**: test-after\n- **Methodology evidence**: Affirmed by the human at the affirmation gate (Q3), after the quality specialist objected that methodology must be an explicit choice rather than inherited from the org default.\n- **Ordering**: Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.\n- **Coverage floor**: 80% line + branch coverage, enforced locally before pushing to `main`.\n- **Test runners**: pytest for Python, Vitest for TypeScript.\n- **Retrieval-quality eval**: the 15-query golden Q&A/math eval suite must pass whenever retrieval or extraction changes.\n- **Latency budgets**: under 15 s for PDF ingestion and under 100 ms for the deterministic tax calculation.\n\nThe active Test Strategy still applies in every scope and determines test\nvolume and types; the floors above are additive and are never weakened to make\na step pass."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:532e54ba0f92d0678e981521559575f5a96e285e665490b816f0d3046210417c",
  "contract_sha256": "sha256:da533433415a07cbb531d6fd5d8c7c9c7ab4ca159eb0007d0706f169f86853f3"
}
```
