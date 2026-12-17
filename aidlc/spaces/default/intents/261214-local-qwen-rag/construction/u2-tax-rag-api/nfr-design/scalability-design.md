# Scalability Design - u2-tax-rag-api

Upstream: `scalability-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Design

| NFR | Design solution |
|---|---|
| NFR1.6 | One asyncio semaphore of size 1 around request handling; a second request gets 429 (BR2.11). |
| NFR1.7 | No partitioning: at most 4 documents and a few thousand chunks fit in one SQLite file. |
| NFR1.8 | SQLite in WAL mode; writes serialized by the single-request limit; reads are short. |
| NFR1.9 | No multi-tenant growth; nothing is designed for horizontal scale. |

## Assumptions & Open Questions

None.
