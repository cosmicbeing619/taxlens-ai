# Quality Gates - TaxLens AI

Upstream: `code-summary`, `build-and-test-summary`, `build-test-results`.

## Blocking Gates (a push to main stops on any failure)

| Gate | Rule | Enforced by |
|---|---|---|
| G1 Lint | ruff (Python), eslint (web) clean | make check |
| G2 Format | black, prettier clean | make check |
| G3 Types | mypy strict (Python), tsc strict no-any (web) | make check |
| G4 Coverage | >= 80% line + branch per package (currently 92.63 / 90.84 / 96.66) | pytest-cov, vitest coverage |
| G5 All tests green | 256 tests, zero failures | make check |
| G6 Web build | next build succeeds | make check |
| G7 Accessibility | zero serious/critical axe violations (jsdom) | web a11y suite |

## Advisory Gates (recorded, not blocking yet)

| Gate | Rule | Status |
|---|---|---|
| A1 Golden eval | 15-query Q&A/math suite | Not blocking until its dataset exists (T-08) |
| A2 Offline security scan | gitleaks + dependency scan before a release tag | Instruction only |
| A3 Real-browser run | Playwright smoke test | Not in the plan (T-10) |

## Gate Policy

- Gates are never bypassed by weakening thresholds; a threshold change is a team decision recorded in `team.md`.
- A failing gate blocks the push; fixing means fixing the cause, not the gate.

## Assumptions & Open Questions

None.
