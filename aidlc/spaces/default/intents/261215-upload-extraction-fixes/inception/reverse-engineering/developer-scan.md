## Developer Code Scan Results

Scan of repo `taxlens-ai` at `/home/kumar/taxlens-ai`, snapshot paths `["./"]`,
depth Minimal, read-only. No tests, builds, servers or programs were run. The
repository is **not a git repository**, so no commit hash was recorded.

### Scan Coverage

- **Analyzed deeply**:
  - `u1_extraction/parser.py` (633 lines) - PDF pre-parser, candidate
    recognition, normalization, deduction and year detection, sample resolution
  - `u1_extraction/extractor.py` (481 lines) - prompt construction, model call,
    reply parsing, completeness and invariant checks, repair retries, assembly
  - `u1_extraction/models.py` (120 lines) - Contract 1 shared Pydantic models
  - `u1_extraction/errors.py` (70 lines) - `RefusalCode`, `ExtractionRefused`,
    `ModelUnavailable`, `PersistenceError`
  - `u1_extraction/ports.py` (75 lines) - `ModelClientPort`, `PersistencePort`,
    timeout constants
  - `u1_extraction/__init__.py` (61 lines) - the public Contract 1 surface
  - `u1_extraction/assets/README.md` - bundled sample document contract
  - `u2_api/main.py` (562 lines) - app factory, middleware, error handlers,
    all six routes, U1 pipeline adapter, JSON logging
  - `u2_api/config.py` (112 lines) - `Settings`, loopback guard, defaults
  - `u2_api/model_client.py` (150 lines) - OpenAI-compatible local client
  - `u2_api/engine.py` (195 lines) - Decimal tax engine and year-over-year diff
  - `u2_api/retrieval.py` (201 lines) - chunking, RRF fusion, relevance floor
  - `u2_api/copilot.py` (422 lines) - grounded prompt, bounded tool loop,
    citation grounding check, abstention
  - `u2_api/store.py` (555 lines) - SQLite schema, FTS5, sqlite-vec, turns
  - `u2_api/models.py` (324 lines) - entities, `Money`/`InputMoney`/
    `DisplayMoney`, Contract 2 DTOs
  - `u2_api/errors.py` (48 lines) - `ApiErrorCode`, `ApiException`
  - `u2_api/__init__.py` (16 lines)
  - `web/src/lib/api.ts` (378 lines) - typed client, single-flight FIFO queue,
    error mapping, 429 retry
  - `web/src/lib/api-types.ts` (550 lines, generated from the OpenAPI snapshot;
    `paths` and schema names read)
  - `web/src/lib/constants.ts`, `labels.ts`, `palette.ts`, `format.ts`
  - `web/src/hooks/use-slabs.ts`, `use-chat.ts`, `use-simulate.ts`
  - `web/src/components/workspace-shell.tsx` (303 lines) - the shared workspace
    state and split-pane layout
  - `web/src/components/upload-dropzone.tsx` (77 lines) - the intent's lint
    target, read in full
  - `web/src/components/navbar.tsx`, `copilot-dock.tsx`, `slab-table.tsx`,
    `bracket-bar.tsx`, `kpi-cards.tsx`, `income-slider.tsx`,
    `simulator-panel.tsx`, `reconciliation-strip.tsx`, `preset-chips.tsx`,
    `suggested-prompts.tsx`, `chat-composer.tsx`, `message-feed.tsx`,
    `message-bubble.tsx`, `citation-pill.tsx`, `tool-call-trace.tsx`,
    `load-sample-button.tsx`, `year-status-control.tsx`, `reset-button.tsx`
    (component contract and exports)
  - `web/src/components/ui/badge.tsx`, `button.tsx`, `collapsible.tsx`,
    `input.tsx`, `table.tsx`
  - `web/src/app/layout.tsx`, `web/src/app/page.tsx`
  - `web/.eslintrc.json`, `.prettierrc`, `.prettierignore`, `.gitignore`,
    `tsconfig.json`, `next.config.mjs`, `vitest.config.ts`,
    `tailwind.config.js`, `postcss.config.js`, `package.json`
  - `web/openapi/taxlens-api.json` - OpenAPI 3.1.0 snapshot (paths and schemas
    enumerated)
  - `tests/conftest.py`, `tests/helpers.py`; `tests_u2/conftest.py`,
    `tests_u2/helpers.py` (fixtures and doubles)
  - `tests/test_parser.py` (deduction-recognition cases, sample resolution,
    year detection), `tests/test_extractor.py`, `tests/test_models.py`,
    `tests/test_ports.py`, `tests/test_integration.py` (test names and the
    deduction assertions)
  - `tests_u2/test_api.py`, `test_engine.py` (golden case plus the benchmark
    test), `test_copilot.py`, `test_retrieval.py`, `test_store.py`,
    `test_models.py`, `test_integration.py` (test names and key assertions)
  - `web/src/test/a11y.test.tsx` (read in full), `setup.ts` (harness shape)
  - Root: `pyproject.toml`, `Makefile`, `.gitignore`, `.gitattributes`,
    `requirements.txt` (manifest header and resolved versions), `vision.md`,
    `.env` (variable names only, values not read)

