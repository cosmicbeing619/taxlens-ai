# NFR Requirements Questions - u2-tax-rag-api

## Q1. [architect] What latency targets apply to each endpoint?
A. /simulate < 100 ms p95; GET /slabs and /diff < 50 ms p95; POST /documents < 15 s; /chat < 60 s (model budget) - measured on the developer workstation
B. Only the 15 s ingestion and 100 ms tax budgets from the team practices
C. No latency targets
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [security engineer] What security scope applies to the API service?
A. Untrusted PDF upload (validate via U1), untrusted model output (schema + citation checks), prompt injection containment (retrieved text is data), no authn (local single-user), no secrets (env only), log hygiene, no egress but the local endpoint
B. JWT authentication for the local API
C. Minimal - local app needs no security
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [architect] What scalability stance?
A. Single-user local: one concurrent request (429 beyond), 4 documents, no horizontal scaling; SQLite WAL mode for concurrent reads
B. Horizontal scaling with load balancer
C. No limits
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [quality engineer] What reliability targets?
A. Local durability: WAL + transactional writes, no partial slab sets; model failure is a typed 503/504, never a silent empty answer; API restarts cleanly on SQLite file
B. 99.9% availability SLO
C. Best effort
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q5. [quality engineer] What observability?
A. Structured local logs (JSON): request id, endpoint, duration, status, tool calls, refusal codes; no metrics endpoint, no tracing exporter, no telemetry
B. OpenTelemetry traces to a local collector
C. Prometheus /metrics endpoint
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q6. [architect] Is this the U2 tech stack?
A. Python 3.11+, FastAPI + Uvicorn, Pydantic v2, SQLite + sqlite-vec + FTS5, httpx for the local OpenAI-compatible endpoint, pytest, Ruff/Black/mypy
B. Python + Flask
C. TypeScript Fastify
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
