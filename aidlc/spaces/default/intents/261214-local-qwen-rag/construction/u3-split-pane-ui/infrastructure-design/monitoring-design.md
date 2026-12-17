# Monitoring Design - u3-split-pane-ui

Upstream: `logical-components`, `performance-design`, `security-design`.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| Client render latency | Vitest benchmark | slider -> KPI < 100 ms | NFR1.2 |
| Chat render | Vitest benchmark | < 50 ms | NFR1.3 |
| Accessibility violations | axe in tests | 0 serious/critical | NFR4 |
| Console errors | browser console | none in the happy path | Reliability |

## Alerts

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| (none) | Local single-user app with no pager | - | The developer reads the console/logs |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| axe violations | 0 serious/critical | every test run |
| Slider interaction latency | < 100 ms after reply | every test run |
| API error display | every non-2xx renders its message | every test run |

## Logs & Tracing

- Logs: browser console only (dev); the API's JSON logs carry the server side with a request id echoed in the Error envelope's detail.
- Tracing: none; the tool trace in the chat is the user-visible trace.

## Assumptions & Open Questions

None.
