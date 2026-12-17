# Reliability Design - u2-tax-rag-api

Upstream: `reliability-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Design

| NFR | Design solution |
|---|---|
| NFR6.1 | WAL journal; every multi-row write in one transaction; index replacement removes old rows and inserts new ones atomically. |
| NFR6.2 | Exception handlers: ModelUnavailable -> 503, timeout -> 504, sqlite errors -> 500, U1 refusals -> 422; each with a plain message. |
| NFR6.3 | Startup runs idempotent migrations (CREATE IF NOT EXISTS) against the existing file. |
| NFR6.4 | Empty retrieval falls back to tools-only answers or explicit abstention; the UI never gets an empty 200 with no answer. |
| NFR6.5 | Tool loop bounded at 2 iterations; one model retry; httpx timeouts always set. |

## Failure Modes

| Failure | Behaviour |
|---|---|
| Ollama down | 503 with "The local model server is not reachable. Start Ollama and retry." |
| Model slow | 504 after the 60 s budget. |
| Disk full | 500 PersistenceError, previous data intact. |
| Corrupt SQLite | Startup fails loudly with the file path. |

## Quality Gates

| NFR | Design solution |
|---|---|
| NFR2.1 | A `money` module wraps Decimal end to end (parse, arithmetic, half-up rounding only at the response serializer); golden calculator cases compare exact Decimals; floats are rejected by a lint rule in money paths. |
| NFR3.1 | pytest with `--cov-branch --cov-fail-under=80` plus the 15-query golden eval marker in make check. |
| NFR7.1 | Ruff + Black in make check. |
| NFR7.2 | mypy strict in make check. |

## Assumptions & Open Questions

None.
