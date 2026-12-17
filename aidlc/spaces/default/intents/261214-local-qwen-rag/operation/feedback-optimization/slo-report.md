# SLO Report - TaxLens AI

Upstream: `test-results` (performance validation), `incident-plan`.

A local single-user app has no availability SLO to hold; the de-facto SLOs are the test-asserted quality targets, reported per run.

| SLI | SLO | Last measurement | Status |
|---|---|---|---|
| Tax calculation latency | p95 < 100 ms | benchmark assertion passed | Within |
| Slab/diff reads | p95 < 50 ms | benchmark assertion passed | Within |
| Ingestion wall clock | < 15 s | asserted; live figure pending sample PDFs | Partial |
| Chat budget | < 60 s incl. retry | timeout test passed | Within |
| Coverage | >= 80% line + branch | 92.63 / 90.84 / 96.66-92.23 | Within |
| Accessibility (automated) | 0 serious/critical axe | 0 (jsdom) | Within (jsdom) |
| Golden eval | 15/15 | no dataset | Not measured |

Error budget concept does not apply (no production traffic); the "budget" is test attention.

## Assumptions & Open Questions

None.
