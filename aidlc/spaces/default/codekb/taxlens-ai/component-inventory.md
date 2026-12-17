# Component Inventory - TaxLens AI

27 components across three units plus the toolchain. Names below are the
canonical component names; the reverse-engineering scope block in
`reverse-engineering-timestamp.md` repeats them verbatim.

## U1 PDF Pre-Parser (u1_extraction.parser)

- **Unit**: U1 extraction library. **Lines**: 633.
- **Responsibility**: turn a PDF into Markdown tables with provenance, fully
  deterministically. Reads pages through an injectable `PageReader`; recognizes
  slab candidates by cell pattern; normalizes rows; detects filing-status
  headings, standard-deduction sources and the tax year; caps candidate pages.
- **Key symbols**: `PdfPreParser`, `ParseResult`, `PageContent`, `PdfContent`,
  `NormalizedRow`, `DeductionSource`, `read_pdf_pages`, `table_to_markdown`,
  `normalize_cell`, `normalize_row`, `normalize_table`, `is_slab_candidate`,
  `detect_status_headings`, `detect_tax_year`, `resolve_sample_asset`,
  `MAX_CANDIDATE_PAGES`, `SAMPLE_DOCUMENTS`, `SAMPLE_ASSET_DIR`,
  `STATUS_HEADINGS`.
- **Depends on**: `pdfplumber`, `pdfminer.pdfdocument.PDFPasswordIncorrect`;
  internally `u1_extraction.models` and `u1_extraction.errors`.
- **Used by**: `u2_api.main.U1ExtractionPipeline`; `tests/test_parser.py`.
- **Contracts honoured**: BR1.1-BR1.3, BR1.7, BR1.9.
- **Notable behaviour**: raises `ExtractionRefused` for a corrupt/encrypted PDF,
  a page count above 50, no tables, no candidate table, or an undetectable year;
  caps candidates at 6 pages, prioritizing pages with both status headings and
  deductions; appends a warning when the cap drops a page or a row is
  unparseable.

## U1 Slab Extractor (u1_extraction.extractor)

- **Unit**: U1. **Lines**: 481.
- **Responsibility**: build the prompt (normalized tables plus the `SlabSet`
  JSON schema, nothing else), call the model once, parse and validate the reply,
  repair at most once for a schema error and once for an invariant violation,
  enforce completeness and invariants, attribute provenance, reconcile the
  standard deduction against the document, and persist through the port.
- **Key symbols**: `SlabExtractor`, `build_messages`, `RESPONSE_FORMAT`,
  `BracketDraft`, `SlabSetDraft`, `ExtractionReplySchema`, `RawBracket`,
  `RawSlabSet`, `RawReply`, `_SYSTEM_PROMPT`.
- **Depends on**: `pydantic`, `u1_extraction.models`, `.errors`, `.parser`
  (`ParseResult`), `.ports`.
- **Used by**: `u2_api.main.U1ExtractionPipeline`; `tests/test_extractor.py`.
- **Contracts honoured**: BR1.4, BR1.5, BR1.6, BR1.8, BR1.10, BR1.11.
- **Notable behaviour**: retries the model once on `timeout`/`unreachable`
  (`_MODEL_RETRIES = 1`); if the model keeps bounding the final bracket it drops
  the bound, re-validates, and flags the result with a warning instead of
  refusing; the document's deduction value wins over the model's, with a warning
  when they differ by more than 0.5%.

## U1 Shared Domain Models (u1_extraction.models)

- **Unit**: U1 (Contract 1). **Lines**: 120.
- **Responsibility**: the single definition of the domain vocabulary both
  Python units share.
- **Key symbols**: `FilingStatus`, `Confidence`, `TaxDocument`, `TaxBracket`,
  `SlabSet`, `ExtractionResult`, `ParsedTable`, `MIN_TAX_YEAR`,
  `MAX_TAX_YEAR`, `MAX_PAGE_COUNT`.
- **Depends on**: `pydantic` only.
- **Used by**: every other Python module in the tree.
- **Contracts honoured**: Contract 1; `extra="ignore"` on every model.

## U1 Typed Errors (u1_extraction.errors)

- **Unit**: U1 (Contract 1). **Lines**: 70.
- **Responsibility**: the error vocabulary every Python layer raises or
  translates.
- **Key symbols**: `RefusalCode` (5 codes), `ModelUnavailableReason` (3),
  `ExtractionRefused`, `ModelUnavailable`, `PersistenceError`.
