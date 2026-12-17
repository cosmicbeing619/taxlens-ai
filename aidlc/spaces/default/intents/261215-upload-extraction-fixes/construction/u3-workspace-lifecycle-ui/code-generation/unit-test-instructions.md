# Unit Test Instructions — u3-workspace-lifecycle-ui

## Framework

- Vitest + Testing Library + jsdom harness in `web/src/test/setup.ts` (fetch fakes via `installFetch`/`happyRoutes`), run from the `web/` folder with the local `cd web && ./node_modules/.bin/vitest`.
- Tab-registry timing uses fake timers; storage uses jsdom `localStorage`/`sessionStorage` (no real browser profiles). `navigator.sendBeacon` is stubbed in tests to capture the end-session payload.
- Ordering is test-after: implement each layer, then run that layer's tests (plan Steps 2–5 name the files per layer). Tests that drove the removed sample flow are rewritten to drive a real file upload through the dropzone input.

## Commands (unit-scoped, run from the workspace root)

API client tests:

```
cd web && ./node_modules/.bin/vitest run src/lib/api.test.ts
```

Tab-session tests:

```
cd web && ./node_modules/.bin/vitest run src/test/tab-session.test.tsx
```

Workspace shell and integration tests:

```
cd web && ./node_modules/.bin/vitest run src/test/shell.test.tsx src/test/integration.test.tsx
```

Accessibility tests:

```
cd web && ./node_modules/.bin/vitest run src/test/a11y.test.tsx
```

Lint checks for this unit:

```
cd web && ./node_modules/.bin/eslint src/lib/api.ts src/components/workspace-shell.tsx src/components/navbar.tsx src/components/upload-dropzone.tsx
```

Coverage floor — its own command, run last and on its own (from `web/`):

```
cd web && ./node_modules/.bin/vitest run --coverage
```

## Expected Coverage Targets

- Project floor: the Vitest coverage thresholds configured in `web/` (80%) apply to the assembled web suite and are measured by Build and Test on the full suite; a unit-scoped run does not judge the floor, and thresholds must never be lowered to make a unit run pass. If the coverage command exits non-zero only on thresholds while every selected test passes, record that with the unit's results — it is not a failed test.

## Mocking and Stubbing Guidance

- HTTP: extend the existing `happyRoutes` fake with the session endpoints (`POST /session/register`, `POST /session/heartbeat`, `POST /session/reset` or the final U2 paths from the regenerated types); assert beacon payloads from the `sendBeacon` stub, not from fetch calls.
- Time: use Vitest fake timers for the 5 s heartbeat and 30 s stale pruning; never sleep real seconds.
- File upload: drive the hidden file input with a `File` object through the same dropzone path a user takes, replacing the old `load-sample` test trigger.

## Test Data Management

- Slab/sim/chat fixtures stay in `web/src/test/setup.ts`; the removed sample-upload fixtures are deleted with the flow, not hidden.
- No test depends on a running backend, real timers beyond the fake clock, or asset files on disk.