- **Skimmed only**:
  - `web/src/test/copilot.test.tsx`, `integration.test.tsx`, `shell.test.tsx`,
    `simulator.test.tsx`, `slab-table.test.tsx` - test names and counts only
  - `web/src/lib/api.test.ts`, `format.test.ts` - test names only
  - `mockup.html` (754 lines) - document head, CSS tokens and script tags only;
    treated as the visual specification, not as application source
  - `u1_extraction/assets/*.pdf` - presence and byte size only; PDF contents
    were not parsed
  - `requirements.txt` - resolved versions for the direct dependencies only
  - `AGENTS.md` - the non-AI-DLC prose only; the AI-DLC-marked sections are out
    of scope by instruction

- **Left out** (not opened):
  - `.venv/` - Python dependencies
  - `web/node_modules/` - Node dependencies
  - `web/.next/` - Next.js build output
  - `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/` - tool caches
  - `web/coverage/` and `.coverage` - coverage output
  - `web/tsconfig.tsbuildinfo` - incremental build state (gitignored)
  - `taxlens.db`, `taxlens.db-shm`, `taxlens.db-wal` - runtime SQLite data
  - `.aidlc/`, `aidlc/`, `.opencode/` - AI-DLC's own install and record

### Packages Found

- `u1_extraction` - library - Python 3.11+ - deterministic PDF pre-parser and
  Qwen slab extractor; publishes Contract 1 (shared models, typed errors, ports)
- `u2_api` - service - Python 3.11+ (FastAPI) - REST surface, deterministic tax
  engine, hybrid retrieval, grounded copilot, SQLite store; implements Contract 2
- `u1-extraction-pipeline` - distribution - `pyproject.toml` - one PEP 621
  project packaging both Python packages above
- `tests` - test package - pytest - U1 unit and integration suite
- `tests_u2` - test package - pytest - U2 unit and integration suite
- `taxlens-web` - application - TypeScript / React - Next.js 15 App Router
  split-pane workspace (U3)

### Build System

- **Type**: two toolchains under one `Makefile`.
  - Python: PEP 621 `pyproject.toml` with a uv-compiled, hash-pinned
    `requirements.txt`; ruff + black + mypy (strict) + pytest/pytest-cov.
  - Web: npm with `package-lock.json`; prettier + eslint + `tsc --noEmit` +
    vitest (v8 coverage) + `next build`.
- **Config Files**: `pyproject.toml`, `requirements.txt`, `Makefile`,
  `web/package.json`, `web/package-lock.json`, `web/tsconfig.json`,
  `web/vitest.config.ts`, `web/.eslintrc.json`, `web/.prettierrc`,
  `web/next.config.mjs`, `web/tailwind.config.js`, `web/postcss.config.js`
