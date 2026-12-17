# Infrastructure Specification - u3-split-pane-ui

Upstream: `performance-design`, `security-design`, `logical-components`, `components`, `functional-spec`, `contract-summary`. The `scalability-design`, `reliability-design` and `observability-design` artifacts do not apply to this ui Unit (they are service-only), so they contribute nothing here.

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Next.js dev server locally (production build served statically beside the API by the single start command) | Local-only app |
| Networking | Bind localhost; UI :3000; API origin from `NEXT_PUBLIC_API_BASE` | Trust model |
| Storage | None of its own; browser localStorage for the last selection only | No client persistence of tax data |
| Environments | One: the developer/evaluator machine | Team practice |
| IaC approach | None: npm scripts and the Makefile target | No cloud resources |
| Resource sizing | Workstation; lean bundle with no chart library | NFR1.4 |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| Node.js dev/build runtime | runtime | Node LTS, npm lockfile | Local toolchain |
| Local FastAPI origin | third-party-api | http://localhost:8000 | Consumer of Contract 2 |

No database, cache, queue, CDN or DNS exists in this design.

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| FastAPI origin | u2-tax-rag-api | u3-split-pane-ui | Contract 2 REST only |

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
