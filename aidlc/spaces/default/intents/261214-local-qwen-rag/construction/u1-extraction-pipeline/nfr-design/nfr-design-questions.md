# NFR Design Questions - u1-extraction-pipeline

## Q1. [architect] What resilience pattern applies to U1's model calls?
Context: One local model server, one retry already agreed in Contract 1.
A. Bounded timeout + one retry, then the typed ModelUnavailable error; no circuit breaker (a single local server, no fallback target); extraction fails loudly, never silently degrades
B. Circuit breaker with fallback to cached extraction
C. No resilience - let calls hang
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [security engineer] Where does input validation live?
Context: Three untrusted inputs cross U1's boundary: the PDF, the model reply, persisted entities.
A. At each port boundary: PDF -> parser exception mapping + page/size checks; model reply -> JSON-schema validation + invariants; persistence -> entity validation before write
B. Only at the API layer
C. Rely on Pydantic alone
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [quality engineer] What observability design fits a library?
Context: No telemetry; a library cannot own a metrics endpoint.
A. Structured local logging (stdlib logging, JSON formatter, INFO default) + warnings on the result + durations logged per stage; no metrics endpoint or tracing exporter
B. Prometheus metrics endpoint inside the library
C. No observability
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [architect] What are U1's logical components and failure domains?
Context: The library can be one module or internally separated.
A. Three logical components: pp-parser, pp-extractor, pp-ports (protocols + errors); failure domains: each document extraction is independent (no shared mutable state), a parser failure cannot corrupt the extractor, and the port implementations are U2's blast radius
B. One module, one failure domain
C. Four components splitting normalization from extraction
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
