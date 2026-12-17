# Performance Requirements - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

Measured on the developer workstation with the bundled sample documents.

| ID | Requirement | Target | Measurement |
|---|---|---|---|
| NFR1.1 | `/simulate` response | < 100 ms p95 | pytest benchmark, 100 calls |
| NFR1.2 | `GET /slabs` and `GET /diff` | < 50 ms p95 | pytest benchmark |
| NFR1.3 | `POST /documents` end to end | < 15 s per document | integration test with the local model |
| NFR1.4 | `POST /chat` | < 60 s total wall clock per request including the one retry (each attempt gets the remaining budget) | timeout test |
| NFR1.5 | Deterministic work is allocation-light | tax engine does no I/O and no model calls | code-level test: TaxEngine imports no httpx/sqlite |

## Assumptions & Open Questions

None.
