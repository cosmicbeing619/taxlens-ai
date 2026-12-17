# Unit Test Instructions - u3-split-pane-ui

## Exact Unit-Scoped Command

```bash
cd web && npx vitest run --coverage
```

(`make check` runs, from `web/`: `npx prettier --check . && npx eslint . && npx tsc --noEmit && npx vitest run --coverage && npm run build`.)

## Testing Contract

- Methodology: test-after (team-affirmed).
- Strategy: Standard - 5 to 8 tests per component plus integration tests for the page boundary.
- Floor: 80% line + branch coverage.

## Test Layout

| File | Covers |
|---|---|
| src/lib/format.test.ts | currency/percent/delta formatting |
| src/lib/api.test.ts | single-flight queue, cancellation, 429, envelope |
| src/test/shell.test.tsx | WorkspaceShell flows |
| src/test/slab-table.test.tsx | table modes, states, highlight |
| src/test/simulator.test.tsx | slider, chips, KPIs, bar |
| src/test/copilot.test.tsx | chat, trace, citations, reset |
| src/test/integration.test.tsx | end-to-end with mocked fetch |
| src/test/a11y.test.tsx | axe + keyboard paths |

## Fixtures (src/test/setup.ts)

- `mockFetch` - route table of canned Contract 2 responses and error envelopes.
- `sampleSlabs` - a two-bracket slab set for TY 2025 single.
- `sampleSim` - the mockup's $120,000 figures ($17,760, 14.8%, 22%).
- `renderApp` - renders WorkspaceShell with the providers.

## Rules

- No test may reach the real backend or network; fetch is always mocked.
- Every test asserts real behaviour; no tautologies.
- Error paths: at least two per component (envelope message, 503/504, empty).
- axe runs on every major state; zero serious/critical violations is the pass bar.
