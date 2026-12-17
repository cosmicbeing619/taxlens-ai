# Infrastructure Design Questions - u2-tax-rag-api

## Q1. [platform engineer] What deployment architecture does U2 need?
A. A local process pair: FastAPI on 127.0.0.1:8000 and the Next.js dev server on :3000, both started by one command; no containers, no cloud resources; SQLite file on local disk
B. Containerized with Docker Compose
C. Serverless
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [platform engineer] What monitoring applies?
A. Local structured logs only (no metrics endpoint, no tracing, no alerts); the latency budgets are asserted by tests, not by a monitor
B. Prometheus + Grafana locally
C. CloudWatch
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [platform engineer] What pipeline?
A. The same local `make check` gate (lint, types, pytest with coverage, golden eval) before direct pushes; release = git tag; rollback = git revert; no hosted CI or deployment stage
B. GitHub Actions CI
C. No pipeline
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
