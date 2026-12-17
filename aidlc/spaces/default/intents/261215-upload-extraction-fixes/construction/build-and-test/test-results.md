# Test Results — 261215-upload-extraction-fixes

## Build Status

- `.venv/bin/python -m compileall -q u1_extraction u2_api` — success.
- `make web-build` — success (Next.js production build; `/` 11.2 kB, 114 kB first load).

## Unit Test Results (per-unit commands, deduplicated, run once each)

| Command | Result |
|---|---|
| `.venv/bin/pytest tests/test_parser.py tests/test_extractor.py -q` | 63 passed |
| `.venv/bin/pytest tests/test_integration.py -q` | 7 passed |
| `.venv/bin/pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q` | 87 passed; coverage 93.65% (floor reached) |
| `.venv/bin/pytest tests_u2/test_store.py -q` | 23 passed |
| `.venv/bin/pytest tests_u2/test_api.py -q` | 55 passed |
| `.venv/bin/pytest tests_u2/test_copilot.py tests_u2/test_retrieval.py -q` | 29 passed |
| `.venv/bin/pytest tests_u2/ -q` | 155 passed |
| `.venv/bin/pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q` | 155 passed; coverage 90.94% (floor reached) |
| `cd web && ./node_modules/.bin/vitest run src/lib/api.test.ts` | 14 passed |
| `cd web && ./node_modules/.bin/vitest run src/test/tab-session.test.tsx` | 9 passed |
| `cd web && ./node_modules/.bin/vitest run src/test/shell.test.tsx src/test/integration.test.tsx` | 20 passed |
| `cd web && ./node_modules/.bin/vitest run src/test/a11y.test.tsx` | 7 passed |
| `cd web && ./node_modules/.bin/eslint src/lib/api.ts src/components/workspace-shell.tsx src/components/navbar.tsx src/components/upload-dropzone.tsx` | clean (no output) |
| `cd web && ./node_modules/.bin/vitest run --coverage` | 90 passed (9 files); 95.96% lines / 90.53% branches (above 80% thresholds) |

## Assembled Quality Gates

- `.venv/bin/ruff check .` — all checks passed.
- `.venv/bin/black --check .` — 35 files unchanged.
- `.venv/bin/mypy u1_extraction u2_api` — success, 16 source files.
- `make check-web` — passed (Prettier check, ESLint, `tsc --noEmit`, Vitest with coverage, Next.js production build). This is the same command set the project's `make check` runs for the web workspace; Python gates above are its other components, and the Python suites/coverage commands above are its test components, so the assembled `make check` gate is evidenced component-by-component without double-counting runs.

## Live-Model End-to-End Check

A temporary copy of IRS Rev. Proc. 2025-32 was downloaded to `/tmp` for this check only (not restored to `u1_extraction/assets/`), run through the real parser and extractor against the local Ollama model (`qwen2.5:7b-instruct`), and deleted afterwards with its temporary database.

- Deterministic pre-parse: **2.43 s** for the 36-page document; detected year 2026; both deduction sections found with page years (2025: MJ 31500 / HoH 23625 / S 15750 / MFS 15750; 2026: MJ 32200 / HoH 24150 / S 16100 / MFS 16100).
- Extraction: completed in 28.16 s (one logical model call), confidence `partial` with the single expected warning "each bracket's upper bound was taken from the next bracket's lower bound"; persisted deductions match the 2026 section exactly (32200 / 24150 / 16100 / 16100), 7 brackets per status, first brackets starting at 0 (MJ →24800, HoH →17700, S/MFS →12400).
- Tax calculation timing on the live-extracted 2026 single slabs: p50 0.046 ms, **p95 0.079 ms**, max 0.127 ms over 200 calls; tax for 120000 single = 17570.00.

## Browser-Evidence Note

Web behaviour (tab registry, shell flows, accessibility) was checked in Vitest/jsdom only — no real browser engine ran. Those results are integration evidence in a DOM emulator, not browser-engine evidence.

## Failures

- None. No build or test command failed, and no coverage threshold was lowered.
- Non-failing noise: a React `act(...)` stderr warning in the pre-existing `a11y.test.tsx` copilot-exchange test (all 90 web tests pass).

## Coverage Exclusions

- None added. No coverage-ignore pragmas were introduced or changed in this stage.
