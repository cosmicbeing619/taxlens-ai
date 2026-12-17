# CI/CD Pipeline - u3-split-pane-ui

Upstream: `logical-components`, `performance-design`, `components`, `functional-spec`, `contract-summary`.

## Model

Local-only application: no hosted CI, no deployment stage. The pipeline is the approved local verification command, run before every direct push to `main`.

## Stages

| # | Stage | Command | Gate |
|---|---|---|---|
| 1 | Format check | `npx prettier --check .` | Clean |
| 2 | Lint | `npx eslint .` | Clean |
| 3 | Type check | `npx tsc --noEmit` | Strict, no `any` |
| 4 | Component + interaction tests | `npx vitest run --coverage` with axe checks | 80% line + branch, 0 serious axe violations |
| 5 | API contract fixtures | `npx vitest run tests/contract` | Types generated from Contract 2 parse |
| 6 | Build | `npm run build` | Production build succeeds |

All run under `make check` (the approved Construction verification command) alongside the backend suites.

## Secrets and Artifacts

- No secrets; `.env.local` is gitignored (and `.env` is a tracked open item from the backend stages).
- No artifacts published; `package-lock.json` committed for reproducibility.

## Release and Rollback

- Release: a git tag after `make check`.
- Rollback: `git revert`; nothing is deployed.

## Assumptions & Open Questions

None.