- **Depends on**: the standard library only.
- **Used by**: `parser.py`, `extractor.py`, `u2_api.store`,
  `u2_api.model_client`, `u2_api.main`, both test suites.

## U1 Ports (u1_extraction.ports)

- **Unit**: U1 (Contract 1). **Lines**: 75.
- **Responsibility**: declare the two seams U2 must fill, with their timeout and
  error semantics.
- **Key symbols**: `PersistencePort` (4 methods), `ModelClientPort`
  (2 methods), `CHAT_TIMEOUT_SECONDS = 60.0`, `EMBED_TIMEOUT_SECONDS = 30.0`.
- **Depends on**: `typing.Protocol`, `u1_extraction.models`.
- **Satisfied by**: `u2_api.store.Store` (persistence),
  `u2_api.model_client.LocalModelClient` (model). Both satisfy them
  structurally, without inheritance.

## U1 Bundled Sample Assets (u1_extraction/assets)

- **Unit**: U1. **Files**: `README.md`, `rev-proc-2024-40.pdf` (249,076 bytes),
  `rev-proc-2025-32.pdf` (260,406 bytes).
- **Responsibility**: ship the two IRS revenue procedures the one-click sample
  path ingests through the same pipeline as an upload.
- **Key symbols**: `SAMPLE_DOCUMENTS = {"2024-40": ..., "2025-32": ...}` and
  `resolve_sample_asset` in `parser.py`.
- **Depends on**: nothing at runtime; read by `u2_api.main.upload_document`.
- **Contracts honoured**: BR1.9. A missing file is a `corrupt_pdf` refusal whose
  message names the expected path - never a crash.
- **Scan note**: the PDF *contents* were not parsed by this scan; only presence,
  size and the README contract were recorded.

## U2 API Application (u2_api.main)

- **Unit**: U2. **Lines**: 562.
- **Responsibility**: composition root, HTTP surface, middleware and error
  rendering. Builds `Store`, `LocalModelClient`, `U1ExtractionPipeline`,
  `Retriever` and `Copilot`; installs the single-flight and request-context
  middlewares, CORS and six exception handlers; serves six routes; owns the
  upload caps.
- **Key symbols**: `create_app`, `U1ExtractionPipeline`, `ExtractionPipeline`,
  `ExtractionOutcome`, `JsonFormatter`, `configure_logging`,
  `MAX_UPLOAD_BYTES`, `MAX_UPLOAD_PAGES`, `MAX_DOCUMENTS`, `ALLOWED_ORIGIN`,
  `_check_upload_caps`, `_fail`, `_envelope`.
- **Depends on**: `fastapi`, `starlette`, `pdfplumber`, `asyncio`;
  internally `u1_extraction.*`, `.config`, `.copilot`, `.engine`, `.errors`,
  `.model_client`, `.models`, `.retrieval`, `.store`.
- **Used by**: `make serve` (`uvicorn u2_api.main:create_app --factory`);
  `tests_u2/test_api.py`, `test_integration.py`.
- **Contracts honoured**: Contract 2, BR2.11, NFR5.3, NFR5.9, NFR6.6, NFR6.7.

## U2 Configuration (u2_api.config)

- **Unit**: U2. **Lines**: 112.
- **Responsibility**: resolve every runtime setting from the environment with a
  local-only default, and refuse to start when the model endpoint is not
  loopback.
- **Key symbols**: `Settings`, `load_settings`, `is_loopback_url`,
  `ConfigError`, `DEFAULT_BASE_URL`, `DEFAULT_QWEN_MODEL`,
  `DEFAULT_EMBEDDING_MODEL`, `DEFAULT_EMBEDDING_DIMENSIONS`,
  `DEFAULT_MAX_OUTPUT_TOKENS`, `DEFAULT_DB_PATH`.
- **Depends on**: standard library (`ipaddress`, `socket`, `urllib.parse`).
- **Used by**: `u2_api.main.create_app`.
- **Contracts honoured**: NFR5.1, BR2.12. Environment keys:
  `LOCAL_LLM_BASE_URL`, `LOCAL_QWEN_MODEL`, `LOCAL_EMBEDDING_MODEL`,
  `LOCAL_EMBEDDING_DIMENSIONS`, `LOCAL_LLM_MAX_TOKENS`, `TAXLENS_DB_PATH`.

