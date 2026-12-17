# Performance Design - u2-tax-rag-api

Upstream: `performance-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Design

| NFR | Design solution |
|---|---|
| NFR1.1 | TaxEngine is pure in-process Python with no I/O; one pass over brackets; benchmark test asserts p95 < 100 ms for 100 calls. |
| NFR1.2 | Slab reads use prepared SQLite statements and a per-request cache of the selected SlabSet; p95 < 50 ms. |
| NFR1.3 | Ingestion streams page by page through U1; the model call dominates; integration test asserts < 15 s on the sample documents. |
| NFR1.4 | One model call per tool step, total 60 s wall clock including the single retry; httpx timeout set to the remaining budget. |
| NFR1.5 | Import guard: the TaxEngine module imports neither httpx nor sqlite3 (test scans its AST). |

## Caching

No persistent cache is needed: slab data is one small row set read per request; the only repeated call is the model, which is never cached (answers must reflect the documents).

## Assumptions & Open Questions

None.
