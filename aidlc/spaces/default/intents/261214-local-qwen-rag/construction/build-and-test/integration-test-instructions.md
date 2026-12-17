# Integration Test Instructions - TaxLens AI

## Framework

Python: pytest (`tests/test_integration.py` for U1, `tests_u2/test_integration.py` for U2). Web: Vitest + Testing Library (`web/src/test/integration.test.tsx`, `web/src/test/a11y.test.tsx`).

## How to Run

```bash
.venv/bin/pytest tests/test_integration.py tests_u2/test_integration.py -q
cd web && npx vitest run src/test/integration.test.tsx src/test/a11y.test.tsx
```

## Boundaries Covered

| Boundary | Test |
|---|---|
| U1 -> U2 shared schema | U2's integration test imports U1's models and drives extraction with a fake model |
| U2 -> U3 REST contract | The web integration test mocks fetch with Contract 2 fixtures; the only fetch target is the API base |
| UI end-to-end flow | upload -> table -> slider -> chat -> compare in jsdom |
| Restart durability | U2's store test reopens the SQLite file |

## Coverage Targets

80% line + branch per package (enforced by `make check`); the accessibility suite requires zero serious/critical axe violations per state.

## Test Data

Fixtures only (`tests_u2/conftest.py`, `web/src/test/setup.ts`): sample slab sets and canned Contract 2 responses. No live model, no network.

## Environment Notes

- All web tests run in jsdom (a DOM emulator), not a real browser.
- No Docker or external service is needed.

## Assumptions & Open Questions

None.
