# Build and Test Summary - TaxLens AI

## Overall Build Status

SUCCESS for the executed commands: `make check` exits 0 (Python lint/types clean, 69 + 116 + 71 tests passing, coverage floors met, Next.js production build succeeds). Two advisory gaps are recorded in the matrix (T-08 golden eval dataset, T-10 real-browser run).

## Prerequisites

See `build-instructions.md` (Python venv, Node on PATH, Ollama only for live runs).

## Test Type Inventory

| Type | File | Status |
|---|---|---|
| Unit (per component) | per-Unit `unit-test-instructions.md` | Generated and run |
| Integration (cross-unit boundaries) | `integration-test-instructions.md` | Generated and run |
| Contract fixtures | `web/src/test/integration.test.tsx` (Contract 2 mocks) | Run |
| Accessibility | `web/src/test/a11y.test.tsx` (jsdom + axe) | Run |
| Performance benchmarks | pytest `benchmark` marker inside the suites | Run with the default suite |
| Security | offline gitleaks + dependency scanning (release step) | Instruction only; no hosting |

No performance-test-instructions or security-test-instructions files are produced: the Standard strategy requires only the integration file, and the local-only plan has no deployed environment.

## Coverage Expectations

| Scope | Expectation | Actual |
|---|---|---|
| Project floor | 80% line + branch | Met (92.63 / 90.84 / 96.66-92.23) |
| u1-extraction-pipeline | 80% | 92.63% |
| u2-tax-rag-api | 80% | 90.84% |
| u3-split-pane-ui | 80% | 96.66% lines / 92.23% branches |

## Target Verification Matrix

(see `test-results.md` for the full matrix; summary: T-01..T-07 Met, T-09 N/A (CI Pipeline later), T-08 and T-10 Unverified)

## Readiness Assessment

- Build-ready: yes.
- Test-ready: yes for everything locally executable.
- Deployment-ready: not applicable - local-only app (no deployment stage in practice).

## Known Limitations

- **T-08**: the 15-query golden Q&A/math eval dataset does not exist yet; the marker and runner config are in place.
- **T-10**: the UI was exercised in jsdom, not a real browser engine. The accessibility and interaction checks ran in jsdom; only a run in a real browser engine would make browser-behaviour targets Met.
- The bundled sample PDFs are not in the workspace, so sample loading returns a refusal until they are placed under `u1_extraction/assets/`.
