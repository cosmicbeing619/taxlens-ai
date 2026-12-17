# Unit Test Instructions - u2-tax-rag-api

## Exact Unit-Scoped Command

```bash
pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q
```

(`make check` runs it with the U1 suite and lint/type checks.)

## Testing Contract

- Methodology: test-after (team-affirmed).
- Strategy: Standard - 5 to 8 tests per component plus integration tests for the API boundary.
- Scope floor: 80% line + branch coverage.

## Test Layout

| File | Covers |
|---|---|
| tests_u2/test_models.py | Pydantic models, enums, Decimal enforcement, error envelope |
| tests_u2/test_store.py | Migrations, transactional replace, FTS + vector, durability |
| tests_u2/test_engine.py | Golden tax cases, boundaries, reconciliation, YoY |
| tests_u2/test_retrieval.py | RRF determinism, floor, re-index |
| tests_u2/test_copilot.py | Tool loop, citations, abstention, memory |
| tests_u2/test_api.py | Every endpoint and every error code |
| tests_u2/test_integration.py | End-to-end with fakes + restart persistence |

## Fixtures (tests_u2/conftest.py)

- `app_client` - FastAPI TestClient against a temp SQLite file.
- `fake_model` - implements the model port: canned extraction JSON, tool-call replies, injectable timeout/unavailable/invalid-JSON.
- `fake_u1` - stands in for the extraction pipeline port: returns a known SlabSet or a coded refusal.
- `sample_slab_set` - a small two-bracket set with a deduction.

## Rules

- No test may reach the network or a live model.
- Every test asserts real behaviour; no tautologies.
- Error-path tests: at least two per component (refusal, timeout, invalid reply, transaction rollback).
