# CI/CD Pipeline - u2-tax-rag-api

Upstream: `logical-components`, `security-design`, `components`, `functional-spec`, `contract-summary`.

## Model

Local-only application: no hosted CI and no deployment stage. The pipeline is the approved local verification command, run before every direct push to `main`.

## Stages

| # | Stage | Command | Gate |
|---|---|---|---|
| 1 | Lint | `ruff check .` | Clean |
| 2 | Format check | `black --check .` | Clean |
| 3 | Type check | `mypy u2_api` | Clean |
| 4 | Unit + integration tests with coverage | `pytest --cov=u2_api --cov-branch --cov-fail-under=80` | 80% line + branch |
| 5 | Golden extraction/Q&A eval | `pytest -m eval` | 15/15 |
| 6 | Latency benchmark | `pytest -m benchmark` | /simulate p95 < 100 ms |

All six run under `make check` (the approved Construction verification command).

## Secrets and Artifacts

- No secrets in the pipeline; `.env` is never read by tests.
- No artifacts published; pinned `requirements.txt` with hashes for reproducibility.
- Offline gitleaks and dependency scanning before a release tag.

## Release and Rollback

- Release: a git tag on `main` after `make check`.
- Rollback: `git revert` on `main`; no deployed state exists.

## Assumptions & Open Questions

None.
