# CI Pipeline Questions

## Q1. [release engineer] What CI tool is in use?
A. None hosted - the local `make check` gate is the CI, run before every direct push to main (a pre-push hook runs it; a manual run is the fallback)
B. GitHub Actions
C. Jenkins
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [release engineer] What is the branch strategy?
A. Trunk-based: direct pushes to main after the local gate passes (team-affirmed)
B. Feature branches with pull requests
C. GitFlow
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [release engineer] Which quality gates block a push?
A. Lint + format (ruff, black, prettier, eslint), type checks (mypy, tsc), all suites with coverage >= 80% line + branch, web production build; the golden eval once its dataset exists
B. Tests only
C. No gates
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [release engineer] What artifact repositories are used?
A. None - no build artifacts are published; `requirements.txt` and `package-lock.json` pin reproducibility
B. ECR for container images
C. S3 for build outputs
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