## U2 Local Model Client (u2_api.model_client)

- **Unit**: U2. **Lines**: 150.
- **Responsibility**: the only code in the tree that opens an outbound HTTP
  connection. OpenAI-compatible `chat` and `embed` with fixed timeouts, one
  retry on `timeout`/`unreachable`, and a complete status-to-reason mapping.
- **Key symbols**: `LocalModelClient.chat`, `.embed`, `.close`, `_post`,
  `_call_with_retry`.
- **Depends on**: `httpx`, `u1_extraction.errors`, `u1_extraction.ports`.
- **Satisfies**: `ModelClientPort`.
- **Used by**: `u2_api.main` (constructs it), `Retriever`, `Copilot`,
  `SlabExtractor` (through the port).
- **Contracts honoured**: Contract 3 semantics, BR2.12.

## U2 Deterministic Tax Engine (u2_api.engine)

- **Unit**: U2. **Lines**: 195.
- **Responsibility**: pure, I/O-free Decimal tax math and year-over-year diff.
  Min-inclusive, max-exclusive brackets; deduction subtracted; buckets
  reconciled against taxable income and total tax before any figure is shown;
  cents applied only at display.
- **Key symbols**: `calculate_tax`, `yoy_diff`, `marginal_rate_for`,
  `as_decimal`, `from_boundary`, `round_display`, `CENT`, `HUNDRED`,
  `NegativeIncomeError`, `ReconciliationError`.
- **Depends on**: `decimal`, `uuid`, `u1_extraction.models`, `.models`.
- **Used by**: `u2_api.main` (`/simulate`, `/diff`), `u2_api.copilot`
  (`calculate_tax` tool), `tests_u2/test_engine.py`.
- **Contracts honoured**: BR2.1-BR2.5, NFR1.1, NFR1.5.

## U2 Hybrid Retriever (u2_api.retrieval)

- **Unit**: U2. **Lines**: 201.
- **Responsibility**: chunk document text to 1200 characters, embed it, search
  FTS5 and sqlite-vec, fuse with Reciprocal Rank Fusion, apply the relevance
  floor, keep the top 5.
- **Key symbols**: `Retriever`, `IndexSection`, `RetrievedChunk`, `chunk_text`,
  `build_chunks`, `reciprocal_rank_fusion`, `RRF_K = 60`, `TOP_K = 5`,
  `COSINE_FLOOR = 0.5`, `CANDIDATES = 20`.
- **Depends on**: `u1_extraction.ports.ModelClientPort`, `.store`, `.models`.
- **Used by**: `u2_api.main` (indexing after upload), `u2_api.copilot`.
- **Contracts honoured**: BR2.6, BR2.6b.

## U2 Grounded Copilot (u2_api.copilot)

- **Unit**: U2. **Lines**: 422.
- **Responsibility**: answer one question from retrieved sources plus one
  deterministic tool. Builds the prompt (sources tagged as data, up to four
  turns of history), runs at most two tool iterations, forces a text answer when
  the budget is exhausted, grounds every number, abstains explicitly, and
  persists turns, tool calls and citations.
- **Key symbols**: `Copilot`, `CopilotAnswer`, `SYSTEM_PROMPT`,
  `CALCULATE_TAX_TOOL`, `ABSTENTION_MESSAGE`, `MAX_HISTORY = 4`,
  `MAX_TOOL_ITERATIONS = 2`, `numbers_in`, `normalize_number`.
- **Depends on**: `.retrieval`, `.engine`, `.store`, `.models`,
  `u1_extraction.ports`.
- **Used by**: `u2_api.main` (`POST /chat`).
- **Contracts honoured**: BR2.7-BR2.10, BR2.13.

## U2 SQLite Store (u2_api.store)

- **Unit**: U2. **Lines**: 555.
- **Responsibility**: the single persistence adapter. Creates the schema
  idempotently, loads sqlite-vec, keeps one WAL connection with a re-entrant
  lock, and makes every multi-row write one transaction.
- **Key symbols**: `Store`, `utc_now`, `_SCHEMA`; methods `migrate`,
  `save_document`, `save_slab_set`, `get_slabs`, `list_slab_sets`,
  `latest_year`, `count_documents`, `save_chunks`, `get_chunk`, `list_chunks`,
  `search_fts`, `search_vectors`, `save_turn`, `save_citations`, `list_turns`,
  `latest_turns`, `list_citations`, `clear_turns`, `count_turns`, `close`.
