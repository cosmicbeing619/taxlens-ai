# CI/CD Pipeline - u1-extraction-pipeline

Upstream: `logical-components`, `security-design`, `components`, `functional-spec`, `contract-summary`.

## Model

This is a local-only application with no cloud environments. There is no hosted CI service and no deployment stage: the pipeline is the approved local verification command, run before every direct push to `main` (team practice: trunk, direct push after local gates pass).

## Stages

| # | Stage | Command | Gate |
|---|---|---|---|
| 1 | Lint | `ruff check .` | Must be clean |
| 2 | Format check | `black --check .` | Must be clean |
| 3 | Type check | `mypy u1_extraction` | Must be clean |
| 4 | Unit + integration tests with coverage | `pytest --cov=u1_extraction --cov-branch --cov-fail-under=80` | 80% line + branch |
| 5 | Golden extraction eval | `pytest -m eval` (15-query Q&A/math set) | Runs whenever retrieval or extraction changes |
| 6 | Latency benchmark | `pytest -m benchmark` | Pre-parse under 5 s; bounds from logical-components Resource Bounds |

All six run under `make check` (the human-approved Construction verification command).

## Secrets and Artifacts

- No secrets exist in the pipeline: no cloud credentials, no registry tokens. `.env` is gitignored and never read by the pipeline.
- No build artifacts are published. Reproducibility comes from a pinned `requirements.txt` (with hashes) committed to the repo.
- Offline gitleaks and dependency scanning run before a release tag.

## Release and Rollback

- Release: a git tag on `main` after `make check` passes.
- Rollback: `git revert` of the offending commit on `main`; the local app has no deployed state to roll back.

## Assumptions & Open Questions

- The three design questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
