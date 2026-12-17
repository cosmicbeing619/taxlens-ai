# CI Configuration - TaxLens AI

Upstream: `code-summary` (U1-U3), `build-and-test-summary`, `build-test-results`.

## Model

There is no hosted CI service: this is a local-only application (team Deployment practice) with no git remote. The continuous integration is the local pipeline below, run before every direct push to `main` and available as `make check`.

## Pipeline Stages

| # | Stage | Command | Duration (observed) |
|---|---|---|---|
| 1 | Python lint + format | `.venv/bin/ruff check . && .venv/bin/black --check .` | seconds |
| 2 | Python types | `.venv/bin/mypy u1_extraction u2_api` | seconds |
| 3 | U1 tests + coverage | `.venv/bin/pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80` | seconds |
| 4 | U2 tests + coverage | `.venv/bin/pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80` | seconds |
| 5 | Web format + lint + types | `cd web && prettier --check . && eslint . && tsc --noEmit` | seconds |
| 6 | Web tests + coverage + a11y | `cd web && vitest run --coverage` | seconds |
| 7 | Web production build | `cd web && next build` | ~15 s |

Total: under 40 s locally.

## Triggers and Branch Strategy

- Pre-push: a git pre-push hook runs `make check` and blocks the push on failure (created by `make install-hooks`).
- Manual: `make check` at any time.
- Branch: trunk-based, direct push to `main` (team-affirmed Way of Working).

## Artifact Repositories

None. No images or packages are published; the lock files pin reproducibility.

## Assumptions & Open Questions

None.
