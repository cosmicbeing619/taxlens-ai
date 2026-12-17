# NFR Requirements Questions - u3-split-pane-ui

## Q1. [architect] What frontend performance targets apply?
A. First contentful paint < 1.5 s locally; interaction (slider drag -> KPI update) < 100 ms after the API reply; chat answer render < 50 ms; bundle kept lean (no heavy chart lib, CSS-only bar)
B. No targets for the UI
C. Lighthouse score > 95 as the only target
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [security engineer] What security scope applies to the UI?
A. Local-only: API base URL from env; no auth tokens stored; untrusted content (document text, model answers) rendered as text, never raw HTML; no telemetry; CSP header from Next.js config; upload validated client-side and server-authoritative
B. OAuth login screen
C. No security concerns for a local UI
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [developer] Is this the U3 tech stack?
A. Next.js (App Router) + TypeScript strict + Tailwind CSS + shadcn/ui (restyled) + Lucide icons; TanStack-free plain fetch hooks; Vitest + Testing Library + axe-core; Playwright smoke test optional
B. Vite + React SPA
C. SvelteKit
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
