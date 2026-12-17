# Security Requirements - u3-split-pane-ui

Upstream: `functional-spec`, `requirements`, `contract-summary`.

| ID | Requirement | Detail |
|---|---|---|
| NFR5.1 | Local-only | API base from `NEXT_PUBLIC_API_BASE` (default http://localhost:8000); no other origin is contacted. |
| NFR5.2 | No telemetry | No analytics or error-reporting SDKs. |
| NFR5.3 | Untrusted content rendered safely | Document text, model answers and warnings render as text nodes; no `dangerouslySetInnerHTML`; tool JSON rendered in `<pre>` as text. |
| NFR5.4 | No credential storage | No tokens, cookies or local storage of secrets; the local API needs none. |
| NFR5.5 | Upload validation | `accept` filter plus a client-side size check with a clear message; the server remains authoritative (413/409/429). |
| NFR5.6 | CSP | Next.js headers set a Content-Security-Policy allowing self plus the local API origin; no inline scripts beyond Next's needs. |
| NFR5.7 | Error display | Envelope `message` shown as text; `detail` never rendered as HTML. |

## Assumptions & Open Questions

None.
