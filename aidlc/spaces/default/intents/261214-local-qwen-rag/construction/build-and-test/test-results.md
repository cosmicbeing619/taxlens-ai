# Test Results - TaxLens AI

## Build Status

SUCCESS - `make check` (the human-approved Construction Verification Command) exited 0 at the final Unit checkpoint on 2026-12-15T07:27Z (proof: `.aidlc-construction-checkpoints/u3-split-pane-ui/unit.json`, command sha 4a5b5cf7...).

## Test Results

| Suite | Command | Total | Passed | Failed | Skipped | Coverage |
|---|---|---|---|---|---|---|
| U1 extraction (pytest) | `.venv/bin/pytest tests/` | 69 | 69 | 0 | 0 | 92.63% line+branch (floor 80) |
| U2 API (pytest) | `.venv/bin/pytest tests_u2/` | 116 | 116 | 0 | 0 | 90.84% (floor 80) |
| U3 UI (Vitest) | `cd web && npx vitest run --coverage` | 71 | 71 | 0 | 0 | 96.66% lines / 92.23% branches (floor 80) |
| Web production build | `cd web && next build` | - | - | - | - | Route `/` prerendered, 113 kB first load |

Total: 256 tests, 0 failures.

## Failure Details

None.

## Coverage Report

Project-wide floor (team practice: 80% line + branch) is met by every measured package: 92.63% (U1), 90.84% (U2), 96.66%/92.23% (U3).

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| T-01 | team.md Testing Posture - coverage floor | >= 80% line + branch | 92.63 / 90.84 / 96.66 lines, 92.23 branches | make check output | build-and-test | Met |
| T-02 | all unit-test instructions | all suites pass | 256 passed, 0 failed | make check output | build-and-test | Met |
| T-03 | team.md Code Style - types | mypy strict + tsc strict clean | both clean | make check output | build-and-test | Met |
| T-04 | team.md Code Style - lint/format | ruff, black, prettier, eslint clean | all clean | make check output | build-and-test | Met |
| T-05 | U3 plan - production build | next build succeeds | succeeded | make check output | build-and-test | Met |
| T-06 | team.md - latency budgets (benchmark tests are in the default suite) | ingestion < 15 s; tax calc < 100 ms | benchmark tests passed in the suite on this machine | make check output | build-and-test | Met |
| T-07 | NFR4 - WCAG AA (automated part) | 0 serious/critical axe violations | 0 in jsdom | web a11y tests | build-and-test | Met |
| T-08 | team.md - 15-query golden eval | 15/15 pass when retrieval or extraction changes | no golden dataset exists yet | - | (needs authoring) | Unverified |
| T-09 | CI execution before merge | run the tests in CI | CI Pipeline is still ahead in this plan | - | ci-pipeline | N/A - CI Pipeline, later in this plan, sets up CI to run these tests before merge |
| T-10 | Browser behaviour (NFR4 real-browser part) | runs in a real browser engine | only jsdom ran | - | - | Unverified |

## Loop-Back Log

(none - no loop-back fired)
