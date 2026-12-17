# Code Quality Assessment - TaxLens AI

Assessment basis: static reading of every source file listed in
`code-structure.md`, the test suites' structure and assertions, and the
declared tool configuration. **Nothing was executed** - no tests, linters,
type checkers or builds were run for this scan, so every statement about
passing or failing is derived from configuration and source, not from a run.

## Summary

| Dimension | Rating | Basis |
|---|---|---|
| Naming clarity | Good | Self-documenting types and functions throughout; domain vocabulary is explicit |
| Function and file size | Good | Small single-purpose functions; three large but cohesive units (`Store`, `Copilot`, `main`) |
| Error handling | Good | Typed errors at every boundary, one envelope, no silent failures |
| Test presence | Good | 183 Python test functions and 73 web cases across every module; no network, no live model |
| Test coverage enforcement | Good (declared) | 80% branch floors on both sides, per package, in `make` targets |
| Duplication | Fair | One deliberate retry-policy mirror between extractor and model client |
| Dead code and suppressions | Good | No TODO/FIXME/HACK anywhere; three `# type: ignore` (tests only) and one justified `# noqa` |
| Linting | Good | ruff + black + mypy strict; eslint with `jsx-a11y` and no-`any`; prettier |
| Type safety | Good | mypy `strict` over both Python packages; TypeScript `strict: true` with no `any` allowed by lint |
| CI/CD | **Poor** | No pipeline of any kind; all gates are local |
| Documentation | Good (in code) / Fair (project level) | Excellent module and function docstrings; no root README and no `docs/` |
| Accessibility | Good (declared) | axe gate, keyboard-only test, ARIA wiring on primitives; one open lint failure in the upload control |
| Security posture | Good | Loopback enforcement, CSP, no `innerHTML`, `0700` data dir, whitelisted logs |

## Test Coverage

### Volume and shape

| Suite | Files | Test functions / cases | Style |
|---|---|---|---|
| `tests` (U1) | 7 | 73 | Unit per function plus an end-to-end parse-then-extract test, all with a fake model and in-memory persistence |
| `tests_u2` (U2) | 9 | 110 | Route-level via `TestClient`, unit per module, plus an integration test that drives the real `LocalModelClient` over a stub transport |
| `web/src` (U3) | 8 | 73 | Component behaviour, an axe-core gate, a keyboard-only walk, and direct tests of the queue and formatters |

Test functions per module: `test_parser.py` 25, `test_extractor.py` 24,
`test_api.py` 30, `test_engine.py` 17, `test_models.py` (U2) 16,
`test_copilot.py` 15, `test_retrieval.py` 11, `test_models.py` (U1) 11,
`test_integration.py` (U2) 11, `test_store.py` 10, `test_integration.py` (U1) 7,
`test_ports.py` 6.

### Coverage configuration

- Python: `[tool.coverage.run] branch = true`, `source = ["u1_extraction",
  "u2_api"]`; `[tool.coverage.report] fail_under = 80` with
  `exclude_lines` for `if TYPE_CHECKING:`, `raise NotImplementedError` and
  `...`. `make test-u1` and `make test-u2` each add `--cov-branch
  --cov-fail-under=80`, so the floor is enforced **per package**, not pooled.
- Web: `vitest.config.ts` thresholds are 80 for lines, branches, functions and
  statements, with `src/app/**`, `src/lib/api-types.ts` and `src/test/**`
  excluded. `make check-web` runs `vitest run --coverage`, so the floor gates
  the build.
- A coverage artifact exists on disk (`.coverage`, 122,880 bytes;
  `web/coverage/coverage-summary.json`), which shows the floors have been run
  locally at least once. The scan did not read their contents.

### What the tests actually protect

Strong, specific assertions rather than smoke tests:

- The engine has a "mockup golden case" with real bracket caps
  (`tests_u2/helpers.py` `MOCKUP_CAPS`), boundary tests on min-inclusive /
  max-exclusive behaviour, a reconciliation test, an AST test proving
  `engine.py` imports neither `httpx` nor `sqlite3`, and a p95 latency budget
  test under the `benchmark` marker.
- The U1 port suite walks `u1_extraction`'s AST and fails if any module imports
  `aiohttp`, `http`, `httpx`, `requests`, `sentry_sdk`, `socket`, `urllib` or
  `urllib3` (`tests/test_ports.py:55`), which makes "no network, no telemetry in
  the library" a test rather than a promise. The same suite pins the timeout
  constants to the contract values (60 s chat, 30 s embed) and asserts the port
  docstrings still document them.
- The API suite covers every route and every envelope code, including the
  4-document conflict, the 10 MB / 50-page caps, the 429 single-flight path and
  the model-unavailable mapping.
- The parser suite covers the statutory deduction phrasings, the "wrong page"
  guard (a credit phase-out page whose amounts must **not** become deductions),
  page-year attribution, candidate capping and sample resolution.
- The extractor suite covers prompt shape (tables plus schema only), the
  schema repair, the invariant repair, the final-bracket fallback, provenance
  attribution and the confidence rules.