- **Build Dependencies**:
  - `u2_api` -> `u1_extraction` (imports Contract 1 models, errors, ports,
    `PdfPreParser`, `SAMPLE_DOCUMENTS`, `resolve_sample_asset`)
  - `u1_extraction` -> no project-internal dependency (leaf)
  - `tests` -> `u1_extraction`
  - `tests_u2` -> `u1_extraction` + `u2_api`
  - `taxlens-web` -> `u2_api` over HTTP only (no shared code; types come from
    the checked-in OpenAPI snapshot)
- **Commands**: `make check` (ruff, black --check, mypy, both pytest suites with
  `--cov-fail-under=80`, then `check-web`); `make serve` (uvicorn factory
  `u2_api.main:create_app` on 127.0.0.1:8000); `make dev` (Next dev on :3000);
  `make up` (both).

### APIs Discovered

- **REST/HTTP JSON** - `u2_api/main.py` - 6 endpoints: `GET /health`,
  `POST /documents` (multipart `file` or `sample=true`), `GET /slabs`
  (`tax_year`, `filing_status`), `POST /simulate`, `POST /chat`, `GET /diff`
  (`prior_year`, `uploaded_year`, `filing_status`)
- **OpenAPI contract snapshot** - `web/openapi/taxlens-api.json` - OpenAPI
  3.1.0, "TaxLens AI API" 1.0.0; 19 component schemas; generates
  `web/src/lib/api-types.ts` via `npm run generate:api-types`
- **Internal Python port protocols** - `u1_extraction/ports.py` -
  `ModelClientPort` (2 methods: `chat`, `embed`) and `PersistencePort`
  (4 methods: `save_document`, `save_slab_set`, `get_slabs`, `list_slab_sets`)
- **Outbound OpenAI-compatible HTTP** - `u2_api/model_client.py` - 2 paths:
  `POST {LOCAL_LLM_BASE_URL}/chat/completions`, `POST {…}/embeddings`
- **Error envelope** - every failure returns `{code, message, detail?}` with
  one of nine `ApiErrorCode` values
- **No authentication on any surface**: the API is bound to loopback and allows
  exactly one browser origin (`http://localhost:3000`)

### Frameworks & Libraries

Python (direct, declared ranges; resolved pins from `requirements.txt`):

- fastapi - `>=0.115,<1` (resolved 0.168.1) - HTTP surface
- starlette - (resolved 1.10.0) - ASGI foundation, TestClient
- pydantic - `>=2.7,<3` (resolved 2.14.4) - models, validation, JSON schema
- pdfplumber - `>=0.11,<1` (resolved 0.11.11) - PDF text and table extraction
- pdfminer-six - (resolved 20260107) - pdfplumber's engine
- httpx - `>=0.27,<1` (resolved 0.29.0) - local model HTTP client
- sqlite-vec - `>=0.1,<1` (resolved 0.1.9) - vector index in SQLite
- uvicorn - `>=0.30,<1` (resolved 0.57.0) - ASGI server
- python-multipart - `>=0.0.9,<1` (resolved 0.0.34) - multipart upload parsing
- ruff 0.17.7, black 25.12.0, mypy 1.20.2, pytest 9.2.0, pytest-cov 7.1.0 (dev)

Web (exact pins in `web/package.json`):

- next 15.5.29, react 19.1.10, react-dom 19.1.10 - App Router UI
- typescript 5.9.3 - strict type checking
- tailwindcss 3.4.19, postcss 8.5.35, autoprefixer 10.7.1 - styling
- vitest 2.1.9, @vitest/coverage-v8 2.1.9, jsdom 25.0.1,
  @testing-library/react 16.3.3, @testing-library/user-event 14.6.15,
  @testing-library/jest-dom 6.10.0 - tests
