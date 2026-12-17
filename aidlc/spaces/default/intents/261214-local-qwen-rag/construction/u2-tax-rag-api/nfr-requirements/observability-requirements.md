# Observability Requirements - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

| ID | Requirement | Detail |
|---|---|---|
| NFR6.6 | Structured local logs | JSON lines on stderr: request_id, endpoint, method, duration_ms, status, tool_names, refusal_code, warning_count. |
| NFR6.7 | Tool trace exposure | Every tool call (name, args, result) is returned in ChatResponse.tool_calls and rendered by the UI. |
| NFR6.8 | Provenance visibility | Slab rows carry source_page through GET /slabs to the UI (the table index stays in U1's internal record). |
| NFR6.9 | No metrics endpoint | No /metrics, no tracing exporter, no telemetry - logs only (local by constraint). |

## Assumptions & Open Questions

None.
