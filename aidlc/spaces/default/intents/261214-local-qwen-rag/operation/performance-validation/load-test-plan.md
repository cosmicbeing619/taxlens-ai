# Load Test Plan - TaxLens AI

Upstream: `performance-requirements` (U1-U3), `scalability-requirements` (U2), `performance-design`, `scalability-design`.

## Model

Local single-user application: there is no multi-user load to generate. The "load" is one user driving one request at a time, bounded by the API's own single-request limit. Validation therefore exercises the latency budgets with the benchmark tests that already run in the default suite, on the developer workstation.

## Scenarios

| # | Scenario | Command | Metric |
|---|---|---|---|
| S1 | Engine micro-latency | `.venv/bin/pytest tests_u2/ -m benchmark -q` | calculate_tax p95 < 100 ms |
| S2 | Slab/diff reads | same benchmark marker | < 50 ms |
| S3 | Ingestion wall clock | `.venv/bin/pytest tests_u2/test_integration.py -q` with the local model | < 15 s per document |
| S4 | Chat wall clock | `pytest tests_u2/ -k chat` | < 60 s total |
| S5 | UI interaction | `cd web && npx vitest run` | slider-to-KPI < 100 ms after reply |

## Environment

Developer workstation, local Ollama, SQLite on local disk. No production-like cluster exists or is needed; results are recorded against this machine.

## Data

Bundled sample tables and fixtures only; no production data.

## Pass Criteria

Every benchmark assertion passes and the NFR matrix's targets are met or marked N/A with a reason.

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