- axe-core 4.14.1 - accessibility assertions
- eslint 8.57.1, @typescript-eslint/* 7.18.0, eslint-plugin-react-hooks 4.6.2,
  eslint-plugin-jsx-a11y 6.10.2 - linting
- prettier 3.10.3 - formatting
- openapi-typescript 7.13.0 - API type generation

### Test Coverage

- **Test Directories**: `tests/` (U1, 73 test functions), `tests_u2/` (U2,
  110 test functions), `web/src/lib/*.test.ts` + `web/src/test/` (U3, 73
  Vitest cases across 8 files)
- **Test Frameworks**: pytest 9 with `pytest-cov` for Python; Vitest 2 with
  `@vitest/coverage-v8`, jsdom and Testing Library for the web workspace;
  `axe-core` for accessibility
- **Coverage Config**: present on both sides and enforced at 80%.
  - Python: `[tool.coverage.run] branch = true`, `source = ["u1_extraction",
    "u2_api"]`, `[tool.coverage.report] fail_under = 80`; `make test-u1` /
    `test-u2` add `--cov-branch --cov-fail-under=80` per package.
  - Web: `vitest.config.ts` `coverage.thresholds` lines/branches/functions/
    statements all 80, with `src/app/**`, the generated types and the test
    harness excluded.
- **Declared markers**: `eval` (the 15-query golden retrieval suite) and
  `benchmark` in `[tool.pytest.ini_options]`. `benchmark` is used once
  (`tests_u2/test_engine.py`, p95 under 100 ms); **no test carries the `eval`
  marker**, so the declared 15-query golden suite has no implementation on disk.
- **Test doubles**: every Python test runs with a fake `ModelClientPort` and an
  in-memory `PersistencePort` (U1) or a temp-file SQLite store plus a fake
  pipeline (U2); no test touches a live model server or the network. The web
  tests install a `fetch` fake (`web/src/test/setup.ts`, `happyRoutes`).

### Code Quality Indicators

- **Linting**:
  - Python: ruff (`pyproject.toml`, `select = ["E","F","I","B","UP","SIM"]`,
    line-length 100, `tests/*` ignores `B011`), black (100 cols), mypy `strict`
    over `u1_extraction` and `u2_api` with `warn_unreachable`.
  - Web: `web/.eslintrc.json` extends `eslint:recommended`,
    `@typescript-eslint/recommended`, `react-hooks/recommended` and
    `jsx-a11y/recommended`; adds `@typescript-eslint/no-explicit-any: error`
    and a `no-restricted-syntax` ban on `dangerouslySetInnerHTML`; prettier
    (100 cols, double quotes, semicolons, trailing commas).
  - Suppressions are minimal and each is annotated: one `# noqa: BLE001`
    (`u2_api/main.py:217`, justified - U1 classifies corrupt and encrypted
    PDFs) and three `# type: ignore` in tests.
- **CI/CD**: **absent**. There is no `.github/workflows/`, `.gitlab-ci.yml`,
  `Jenkinsfile` or any other pipeline file; the repository is not a git
  repository. All gates are the local `make check` / `make check-web` targets.
- **Documentation**:
  - No root `README.md`. The `u1_extraction/assets/README.md` is the only
    README in the tree.
  - `vision.md` is a substantial product/vision specification (problem
    statement, scope, non-goals, stack, UI blueprint directive, verification
    gates) and `mockup.html` is the authoritative visual prototype.
  - Module docstrings are consistently excellent: every Python module opens
    with a docstring naming the business rules it implements (`BR1.1-BR1.3`,
    `BR2.6b`, `NFR5.1`, ...) and the contract it serves. Public functions and
    classes carry docstrings; inline comments explain the non-obvious
    ("A reasoning model can spend the whole output budget thinking...").
  - Web components carry one-line JSDoc comments naming the accessibility or
    contract intent (for example `upload-dropzone.tsx` explaining why the
    control is a native `<label htmlFor>` and why the input is `sr-only` rather
    than `display:none`).
- **Naming clarity**: good - `PdfPreParser`, `SlabExtractor`, `Retrieval`,
  `Copilot`, `SingleFlightQueue`, `describeError`, `round_display`.
- **Function size**: good - most functions are short; the longest units are
  `Store` (555 lines across many small methods), `Copilot` (422) and
  `PdfPreParser.parse` (about 120 lines), each single-purpose.
- **Error handling**: strong - typed errors at every boundary
  (`ExtractionRefused` with a `RefusalCode` and optional `rule`,
  `ModelUnavailable` with a reason, `PersistenceError`, `ApiException`), one
  envelope for every failure, and a catch-all handler that never leaks a stack
  trace.
- **Duplication**: low. The one deliberate mirror is the retry policy: the
  extractor retries once on `timeout`/`unreachable` (`extractor.py:293-308`)
  and `LocalModelClient` independently retries once on the same reasons
  (`model_client.py:89-103`), so a single failing model call can be attempted
  up to four times end to end.

### Technical Debt Signals

- **Empty model reply with no diagnostic beyond `finish_reason`**
  (`u1_extraction/extractor.py:143-151`): an empty content is reported as "the
  model returned an empty reply" unless `finish_reason == "length"`. The
  output budget is a process-wide `max_tokens` (`config.py:29`,
  `model_client.py:118`), so a reasoning model that spends the budget thinking
  surfaces as a generic 422 rather than as a budget problem.
- **Standard-deduction pairing is positional** (`u1_extraction/parser.py:574-591`):
  a row's statuses and dollar amounts are zipped in order when the counts match,
  and only `statuses[0]` is kept when there is one amount. Nothing constrains
  the scan to the page or column that owns the standard-deduction section, so a
  row whose cells arrive in a different order, or a page carrying an unrelated
  table that happens to mention "standard deduction", can attribute an amount
  to the wrong status.
- **Deduction scan is page-wide** (`parser.py:566-602`): `_detect_deductions`
  walks every page and accepts any page whose text mentions "standard
  deduction", then also accepts any line of such a page that names one status
  and one amount. Ordering across pages is the document's page order, not the
  document year; the year preference is applied later in the extractor
  (`extractor.py:443-459`), so a first-page section still wins when the years
  tie.
- **`zip` pairing assumes equal cell order** (`parser.py:580-585`): with two
  statuses and two amounts the pairing is by position only.
- **The `eval` pytest marker is declared but unused** (`pyproject.toml`):
  the 15-query golden retrieval suite named in `vision.md` gate 4 and in
  `team.md` has no test on disk.
- **The OpenAPI snapshot is hand-carried**: `web/openapi/taxlens-api.json` is
  checked in and `web/src/lib/api-types.ts` is generated from it, but nothing
  regenerates the snapshot from the running app, so the contract can drift from
  `u2_api/main.py` silently.
- **No CI pipeline**: the 80% floors, lint and type gates exist only as local
  Make targets; nothing enforces them on a change that bypasses `make check`.
- **Runtime data in the project root**: `taxlens.db` (3.3 MB) plus `-shm` and
  `-wal` sit beside the source and are not covered by the root `.gitignore`
  (which lists only AI-DLC paths), so a future `git init` would commit them.
- **`requirements.txt` pins a pre-release-era Starlette** (1.10.0) against which
  the suite needs a deprecation-filter carve-out (`pyproject.toml`
  `filterwarnings`), a sign the pin and the test harness are only loosely
  aligned.
- **`web/src/components/upload-dropzone.tsx:50-62`**: the clickable `<label>`
  carries an `onClick` handler and no keyboard counterpart, which is what the
  enabled `plugin:jsx-a11y/recommended` ruleset reports; the component is used
  only from `navbar.tsx:70` and is driven in tests by `data-testid`.

## Handoff Summary

- **Intent-relevant finding**: four distinct defects are visible in the source,
  matching the intent description one for one.
  1. **Truncated or empty model reply surfaces as HTTP 422.** The reply budget
     is `LOCAL_LLM_MAX_TOKENS` -> `Settings.max_output_tokens`
     (`u2_api/config.py:29,68,96`) -> `LocalModelClient(max_tokens=…)`
     (`u2_api/main.py:254`) -> the `max_tokens` payload field
     (`u2_api/model_client.py:118`). `_parse_reply`
     (`u1_extraction/extractor.py:143-151`) raises `_InvalidReply` for empty
     content and only names the budget when `finish_reason == "length"`; the
     extractor then refuses with `INVARIANT_VIOLATION` (`extractor.py:206-211`,
     `234-241`) and `upload_document` maps every `ExtractionRefused` to
     **422 `EXTRACTION_REFUSED`** (`u2_api/main.py:420-428`).
  2. **Bundled sample documents.** `SAMPLE_DOCUMENTS` maps `2024-40` and
     `2025-32` to `rev-proc-2024-40.pdf` and `rev-proc-2025-32.pdf`
     (`u1_extraction/parser.py:36-40`); `resolve_sample_asset` raises a
     `corrupt_pdf` refusal naming the expected path when the file is absent
     (`parser.py:396-409`), and `POST /documents` with `sample=true` reads
     `sorted(SAMPLE_DOCUMENTS)[-1]` = `2025-32` (`u2_api/main.py:410-413`).
     Both PDFs are present now (`assets/rev-proc-2024-40.pdf` 249,076 bytes,
     `assets/rev-proc-2025-32.pdf` 260,406 bytes), so the missing-asset state is
     the one the intent describes as prior, not current.
  3. **Standard deduction read from the wrong page and column.**
     `PdfPreParser._detect_deductions` (`u1_extraction/parser.py:560-610`)
     scans every page, gates on `_DEDUCTION_CONTEXT_RE` over page or table text
     (`parser.py:79`), then pairs `_statuses_in_text` with `parse_money_values`
     positionally: `zip` when the counts match, `statuses[0]` when there is one
     amount, skip otherwise (`parser.py:576-591`). The chosen source is the
     first match for the status, year-filtered only afterwards in
     `SlabExtractor._deduction_for` (`extractor.py:439-471`), and the model's
     own value is replaced by it (`extractor.py:452-459`).
  4. **Two jsx-a11y lint errors in the upload dropzone.**
     `web/src/components/upload-dropzone.tsx:50-62` renders a `<label>` with an
     `onClick` handler and no keyboard handler, under an ESLint config that
     extends `plugin:jsx-a11y/recommended` (`web/.eslintrc.json:11`), and
     `make check-web` fails on any eslint error (`Makefile:47-50`). This was
     inferred from reading the component and the config; ESLint was not run.
- **Risks / follow-up**:
  - The endpoint names in the intent brief (`/tax`, `/copilot`) do not exist;
    the real surface is `/simulate` and `/chat` (plus `/diff`, which the brief
    does not mention). Any downstream stage must use the source names.
  - `u2_api/main.py` saves slab sets a second time (`main.py:429-430`) after
    `SlabExtractor.extract` already persisted them through the same `Store`
    (`extractor.py:270-272`), so every upload writes each set twice. The write
    is idempotent by `(tax_year, filing_status)`, but the duplication is worth
    preserving as a known behaviour.
  - There is no `docs/` directory and no root `README.md`; `vision.md` and
    `mockup.html` are the only project-level documentation.
  - No CI exists, so the 80% coverage floors and the `eval` golden suite are
    local-only and currently unenforced; the `eval` marker has no test.
  - The repository is not a git repository, so no commit hash, diff baseline or
    blame is available to any later stage.
  - PDF page counts, table geometry and the real page on which each revenue
    procedure prints its standard-deduction table were **not** verified - the
    scan is static and did not parse the bundled PDFs. Fixing defect 3 needs
    that measurement, not an assumption.
