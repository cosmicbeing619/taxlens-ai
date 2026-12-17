# Logical Components - u2-tax-rag-api

Upstream: `security-design`, `logical-components` (U1's ports), `functional-spec`, `contract-summary`.

## Component Inventory

```
+--------------------------------------------------------------+
|                     u2-tax-rag-api (FastAPI)                 |
|                                                              |
|  +--------+   +--------+   +-----------+   +---------+        |
|  |  api   |-->| engine |-->| retrieval |-->| copilot |        |
|  | routes |   | (pure) |   | (index)   |   | (loop)  |        |
|  +--------+   +--------+   +-----------+   +---------+        |
|      |             |             |              |             |
|      v             v             v              v             |
|  +----------------------------------------------+            |
|  |              store (SQLite + vec + FTS5)      |            |
|  +----------------------------------------------+            |
|                        |                                     |
|                        v                                     |
|  +----------------------------------------------+            |
|  |         model_client (httpx, local endpoint)  |            |
|  +----------------------------------------------+            |
+--------------------------------------------------------------+
```

## Failure Domains and Blast Radius

Correct dependency wiring (api calls the services; services call the store and model client):

```
api --> engine
api --> retrieval
api --> copilot
api --> store
copilot --> engine
copilot --> retrieval
copilot --> model_client
copilot --> store
retrieval --> store
retrieval --> model_client
engine --> store
store --> sqlite
model_client --> ollama
```

| Component | Failure domain | Blast radius | Isolation |
|---|---|---|---|
| api | One request | That request | Exception handlers per route |
| engine | Pure function | Caller | No I/O, no state |
| retrieval | Index reads/writes | One query / one document | Transactions |
| copilot | One turn | That turn | Bounded loop, typed errors |
| store | The SQLite file | Whole app | WAL + transactions |
| model_client | The endpoint | Every request while the single slot is held: a slow call occupies it up to 60 s and others get 429 with Retry-After | Timeouts + one retry + semaphore |

## Shared Resources

| Resource | Shared with | Note |
|---|---|---|
| SQLite file | U1 (via its port) | One writer, WAL readers |
| Ollama endpoint | U1 (via its port) | One concurrent request |

## Resource Bounds

| Bound | Value |
|---|---|
| Concurrent requests | 1 (429 beyond) |
| Documents | 4 |
| Upload | 10 MB / 50 pages |
| Chat history sent | 4 turns |
| Model call | 60 s total incl. retry |
| Tool iterations | 2 |

## Assumptions & Open Questions

None.