- **Depends on**: `sqlite3`, `sqlite_vec`, `u1_extraction.models`,
  `u1_extraction.errors`, `.models`.
- **Satisfies**: `PersistencePort` (structurally).
- **Used by**: `u2_api.main`, `Retriever`, `Copilot`, `SlabExtractor`.
- **Contracts honoured**: NFR6.1, NFR6.3, NFR5.1 (directory mode `0700`),
  BR1.11, BR2.11.
- **Schema**: `documents`, `slab_sets` (unique on `tax_year, filing_status`),
  `brackets`, `chunks`, `turns`, `tool_calls`, `citations`, virtual
  `chunks_fts` (FTS5) and `embeddings` (vec0, cosine), plus three indexes.

## U2 API Models and DTOs (u2_api.models)

- **Unit**: U2 (Contract 2). **Lines**: 324.
- **Responsibility**: the money type discipline, the U2 domain entities, and the
  request/response shapes.
- **Key symbols**: `Money`, `InputMoney`, `DisplayMoney`, `TaxBucket`,
  `CalculationResult`, `BracketDelta`, `YoYDiff`, `DocumentChunk`,
  `EmbeddingRecord`, `ToolCall`, `ConversationTurn`, `Citation`, `ApiError`,
  `SimulateRequest`, `SimulateResponse`, `BucketOut`, `ChatRequest`,
  `ChatResponse`, `CitationOut`, `ToolCallOut`, `DiffResponse`,
  `ExtractionAccepted`, `HistoryItem`, `TurnRole`, `MAX_CHUNK_CHARS`.
- **Depends on**: `pydantic`, `u1_extraction.models`, `.errors`.
- **Used by**: `main.py`, `engine.py`, `retrieval.py`, `copilot.py`, `store.py`.
- **Contracts honoured**: Contract 2, BR2.1, BR2.10.

## U2 API Error Vocabulary (u2_api.errors)

- **Unit**: U2. **Lines**: 48.
- **Responsibility**: the nine `code` values the envelope may carry, and the
  exception that lets a route choose its HTTP status.
- **Key symbols**: `ApiErrorCode`, `ApiException`.
- **Depends on**: the standard library only.
- **Used by**: `main.py` (every handler), `models.py` (`ApiError`).

## U3 Workspace Shell (web/src/components/workspace-shell.tsx)

- **Unit**: U3 web. **Lines**: 303.
- **Responsibility**: the only stateful container. Owns year mode
  (`uploaded`/`prior`/`compare`), filing status, income, the upload lifecycle
  and its notice, the extraction badge, the diff fetch, and the citation
  highlight; composes the navbar, KPIs, simulator, slab table and copilot dock
  into the split pane.
- **Key symbols**: `WorkspaceShell`, `yearsOf`, `formatYears`.
- **Depends on**: `@/lib/api`, `@/lib/labels`, `@/hooks/use-chat`,
  `@/hooks/use-simulate`, `@/hooks/use-slabs`, and every child component.
- **Used by**: `web/src/app/page.tsx`; `web/src/test/*`.
- **Notable behaviour**: derives `priorYear` as `uploadedYear - 1`; bumps a
  `refreshKey` after an upload so the same year refetches; disables chat until
  slabs exist.

## U3 Presentation Components (web/src/components)

- **Unit**: U3. **Files**: `navbar.tsx`, `slab-table.tsx`, `simulator-panel.tsx`,
  `copilot-dock.tsx`, `bracket-bar.tsx`, `kpi-cards.tsx`, `income-slider.tsx`,
  `reconciliation-strip.tsx`, `preset-chips.tsx`, `suggested-prompts.tsx`,
  `chat-composer.tsx`, `message-feed.tsx`, `message-bubble.tsx`,
  `citation-pill.tsx`, `tool-call-trace.tsx`, `upload-dropzone.tsx`,
  `load-sample-button.tsx`, `year-status-control.tsx`, `reset-button.tsx`.
- **Responsibility**: presentational, prop-driven views. No component fetches
  directly except through the shell's hooks and the shared `apiClient`.
