# Infrastructure Design Questions - u1-extraction-pipeline

## Q1. [platform engineer] What deployment architecture does U1 need?
A. None of its own - a library embedded in U2's process; no containers, servers or cloud resources; the only runtime is the developer workstation
B. Container image per Unit
C. Serverless function
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [platform engineer] What is the "CI/CD pipeline" for a local-only project?
A. The approved `make check` command as the single local gate (lint, type-check, tests with coverage), run before every direct push to main; no hosted CI, no deployment stage; release = a git tag; rollback = git revert
B. GitHub Actions hosted CI
C. No pipeline
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [security engineer] What secrets management applies?
A. None - no credentials exist; `.env` (endpoint URL, model names) is gitignored and read only by U2; offline gitleaks scans for accidental commits
B. AWS Secrets Manager
C. Vault
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
