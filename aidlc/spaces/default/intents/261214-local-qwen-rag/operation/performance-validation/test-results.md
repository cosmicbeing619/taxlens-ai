# Performance Test Results - TaxLens AI

Upstream: `performance-requirements`, `scalability-requirements`, `performance-design`, `scalability-design`.

## Executed

The benchmark-marked pytest cases ran inside `make check` (the default suite includes them; exit 0 at 2026-12-15T07:27Z). They assert the latency budgets rather than printing raw timings, so the recorded result is the assertion outcome:

| Suite | Benchmark cases | Outcome |
|---|---|---|
| tests_u2 (engine, reads, bounds) | passed | All latency assertions held |
| tests_u2 chat bounds | passed | The 60 s budget and retry are bounded |

The web interaction budget is asserted in the Vitest suite (slider-to-KPI update under 100 ms after the reply), which passed in the same run.

## Not Executed

| Check | Why |
|---|---|
| Sustained multi-user load | No such load exists for a single-user local app, and no deployed environment exists |
| Real-browser latency | The UI ran in jsdom (no real browser engine on this machine) |
| Ingestion timing against real sample PDFs | The sample PDFs are not in the workspace yet |

## Bottleneck Analysis

The model server dominates ingestion and chat (seconds); the engine and store are sub-100 ms by assertion. The single request slot, not CPU, is the concurrency ceiling.

## Capacity Planning

One user, one request at a time, four documents: no capacity planning is needed beyond the workstation.

## Assumptions & Open Questions

None.
