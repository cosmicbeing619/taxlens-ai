# Reliability Requirements - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

| ID | Requirement | Detail |
|---|---|---|
| NFR6.1 | Durability | SQLite WAL + transactional writes; a replaced slab set is one transaction; no partial index writes. |
| NFR6.2 | Typed failures | Model unreachable -> 503; timeout -> 504 after the 60 s budget; persistence failure -> 500; never a silent empty answer. |
| NFR6.3 | Startup | The API starts on an existing SQLite file and runs migrations idempotently. |
| NFR6.4 | Graceful degradation | Chat still answers from tools when retrieval is empty; the UI gets an explicit abstention instead of an error. |
| NFR6.5 | No infinite loops | The tool loop is bounded at 2 iterations (BR2.7); the model call has one retry. |

## Assumptions & Open Questions

None.
