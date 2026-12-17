# Observability Design - u2-tax-rag-api

Upstream: `observability-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Design

| NFR | Design solution |
|---|---|
| NFR6.6 | JSON log formatter (stdlib logging): `ts, level, request_id, endpoint, method, duration_ms, status, tool_names, refusal_code, warning_count`. INFO default, DEBUG adds per-stage timing. |
| NFR6.7 | ChatResponse.tool_calls carries every model tool invocation (name, args, result) and the UI renders it. |
| NFR6.8 | GET /slabs returns source_page per bracket and per deduction. |
| NFR6.9 | No /metrics, no tracing exporter, no external sink - local logs only. |

## Sample Log Line

```json
{"ts": "2026-12-15T03:30:00Z", "level": "INFO", "request_id": "a1b2", "endpoint": "/chat", "method": "POST", "duration_ms": 2310, "status": 200, "tool_names": ["calculate_tax"], "refusal_code": null, "warning_count": 0}
```

A request-id middleware assigns `request_id` at entry and propagates it to every log line and to the Error envelope's `detail` when present.

## Assumptions & Open Questions

None.
