# Unit Test Instructions - u1-extraction-pipeline

## Exact Unit-Scoped Command

```bash
pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q
```

(`make check` runs it with lint and type-check: `ruff check . && black --check . && mypy u1_extraction && pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80`)

## Testing Contract

- Methodology: test-after (team-affirmed) - each layer is implemented first, then its tests are written and run.
- Strategy: Standard - 5 to 8 tests per component plus integration tests for the port boundaries.
- Scope floor: 80% line + branch coverage, enforced by the command above.

## Test Layout

| File | Covers |
|---|---|
| tests/test_models.py | Pydantic models and error payloads |
| tests/test_ports.py | Protocol conformance of the fakes |
| tests/test_parser.py | PDF pre-parsing, candidates, normalization, refusals |
| tests/test_extractor.py | Prompt, schema validation, repair retry, invariants, confidence, persistence |
| tests/test_integration.py | End-to-end US1.1 and US2.1 flows with fakes |

## Fixtures (tests/conftest.py)

- `sample_markdown_tables` - Markdown tables transcribed from the sample Rev. Proc. pages, with a rate column and `Over $X` / `Not over $X` ranges.
- `fake_model_client` - implements `ModelClientPort`; returns canned JSON, can be told to fail schema validation once, to time out, or to raise `ModelUnavailable`.
- `memory_persistence` - implements `PersistencePort` in memory with transactional replace semantics.
- A tiny fixture PDF (one page, one table) for the pdfplumber path; created from a checked-in text fixture where possible.

## Rules

- No test may call a live model server or the network.
- Every test asserts a real behaviour: no tautologies.
- Error-path tests: at least two per component (refusal codes, invariant violation, timeout).
