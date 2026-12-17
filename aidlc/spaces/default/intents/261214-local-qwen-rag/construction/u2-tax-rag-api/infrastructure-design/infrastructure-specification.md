# Infrastructure Specification - u2-tax-rag-api

Upstream: `logical-components`, `security-design`, `performance-design`, `scalability-design`, `reliability-design`, `observability-design`, `components`, `functional-spec`, `contract-summary`.

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Two local processes (uvicorn FastAPI + Next.js dev server) started by one command | Local-only app, no cloud environments |
| Networking | Bind 127.0.0.1; API :8000; UI :3000; CORS allows only http://localhost:3000 | Trust model NFR5.9 |
| Storage | One SQLite file (`data/taxlens.db`) with sqlite-vec + FTS5 | Local persistence, one writer |
| Environments | One: the developer/evaluator machine | Team deployment practice |
| IaC approach | None needed: a Makefile target and a start script (runtime configuration from `.env`) | No cloud resources to codify |
| Resource sizing | Developer workstation; 512 MB-class footprint | Local model beside it |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| SQLite (sqlite-vec, FTS5) | database | WAL, one writer, file on local disk | Shared with U1 through its port |
| Ollama OpenAI-compatible endpoint | third-party-api | LOCAL_LLM_BASE_URL, 60 s budget | Shared with U1; loopback-only check at startup |
| Local embedding model | third-party-api (via the endpoint) | LOCAL_EMBEDDING_MODEL | nomic-embed-text or bge-m3 |

No cache, queue, search cluster, CDN, DNS or load balancer exists in this design.

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| SQLite file | u2-tax-rag-api (implementation) | u1-extraction-pipeline (through its port) | Typed port operations only |
| Ollama endpoint | external | u1-extraction-pipeline, u2-tax-rag-api | Each unit's own client/port; one concurrent request |

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
