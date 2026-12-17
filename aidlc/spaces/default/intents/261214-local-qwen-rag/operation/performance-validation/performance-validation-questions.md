# Performance Validation Questions

## Q1. [quality engineer] What traffic model applies?
A. Single-user local app: one request at a time; no synthetic load beyond that; the targets are latency budgets, not throughput
B. Load test at 1k rps
C. No validation
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [quality engineer] Which latency percentiles are targeted?
A. p95 for the engine (< 100 ms) and slab/diff reads (< 50 ms); the ingestion (< 15 s) and chat (< 60 s) budgets are wall-clock maxima, measured on the developer workstation
B. p99 only
C. Averages only
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [quality engineer] Where are the likely bottlenecks?
A. The local model server (ingestion and chat), not the pure engine; the single request slot caps concurrency
B. The SQLite store
C. The UI
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
