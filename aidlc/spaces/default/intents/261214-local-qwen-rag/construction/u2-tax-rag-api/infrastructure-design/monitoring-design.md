# Monitoring Design - u2-tax-rag-api

Upstream: `observability-design`, `logical-components`, `security-design`.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| request duration | structured log `duration_ms` | /simulate < 100 ms p95; /slabs and /diff < 50 ms; /documents < 15 s; /chat < 60 s | The latency budgets are asserted by tests and visible in logs |
| status code | log `status` | no 5xx on the sample documents | Reliability |
| tool iterations | log `tool_names` | at most 2 per turn | Bounded loop |
| refusal codes | log `refusal_code` | only the five defined codes | Error taxonomy |

## Alerts

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| (none) | Local single-user app with no pager | - | The developer reads the logs |

There is no alerting infrastructure by design; failures surface in the UI's Error envelope and the local logs. This is the affirmed local-only posture, not an omission.

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| /simulate latency | p95 < 100 ms | per make check run (benchmark) |
| Tax math reconciliation | 100% exact | every test run |
| Golden eval pass rate | 15/15 | whenever retrieval or extraction changes |

## Logs & Tracing

- Logs: JSON lines on stderr with the NFR6.6 field set; request_id propagated by middleware; no aggregation service (local files/terminal).
- Tracing: none (no exporter). Tool traces are exposed in the API response for the UI.
- Dashboards: none; the UI is the dashboard.

## Assumptions & Open Questions

None.
