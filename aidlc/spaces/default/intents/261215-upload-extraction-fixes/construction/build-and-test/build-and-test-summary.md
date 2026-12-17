# Build and Test Summary — 261215-upload-extraction-fixes

## Overall Build Status and Prerequisites

Build succeeds (`compileall` + `next build`); every executed test command passed. Prerequisites are recorded in `build-instructions.md`: project virtualenv, installed web dependencies, and (for the live-model check only) a loopback Ollama server, which was present with `qwen2.5:7b-instruct` pulled.

## Test Type Inventory

- Unit tests per unit (Minimal strategy): U1 `tests/` (pytest, fakes), U2 `tests_u2/` (pytest + TestClient fakes), U3 `web/src/test/` + `web/src/lib/api.test.ts` (Vitest + jsdom harness).
- Integration tests inside the suites above: U1 parse→extract with fakes, U2 API/TestClient flows and stub-transport client tests, U3 shell/integration flows on fetch fakes. Run in Node/jsdom, not a real browser engine.
- No additional instruction files: Minimal strategy generates none (no separate performance/security instruction files; performance and security-relevant checks are the existing suites' latency, loopback, and wipe tests).
- Live-model end-to-end check against a real IRS PDF through the real pipeline (local Ollama), executed in Step 9 as assembled-system evidence.

## Coverage Expectations

- U1 (`u1_extraction`): 80% line + branch (project floor, `--cov-fail-under=80`).
- U2 (`u2_api`): 80% line + branch.
- U3 (`web/`): configured Vitest thresholds (80%).
- Floors are measured on the assembled suites in Step 9, never by lowering a threshold.

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| T-NFR1a | requirements.md NFR1 | Deterministic pre-parse under 15 s per document | 2.43 s (36-page live PDF) | test-results.md live check | build-and-test | Met |
| T-NFR1b | requirements.md NFR1 | Deterministic tax calculation under 100 ms p95 | p95 0.079 ms over 200 calls (max 0.127 ms) | test-results.md live check; tests_u2 engine suite | build-and-test | Met |
| T-NFR1c | requirements.md NFR1 + FR1.2 | Per-call model timeout 180 s default; at most 3 sequential logical model calls per extraction | Defaults verified by tests; live extraction completed in one 28.16 s call | tests_u2 config/model tests; test-results.md | build-and-test | Met |
| T-NFR2 | requirements.md NFR2 + FR2.3 | Extracted figures match source tables (2025: 30000/22500/15000/15000; 2026: 32200/24150/16100/16100) | Live 2026 deductions exact (32200/24150/16100/16100), 7 brackets/status | test-results.md live check; U1 targeted tests | build-and-test | Met |
| T-NFR3 | requirements.md NFR3 | Loopback-only model endpoint, no cloud/telemetry; wiped rows not recoverable from the store file | Loopback validation + raw-bytes wipe assertion pass | tests_u2 config/store suites | build-and-test | Met |
| T-NFR4 | requirements.md NFR4 | Wipe/eviction atomic and idempotent; single-flight preserved | Epoch/cascade/compensation suites pass (155 tests_u2) | tests_u2/test_store.py, test_api.py | build-and-test | Met |
| T-NFR5 | requirements.md NFR5 + Testing Contract | `make check` and `make check-web` green; 80% coverage floors (U1/U2/Web) | All gates pass; coverage U1 93.65%, U2 90.94%, Web 95.96% lines / 90.53% branches | test-results.md (component-wise `make check` evidence + `make check-web` run) | build-and-test | Met |
| T-NFR6 | requirements.md NFR6 + FR3.1 | Upload control keyboard/AT operable, no jsx-a11y violations | a11y suite (axe + keyboard walk) 7 passed; ESLint clean | tests + eslint runs in test-results.md | build-and-test | Met |
| T-BROWSER | requirements.md FR5.2 (tab session) | Tab registry/last-tab behaviour in a real browser | jsdom (Vitest) only: 90 web tests passed; no real browser engine ran | test-results.md browser-evidence note | build-and-test | Unverified |
| T-CI | Testing Contract (team posture) | CI execution before merge | N/A — the plan runs no CI Pipeline | aidlc-state.md (ci-pipeline SKIP) | ci-pipeline | N/A |

## Readiness Assessment

- Build-ready: yes — production web build and Python compile succeed.
- Test-ready: yes — every executed command passed (U1 87, U2 155, U3 90 tests; assembled Ruff/Black/mypy and `make check-web` green; live-model extraction correct).
- Deployment-ready: the app deploys by the existing single local command (`make up`); no deployment stages run in this scope. Exception at the gate: T-BROWSER is Unverified because tab-session behaviour ran only in jsdom, not a real browser engine — said at the gate per the stage rules, not a failure of this stage.
- Cross-unit traceability: all 25 FRs covered; NFR1–NFR6 verified by the matrix above (see `cross-unit-traceability.md`).
- Known limitations: the affirmed 15-query golden retrieval eval suite still does not exist (declared `eval` marker with no tests, found in Reverse Engineering); it is not a target of this bugfix's requirements (NFR5 names the `make` gates) and remains a pre-existing gap. Two review minors accepted at the Code Generation gate remain open by that decision: fresh-tab retained-year discovery (U3 R-05) and malformed-registry-entry handling (U3 R-06) — recorded there, not hidden here.
