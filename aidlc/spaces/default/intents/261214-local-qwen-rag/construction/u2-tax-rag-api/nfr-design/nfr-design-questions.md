# NFR Design Questions - u2-tax-rag-api

## Q1. [architect] Resilience around the local model server?
A. One retry within the 60 s total budget, typed 503/504, no circuit breaker (single local server); the tool loop is bounded at 2
B. Circuit breaker with cached answers
C. No resilience
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [architect] Performance approach for the hot paths?
A. TaxEngine is pure in-process (no I/O); slabs cached per request; SQLite prepared statements; no async on the deterministic path; the only async is the model call
B. Redis cache
C. No optimization
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [security engineer] Defense-in-depth layers?
A. Layered: API validation -> prompt isolation (documents as delimited data) -> output checks (schema, citations, no-arithmetic) -> persistence validation; no authn (localhost trust model); CORS only the dev origin
B. WAF + rate limiting
C. Single validation layer
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [quality engineer] Observability approach?
A. Structured JSON logs to stderr with request ids and durations; tool traces in the response; provenance in slab rows; no metrics endpoint or tracing exporter
B. OpenTelemetry local collector
C. Prometheus endpoint
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q5. [architect] Logical component boundaries?
A. api (routes), engine (pure math), retrieval (chunk/embed/index), copilot (tool loop, citations), store (SQLite), model_client (httpx); one process, failure domains per request with no shared mutable state beyond the store
B. Two components: web + database
C. Four components by endpoint
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