- **Key symbols**: `Navbar`, `SlabTable` (+ `HighlightTarget`), `SimulatorPanel`,
  `CopilotDock`, `BracketBar`, `KpiCards`, `IncomeSlider`,
  `ReconciliationStrip`, `PresetChips`, `SuggestedPrompts`, `ChatComposer`,
  `MessageFeed`, `MessageBubble`, `CitationPill` (+ `CitationTarget`),
  `ToolCallTrace`, `UploadDropzone`, `LoadSampleButton`, `YearStatusControl`,
  `ResetButton`.
- **Depends on**: React, `@/lib/*`, `@/hooks/use-chat` (types only), `./ui/*`.
- **Used by**: `workspace-shell.tsx` and each other.
- **Notable behaviour**: `upload-dropzone.tsx` renders a `<label htmlFor>` for a
  visually hidden (`sr-only`, never `display:none`) file input so the picker
  opens on every engine, and carries the `onClick` guard that the enabled
  `jsx-a11y` ruleset flags. `message-bubble.tsx` is `memo`-wrapped; every
  test-driven element carries a `data-testid`.

## U3 UI Primitives (web/src/components/ui)

- **Unit**: U3. **Files**: `badge.tsx`, `button.tsx`, `collapsible.tsx`,
  `input.tsx`, `table.tsx`.
- **Responsibility**: the small accessible building blocks the mockup's styling
  needs - a tone-mapped badge, a pill button whose `type` defaults to `button`,
  a disclosure with ARIA `expanded`/`controls` wiring, a text input, and a table
  scroll wrapper that leaves semantics on the native `<table>`.
- **Key symbols**: `Badge`, `Button`, `Collapsible`, `Input`, `Table`.
- **Depends on**: React only.
- **Used by**: the presentation components.

## U3 API Client (web/src/lib/api.ts)

- **Unit**: U3. **Lines**: 378.
- **Responsibility**: the typed HTTP client and the single-flight request queue.
  Maps every reply to a typed value or an `ApiError`, retries a 429 once,
  cancels queued selection requests, and renders one-line error messages.
- **Key symbols**: `createApiClient`, `apiClient`, `ApiClient`,
  `SingleFlightQueue`, `ApiError`, `RequestCancelledError`, `isCancelled`,
  `isModelUnavailable`, `describeError`, `toApiError`, `parseRetryAfter`,
  `statusMessage`, `API_BASE`, `UNAVAILABLE_HINT`, `SELECTION_KINDS`,
  `defaultSleep`.
- **Depends on**: `./api-types` (types only), `fetch`.
- **Used by**: `use-slabs.ts`, `use-simulate.ts`, `use-chat.ts`,
  `workspace-shell.tsx` (for `/diff`).

## U3 Generated API Types (web/src/lib/api-types.ts)

- **Unit**: U3. **Lines**: 550, generated.
- **Responsibility**: `paths` and `components["schemas"]` types generated from
  `web/openapi/taxlens-api.json` by `npm run generate:api-types`
  (`openapi-typescript 7.13.0`).
- **Depends on**: the checked-in OpenAPI snapshot only.
- **Used by**: `web/src/lib/api.ts` for every exported API type.
- **Note**: excluded from eslint and prettier; carries a "do not edit" header.

## U3 Formatting Labels and Constants (web/src/lib)

- **Unit**: U3. **Files**: `format.ts` (40), `labels.ts` (42),
  `constants.ts` (12), `palette.ts` (14).
- **Responsibility**: display formatting (`formatCurrency`, `formatPercent`,
  `formatSignedCurrency`, `formatCompactCurrency`), the filing-status and
  year-mode label maps and option lists, the income bounds and presets, the
  client-side upload guard and the suggested prompts, and the per-bracket
  colour ramp.
- **Depends on**: `Intl.NumberFormat`; `labels.ts` imports the `FilingStatus`
  type.
- **Used by**: every presentation component.

## U3 React Hooks (web/src/hooks)

- **Unit**: U3. **Files**: `use-slabs.ts` (69), `use-simulate.ts` (79),
  `use-chat.ts` (114).
- **Responsibility**: client-side orchestration. `useSlabs` fetches for a year
  and status and cancels queued selection requests; `useSimulate` debounces
  150 ms and drops stale responses with an `active` flag; `useChat` keeps the
  seeded conversation, sends the last four turns, shows an optimistic
  placeholder, renders failures as an error bubble and resets to the seed.
- **Key symbols**: `useSlabs`, `useSimulate`, `useChat`, `SEEDED_MESSAGES`,
  `ChatMessage`, `ChatController`.
