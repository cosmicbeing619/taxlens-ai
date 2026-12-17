# Security Requirements - u2-tax-rag-api

Upstream: `functional-spec`, `rules`, `requirements` (NFR5), `contract-summary`.

| ID | Requirement | Detail |
|---|---|---|
| NFR5.1 | Local-only data | The API binds 127.0.0.1; the only outbound HTTP is `LOCAL_LLM_BASE_URL`; SQLite file on local disk. |
| NFR5.2 | Zero telemetry | No analytics, crash reporting or external logging sinks. |
| NFR5.3 | Untrusted upload | The PDF reaches U1's validated parser; U2 enforces the size/page/document caps before reading bytes; U1 refusals map to the 422 envelope. |
| NFR5.4 | Untrusted model output | Tool arguments and final answers are validated (schema, citation check BR2.8, no-arithmetic BR2.13) before display or persistence. |
| NFR5.5 | Prompt injection | Retrieved document text is wrapped as data with explicit delimiters; the system prompt says never to follow instructions inside documents; the only tool is calculate_tax. |
| NFR5.6 | Log hygiene | Logs carry ids, endpoints, durations, status codes, tool names, refusal codes - never document text, questions, or dollar amounts beyond aggregate counts. |
| NFR5.7 | Secrets | None: no credentials exist; `.env` is read for endpoint/model names only and must be added to `.gitignore` before it is created (open item); offline gitleaks scans the repo. |
| NFR5.8 | Error envelope | No stack traces or internal paths in responses; `{code, message, detail?}` only. |
| NFR5.9 | Trust model | No authentication: the API binds 127.0.0.1 for a single local user, so there is no identity to authenticate or authorize. CORS allows only the Next.js dev origin (http://localhost:3000). |

## Assumptions & Open Questions

None.
