# Infrastructure Design Questions - u3-split-pane-ui

## Q1. [platform engineer] What deployment architecture does U3 need?
A. Local Next.js dev server (:3000) in development and a static-capable Next build served alongside the API by the single start command; no containers or cloud resources
B. Containerized with Docker
C. Static hosting on a CDN
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [platform engineer] What monitoring applies?
A. Local only: browser console errors plus the API's structured logs; no metrics endpoint, tracing or alerts
B. Sentry error reporting
C. Prometheus + Grafana
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [platform engineer] What pipeline?
A. The same local make check gate (Prettier, ESLint, tsc, Vitest + axe) before direct pushes; no hosted CI or deployment
B. GitHub Actions
C. No pipeline
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
