# Scalability Requirements - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

| ID | Requirement | Detail |
|---|---|---|
| NFR1.6 | Single-user capacity | One concurrent request; a second returns 429 (BR2.11). No horizontal scaling, no load balancer. |
| NFR1.7 | Data volume | At most 4 documents, ~50 pages each, a few thousand chunks; SQLite handles it without partitioning. |
| NFR1.8 | Concurrency safety | SQLite WAL mode; one writer; reads may interleave. |
| NFR1.9 | Growth stance | No multi-user or multi-tenant growth planned (out of scope per requirements). |

## Assumptions & Open Questions

None.