- The copilot suite covers the bounded tool loop, grounding rejection,
  abstention and the four-turn history cap.
- The web suite asserts behaviour by `data-testid` and includes an axe-core
  gate that fails on any serious or critical violation plus a keyboard-only
  traversal that must reach the slider, a preset, the composer and a citation
  pill.

### Gaps

- **The declared `eval` marker has no test.** `pyproject.toml` registers
  `eval: the 15-query golden retrieval-quality suite`, and both `vision.md`
  (gate 4) and `team.md` require that suite, but no test carries the marker and
  no golden Q&A file exists. Retrieval quality is therefore unprotected: the
  retrieval tests assert mechanics (chunking, RRF scores, the floor), not answer
  quality over real documents.
- **No test ingests the bundled sample PDFs.** `resolve_sample_asset` is tested
  for path resolution and for the missing-file refusal, and the route test
  monkeypatches `resolve_sample_asset` to a temp file
  (`tests_u2/test_api.py:122`), so the actual `rev-proc-*.pdf` content never
  reaches the parser in any test. The two defects the current intent targets
  (sample assets, deduction page/column) sit exactly in that untested gap.
- **No end-to-end test spans the real model.** Correctly so for determinism, but
  it means prompt/reply interaction with the configured Qwen model is only
  covered by the fake.
- **No performance test on ingestion.** The 100 ms engine budget is asserted;
  the under-15 s ingestion budget named in `team.md` is not.

## Linting and Type Checking

### Python

- **ruff**: `select = ["E","F","I","B","UP","SIM"]` at line length 100, with
  `B011` ignored for both test packages and `.venv`/`web` paths excluded. A
  broad, modern rule set (bugbear, pyupgrade, simplify).
- **black**: line length 100, target py311, excluding the virtualenv and web
  build paths.
- **mypy**: `strict = true`, `warn_unreachable = true`,
  `show_error_codes = true`, over `u1_extraction` and `u2_api`, with
  `ignore_missing_imports` for the three untyped third-party modules
  (`pdfplumber`, `pdfminer`, `sqlite_vec`). Every module uses
  `from __future__ import annotations`, and every public function is annotated.
