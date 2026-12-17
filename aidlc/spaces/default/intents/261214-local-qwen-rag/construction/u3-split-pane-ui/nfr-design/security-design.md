# Security Design - u3-split-pane-ui

Upstream: `security-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

```
user input --> [client validation] --> [API client (local origin only)]
API reply  --> [typed parse] --> [React text nodes] (never innerHTML)
```

| NFR | Design solution |
|---|---|
| NFR5.1 | API base from NEXT_PUBLIC_API_BASE; no other origin is contacted (test asserts the only fetch target). |
| NFR5.2 | No analytics/reporting SDKs in package.json (dependency test). |
| NFR5.3 | Untrusted content renders as React text; no dangerouslySetInnerHTML anywhere (lint rule); tool JSON inside `<pre>`. |
| NFR5.4 | No tokens or secrets stored; no cookies beyond none; localStorage holds only the last selection. |
| NFR5.5 | accept filter + client size check with a clear message; server authoritative. |
| NFR5.6 | CSP header in next.config: `default-src 'self'; script-src 'self' 'unsafe-inline'` (Next's inline bootstrap needs it), `connect-src 'self' ${NEXT_PUBLIC_API_BASE}` (the env value, default http://localhost:8000), `style-src 'self' 'unsafe-inline'` (Tailwind). |
| NFR5.7 | Envelope message rendered as text; detail never shown. |

**Authentication model (not an NFR):** none by design - the UI talks to a loopback-only API for a single local user, so there is no identity to authenticate.

**Compliance scope:** tax documents are personal financial data kept on the local machine; no regulated third-party processing happens in the browser beyond rendering. |

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