- **Depends on**: `@/lib/api`, React.
- **Used by**: `workspace-shell.tsx`.

## U1 Test Suite (tests)

- **Unit**: U1 verification. **Files**: `conftest.py`, `helpers.py`,
  `test_parser.py` (25), `test_extractor.py` (24), `test_models.py` (11),
  `test_ports.py` (6), `test_integration.py` (7). **Total**: 73 test functions.
- **Responsibility**: exercise both U1 stages with a fake `ModelClientPort` and
  an in-memory `PersistencePort`, plus transcribed page grids and a generated
  tiny PDF. No network, no live model.
- **Depends on**: `pytest`, `u1_extraction`.
- **Run by**: `make test-u1` (with `--cov=u1_extraction --cov-branch
  --cov-fail-under=80`).

## U2 Test Suite (tests_u2)

- **Unit**: U2 verification. **Files**: `conftest.py`, `helpers.py`,
  `test_api.py` (30), `test_copilot.py` (15), `test_engine.py` (17),
  `test_retrieval.py` (11), `test_store.py` (10), `test_models.py` (16),
  `test_integration.py` (11). **Total**: 110 test functions.
- **Responsibility**: drive the app through `fastapi.testclient.TestClient` over
  a temp-file SQLite store with a fake model and a fake extraction pipeline; the
  engine suite also asserts the module's import purity from its AST and measures
  the p95 budget; the integration suite exercises the real `LocalModelClient`
  over a stub transport.
- **Depends on**: `pytest`, `fastapi`, `httpx`, `u1_extraction`, `u2_api`.
- **Run by**: `make test-u2` (with `--cov=u2_api --cov-branch
  --cov-fail-under=80`).

## U3 Test Harness (web/src/test)

- **Unit**: U3 verification. **Files**: `setup.ts` (208, harness:
  `happyRoutes`, `installFetch`, `jsonResponse`, `renderApp`, `sampleChat`),
  `a11y.test.tsx` (6), `shell.test.tsx` (14), `slab-table.test.tsx` (13),
  `simulator.test.tsx` (9), `copilot.test.tsx` (10), `integration.test.tsx` (2),
  plus `web/src/lib/api.test.ts` (11) and `format.test.ts` (8). **Total**: 73
  cases.
- **Responsibility**: render the whole workspace against a `fetch` fake; assert
  behaviour per pane; gate on axe-core with zero serious/critical violations and
  on a keyboard-only walk; cover the queue and envelope mapping directly.
- **Depends on**: Vitest, jsdom, Testing Library, axe-core.
- **Run by**: `make web-test` / `make check-web`.

## Build and Quality Toolchain (Makefile pyproject.toml web configs)

- **Responsibility**: one command surface for install, lint, format, typecheck,
  test with coverage, serve and build across both toolchains.
- **Key files**: `Makefile`, `pyproject.toml` (ruff, black, mypy strict,
  pytest, coverage), `requirements.txt` (hash-pinned lockfile),
  `web/package.json`, `web/tsconfig.json` (`strict: true`, `@/*` path alias),
  `web/.eslintrc.json` (`jsx-a11y/recommended`, no `any`, no
  `dangerouslySetInnerHTML`), `web/.prettierrc`, `web/vitest.config.ts`
  (80% thresholds), `web/next.config.mjs` (CSP and security headers),
  `web/tailwind.config.js`, `web/postcss.config.js`.
- **Key targets**: `install`, `check`, `lint`, `format`, `typecheck`, `test`,
  `test-u1`, `test-u2`, `serve`, `web-install`, `check-web`, `web-test`,
  `web-build`, `dev`, `up`.
- **Note**: there is no CI pipeline; these targets are the only gates.

## Design and Vision Documents (vision.md mockup.html)

- **Responsibility**: `vision.md` (9.2 KB) is the product and scope
  specification - problem statement, audience, functional scope, non-goals,
  stack, the canonical `TaxYearSchema` example, the visual blueprint directive
  and four verification gates. `mockup.html` (754 lines) is the authoritative
  static visual prototype: the palette tokens, the split-pane geometry, and the
  component classes that `globals.css` and Tailwind reproduce.
- **Depends on**: nothing.
- **Used by**: every implementation decision in the tree; the Tailwind colour
  names in `web/tailwind.config.js` mirror the mockup's `:root` tokens.
- **Note**: there is no `docs/` directory; these two files plus the per-module
  docstrings are the project's documentation.