- **Suppressions**: exactly one in production code - `# noqa: BLE001` on
  `u2_api/main.py:217`, with the reason inline ("U1 classifies corrupt and
  encrypted PDFs"). Three `# type: ignore` comments exist, all in tests.

### Web

- **ESLint** extends `eslint:recommended`,
  `plugin:@typescript-eslint/recommended`, `plugin:react-hooks/recommended` and
  `plugin:jsx-a11y/recommended`, then adds two project rules that encode design
  decisions: `@typescript-eslint/no-explicit-any: error` and a
  `no-restricted-syntax` ban on `dangerouslySetInnerHTML` whose message cites
  NFR5.3.
- **TypeScript** is `strict: true` with `noImplicitOverride`, `isolatedModules`
  and `noEmit`; `tsc --noEmit` runs in `make check-web`.
- **Prettier** enforces one formatting style; the generated types and the
  OpenAPI snapshot are excluded so the tools stay idempotent.
- **Known failing state**: the enabled `jsx-a11y` ruleset reports the clickable
  `<label>` in `web/src/components/upload-dropzone.tsx:50-62` (an `onClick`
  with no keyboard counterpart). Because `make check-web` fails on any eslint
  error, this is currently a hard break in the local gate - which is exactly
  what the active intent records.

## CI/CD

**Absent.** There is no `.github/workflows/`, no `.gitlab-ci.yml`, no
`Jenkinsfile`, no `azure-pipelines.yml` and no `.circleci/`. The repository is
not a git repository at all, so no server-side gate could run.

The effective pipeline is local and manual:

```
make check      ruff check . && black --check . && mypy u1_extraction u2_api
                && pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80
                && pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80
                && make check-web

make check-web  prettier --check . && eslint . && tsc --noEmit
                && vitest run --coverage && next build
```

Consequences:

- Nothing prevents a change from landing without the gates, and there is no
  record of the last green run.
- `next build` runs only inside `check-web`, so a build break is discovered at
  the same moment as a lint break.
- `team.md` also names offline gitleaks and dependency scanning; no
  configuration for either exists in the tree.

## Documentation Quality

**In code: strong.** Every Python module opens with a docstring naming the
contract it serves and the business rules it implements (`BR1.1-BR1.3`,
`BR1.7`, `BR2.6b`, `NFR5.1`, `NFR6.6`), which makes the codebase traceable to a
requirements id without a separate matrix. Public classes and functions carry
docstrings that state behaviour *and* the reason for it - for example
`_reply_content` explaining why an empty reasoning-model message is "no reply"
rather than a stringified empty payload, and `Store.save_slab_set` stating its
atomic-replace guarantee. Inline comments are used sparingly and only where the
code cannot say it (pdfplumber's `cast(Any, source)` note, the CSP
`'unsafe-eval'` dev-only note, the `httpx`/Starlette deprecation carve-out).

**Web components: consistent.** Each component has a one-line JSDoc naming its
intent, and the accessibility decisions are documented where they are made
(`upload-dropzone.tsx` explains why the control is a native `<label htmlFor>`
and why the input is `sr-only` rather than `display:none`; `ui/table.tsx`
explains that semantics stay on the native `<table>`).

**Project level: thin.** There is no root `README.md` and no `docs/` directory.
`vision.md` is a genuine product specification, `mockup.html` is a working
visual prototype, and `u1_extraction/assets/README.md` documents the sample
contract - but there is nothing that tells a new contributor how to install,
run, or test the project beyond the `Makefile` itself. The task contract ids
(`BR1.1`, `NFR5.9`, ...) that the docstrings cite are not defined anywhere in
this repository, so a reader cannot resolve them from the tree.

## Technical Debt

Ordered by how much it constrains the next change.

1. **Deduction detection is positional and page-agnostic**
   (`u1_extraction/parser.py:560-610`). `_detect_deductions` scans every page,
   gates on the phrase "standard deduction" appearing in page or table text,
   then pairs statuses with amounts by position (`zip` when the counts match,
   `statuses[0]` when there is one amount). Nothing ties the scan to the page
   and column that own the standard-deduction table, and the extractor then
   **prefers the document's value over the model's**
   (`extractor.py:452-459`). A wrong pairing therefore silently overrides a
   correct model answer. This is the highest-leverage defect in the tree.
2. **Empty or truncated model replies surface as a generic 422**
   (`extractor.py:143-151`, `206-211`, `234-241`; `u2_api/main.py:420-428`).
   The output budget is a single process-wide `max_tokens`
   (`config.py:29` -> `model_client.py:118`), and only a
   `finish_reason == "length"` empty reply names the budget as the cause. A
   reasoning model that spends its budget produces "the model returned an empty
   reply", which reads as a document problem rather than a configuration one.
3. **No CI**, so every gate above is advisory in practice.
4. **The `eval` marker is declared and unused**; the 15-query golden suite that
   `vision.md` and `team.md` both require does not exist.
5. **The sample PDFs are untested**: no test parses the bundled assets, so
   their presence, page count, table geometry and deduction layout are
   unverified by the suite.
6. **Slab sets are written twice per upload**: `SlabExtractor.extract` persists
   through the port (`extractor.py:270-272`) and `upload_document` persists
   again (`main.py:429-430`). Idempotent by the `(tax_year, filing_status)`
   unique key, but it doubles the write and hides which layer owns persistence.
7. **Two independent retry policies** (`extractor.py:293-308` and
   `model_client.py:89-103`) both retry once on `timeout`/`unreachable`, so one
   logical call can reach the server up to four times, and there is no overall
   deadline - each attempt carries its own 60 s budget.
8. **The upload is read fully into memory before its size is checked**
   (`main.py:416` reads, `main.py:418` checks) and the PDF is opened twice
   (`_check_upload_caps` and then U1's parser).
9. **The OpenAPI snapshot can drift** from `u2_api/main.py`; nothing regenerates
   `web/openapi/taxlens-api.json` from the running app, and the snapshot
   declares only 200/422 per path while the runtime emits eight statuses.
10. **Runtime data lives in the source tree**: `taxlens.db` (3.3 MB) plus
    `-shm` and `-wal` are beside the code and are not covered by the root
    `.gitignore`.
11. **`app.state` service location** makes the six routes depend on string keys
    that neither the type checker nor OpenAPI can see, and forces the
    `request: Request` parameter on every route (which also keeps the routes
    synchronous).
12. **The resolved `starlette` 1.10.0 / `httpx` 0.29.0 pair needs a
    warning-filter carve-out** in `pyproject.toml`, a small but real sign of pin
    misalignment.
13. **No `README.md` and no `docs/`**, and the cited requirement ids are not
    defined in the tree.

## Security Observations

Good, with nothing to flag as a vulnerability in the scanned surface:

- Loopback-only model endpoint enforced at startup, not merely documented.
- CSP, `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer` on
  every route; `connect-src` limited to the configured API origin.
- A lint rule forbids `dangerouslySetInnerHTML`, so untrusted document text
  renders as React text.
- Prompt-injection posture is explicit: document text is data inside
  `<document>` tags, the extractor offers no tools, and the reply is
  schema-validated.
- The SQLite directory is created with mode `0700`; SQL is parameterised
  everywhere; the FTS query builds only quoted tokens from a `[A-Za-z0-9]+`
  scan.
- The catch-all handler never leaks a stack trace, and the log formatter emits a
  fixed field whitelist that excludes document text.
- No secrets in the tree: `.env` holds model names and a loopback URL only, and
  no credential, token or key appears anywhere in source or config.
- One assertion-style narrowing is used in production code
  (`main.py:415`, `main.py:535`); both are safe because the preceding checks
  guarantee the invariant, but they would vanish under `python -O`.
