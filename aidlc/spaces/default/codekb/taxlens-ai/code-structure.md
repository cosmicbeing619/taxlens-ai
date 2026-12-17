# Code Structure - TaxLens AI

## Repository Layout

```
/
  Makefile                    one entry point for both toolchains
  pyproject.toml              PEP 621 project, ruff/black/mypy/pytest/coverage config
  requirements.txt            uv-compiled, hash-pinned lockfile for Python
  .env                        LOCAL_LLM_* runtime configuration (gitignored values)
  .gitignore .gitattributes   AI-DLC blocks plus the project's own entries
  opencode.json               harness config (out of scope for this KB)
  vision.md                   product and vision specification
  mockup.html                 authoritative static visual prototype (754 lines)
  u1_extraction/              U1 extraction library (Contract 1)
  u2_api/                     U2 FastAPI service (Contract 2)
  tests/                      pytest suite for U1
  tests_u2/                   pytest suite for U2
  web/                        Next.js 15 App Router workspace (U3)
```

There is no `docs/` directory and no root `README.md`. The only README in the
tree is `u1_extraction/assets/README.md`.

## Package Organization

### `u1_extraction` - extraction library

| File | Lines | Classification | Responsibility |
|---|---|---|---|
| `__init__.py` | 61 | Configuration | The public Contract 1 barrel; re-exports models, errors, ports, both stages and `resolve_sample_asset`, with `__all__` |
| `parser.py` | 633 | Service/UseCase (with an adapter boundary) | Deterministic pre-parse: `read_pdf_pages` (the pdfplumber boundary), `table_to_markdown`, `normalize_cell`, `parse_percent`, `parse_money_values`, `normalize_row`, `normalize_table`, `is_slab_candidate`, `detect_status_headings`, `detect_tax_year`, `resolve_sample_asset`, `PdfPreParser` |
| `extractor.py` | 481 | Service/UseCase | Prompt build, model call with one retry, reply parse, completeness and invariant checks, repair retries, slab-set assembly, persistence |
| `models.py` | 120 | Model/Entity | Contract 1 domain models: `FilingStatus`, `Confidence`, `TaxDocument`, `TaxBracket`, `SlabSet`, `ExtractionResult`, `ParsedTable` |
| `errors.py` | 70 | Model/Entity | Error taxonomy: `RefusalCode`, `ModelUnavailableReason`, `ExtractionRefused`, `ModelUnavailable`, `PersistenceError` |
| `ports.py` | 75 | Configuration (contract) | `PersistencePort` (4 methods), `ModelClientPort` (2 methods), `CHAT_TIMEOUT_SECONDS`, `EMBED_TIMEOUT_SECONDS` |
| `assets/README.md` | 18 | Static/Asset | The bundled-sample contract: key-to-file table, refusal-not-crash rule |
| `assets/rev-proc-2024-40.pdf` | - | Static/Asset | Bundled IRS sample, 249,076 bytes (contents not parsed by this scan) |
| `assets/rev-proc-2025-32.pdf` | - | Static/Asset | Bundled IRS sample, 260,406 bytes (contents not parsed by this scan) |

### `u2_api` - API service

| File | Lines | Classification | Responsibility |
|---|---|---|---|
| `__init__.py` | 16 | Configuration | Package docstring and `__version__` |
| `config.py` | 112 | Configuration | `Settings`, `load_settings`, `is_loopback_url`, `ConfigError`, all defaults |
| `errors.py` | 48 | Model/Entity | `ApiErrorCode` (9 codes), `ApiException` |
| `models.py` | 324 | Model/Entity | `Money`/`InputMoney`/`DisplayMoney`, entities (`TaxBucket`, `CalculationResult`, `BracketDelta`, `YoYDiff`, `DocumentChunk`, `EmbeddingRecord`, `ToolCall`, `ConversationTurn`, `Citation`, `ApiError`) and the Contract 2 DTOs |
| `main.py` | 562 | Controller/Handler + composition root | `create_app`, two HTTP middlewares, six exception handlers, six routes, `U1ExtractionPipeline`, `ExtractionOutcome`, `JsonFormatter`, upload caps |
| `engine.py` | 195 | Service/UseCase (pure domain) | `as_decimal`, `from_boundary`, `round_display`, `marginal_rate_for`, `calculate_tax`, `yoy_diff`, `NegativeIncomeError`, `ReconciliationError` |
| `retrieval.py` | 201 | Service/UseCase | `chunk_text`, `build_chunks`, `reciprocal_rank_fusion`, `Retriever`, `IndexSection`, `RetrievedChunk`, RRF and floor constants |
| `copilot.py` | 422 | Service/UseCase | `Copilot.answer`, prompt build, bounded tool loop, `_run_tool`, `_check_citations`, `numbers_in`, `CopilotAnswer`, the system prompt and the tool schema |
| `store.py` | 555 | Repository/DAO | SQLite schema, migrations, FTS5 and sqlite-vec loading, document/slab/chunk/turn/citation persistence, `utc_now` |
| `model_client.py` | 150 | Repository/DAO (external adapter) | `LocalModelClient.chat`, `.embed`, `_post`, `_call_with_retry`, timeout and error mapping |

### `web` - Next.js workspace

| File | Lines | Classification | Responsibility |
|---|---|---|---|
| `src/app/layout.tsx` | 21 | Configuration | Root layout, metadata, viewport |
| `src/app/page.tsx` | 5 | Controller/Handler | Server component that renders `WorkspaceShell` |
| `src/app/globals.css` | - | Static/Asset | Tailwind layers and the mockup's component classes |
| `src/components/workspace-shell.tsx` | 303 | Controller/Handler | The one stateful container: year mode, filing status, income, upload lifecycle, diff fetch, citation highlight |
| `src/components/navbar.tsx` | 74 | Controller/Handler | Brand, segmented controls, upload and sample actions, notice slot |
| `src/components/slab-table.tsx` | 321 | Controller/Handler | The slab matrix, delta pills, citation highlight and flash |
| `src/components/simulator-panel.tsx` | 62 | Controller/Handler | Slider, presets, bar, reconciliation and error slot |
| `src/components/copilot-dock.tsx` | 57 | Controller/Handler | Copilot header, feed, suggestions and composer |
| `src/components/bracket-bar.tsx` | 115 | Controller/Handler | Stacked per-bracket fill bar |
| `src/components/kpi-cards.tsx` | 79 | Controller/Handler | Effective rate, marginal bracket, estimated tax |
| `src/components/income-slider.tsx` | 44 | Controller/Handler | 0-500,000 range input with ticks and fill |
| `src/components/reconciliation-strip.tsx` | 39 | Controller/Handler | Gross minus deduction equals taxable, plus take-home |
| `src/components/preset-chips.tsx` | 37 | Controller/Handler | Income quick picks |
| `src/components/suggested-prompts.tsx` | 32 | Controller/Handler | Example questions |
| `src/components/chat-composer.tsx` | 60 | Controller/Handler | Chat input; Enter submits, empty or over-limit does not |
| `src/components/message-feed.tsx` | 26 | Controller/Handler | Scrollable, `aria-live` conversation |
| `src/components/message-bubble.tsx` | 48 | Controller/Handler | One turn: tool traces, text or typing dots, citation pills |
| `src/components/citation-pill.tsx` | 33 | Controller/Handler | A source pill that asks the table to reveal a row |
| `src/components/tool-call-trace.tsx` | 29 | Controller/Handler | Collapsed tool invocation with JSON |
| `src/components/upload-dropzone.tsx` | 77 | Controller/Handler | The `+ Upload PDF` label plus visually hidden file input; the intent's lint target |
| `src/components/load-sample-button.tsx` | 17 | Controller/Handler | One-click bundled sample |
| `src/components/year-status-control.tsx` | 38 | Controller/Handler | Generic labelled segmented control |
| `src/components/reset-button.tsx` | 22 | Controller/Handler | Reset the copilot conversation |
| `src/components/ui/badge.tsx` | 32 | Controller/Handler | Tone-mapped badge |
| `src/components/ui/button.tsx` | 36 | Controller/Handler | Pill button, `type` defaults to `button` |
| `src/components/ui/collapsible.tsx` | 44 | Controller/Handler | Disclosure with ARIA `expanded` and `controls` |
| `src/components/ui/input.tsx` | 7 | Controller/Handler | Standalone text input |
| `src/components/ui/table.tsx` | 15 | Controller/Handler | Scroll wrapper; semantics stay on the native table |
| `src/hooks/use-slabs.ts` | 69 | Service/UseCase (client) | Fetch slabs for a year and status; cancel queued selection requests |
| `src/hooks/use-simulate.ts` | 79 | Service/UseCase (client) | Debounced simulate with an `active` cancellation flag |
| `src/hooks/use-chat.ts` | 114 | Service/UseCase (client) | Send with 4-turn history, optimistic placeholder, error bubble, reset |
| `src/lib/api.ts` | 378 | Repository/DAO (client) | Typed client, `SingleFlightQueue`, envelope mapping, 429 retry, `describeError` |
| `src/lib/api-types.ts` | 550 | Model/Entity (generated) | `components["schemas"][...]` types generated by `openapi-typescript`; eslint- and prettier-ignored |
| `src/lib/constants.ts` | 12 | Configuration | `MAX_INCOME`, `INCOME_PRESETS`, `MAX_UPLOAD_BYTES`, `SUGGESTED_PROMPTS` |
| `src/lib/labels.ts` | 42 | Configuration | Filing-status and year-mode labels and option lists |
| `src/lib/palette.ts` | 14 | Configuration | Per-bracket colours |
| `src/lib/format.ts` | 40 | Utility/Helper | `formatCurrency`, `formatPercent`, `formatSignedCurrency`, `formatCompactCurrency` |
| `src/lib/api.test.ts` | 232 | Test | Queue, envelope and retry behaviour |
| `src/lib/format.test.ts` | 56 | Test | Formatting |
| `src/test/setup.ts` | 208 | Test | jsdom harness: `happyRoutes`, `installFetch`, `jsonResponse`, `renderApp`, `sampleChat` |
| `src/test/a11y.test.tsx` | 100 | Test | axe-core gate plus a keyboard-only walk |
| `src/test/shell.test.tsx` | 252 | Test | Shell behaviour and the upload flow |
| `src/test/slab-table.test.tsx` | 148 | Test | Table, deltas and citation focus |
| `src/test/simulator.test.tsx` | 111 | Test | Slider, presets, reconciliation |
| `src/test/copilot.test.tsx` | 180 | Test | Chat, tool trace, citations, reset |
| `src/test/integration.test.tsx` | 75 | Test | Cross-pane flow |
| `web/openapi/taxlens-api.json` | - | Static/Asset (contract) | Checked-in OpenAPI 3.1.0 snapshot, 6 paths, 19 schemas |

### Test packages

| File | Lines | Classification | Responsibility |
|---|---|---|---|
| `tests/conftest.py` | 62 | Test | Fixtures: sample tables, page-reader factory, reply factory, fake model, in-memory persistence, tiny PDF |
| `tests/helpers.py` | 214 | Test | Transcribed sample grids, `FakeModelClient`, `MemoryPersistence`, `page_reader_for`, `tiny_pdf` |
| `tests/test_parser.py` | 320 | Test | 25 cases: candidates, normalization, headings, deductions, year, sample resolution |
| `tests/test_extractor.py` | 417 | Test | 24 cases: prompt shape, retries, invariants, provenance, confidence |
| `tests/test_models.py` | 169 | Test | 11 cases: model validation |
| `tests/test_ports.py` | 76 | Test | 6 cases: protocol conformance |
| `tests/test_integration.py` | 178 | Test | 7 cases: parse then extract end to end with fakes |
| `tests_u2/conftest.py` | 61 | Test | Temp-file store, fake model, fake pipeline, `TestClient` |
| `tests_u2/helpers.py` | 208 | Test | Mockup golden caps, `make_slab_set`, `FakeModelClient`, `FakePipeline` |
| `tests_u2/test_api.py` | 450 | Test | 30 cases: every route, every error envelope, caps, 429 |
| `tests_u2/test_copilot.py` | 226 | Test | 15 cases: tool loop, grounding, abstention, history |
| `tests_u2/test_engine.py` | 168 | Test | 17 cases: golden case, boundaries, reconciliation, import purity, p95 budget |
| `tests_u2/test_retrieval.py` | 134 | Test | 11 cases: chunking, RRF, floor |
| `tests_u2/test_store.py` | 174 | Test | 10 cases: atomicity, FTS, vectors, turns |
| `tests_u2/test_models.py` | 179 | Test | 16 cases: money types, DTO bounds |
| `tests_u2/test_integration.py` | 182 | Test | 11 cases: real `LocalModelClient` over a stub transport |

## Dependency Direction

```
web/src  -->  (HTTP + checked-in OpenAPI types)  -->  u2_api
u2_api   -->  u1_extraction
u1_extraction  -->  (nothing project-internal)
```

No cycle exists. The two intra-Python imports are one-directional:
`u2_api` imports `u1_extraction` (models, errors, ports, parser, extractor);
`u1_extraction` imports nothing from `u2_api`. Within `u2_api` the flow is
`main -> {copilot, retrieval, engine, store, model_client, config, models,
errors}`, `copilot -> {retrieval, engine, store, models}`,
`retrieval -> {store, models}`, `store -> {models}`, and `engine -> {models}`.
`engine.py` deliberately imports neither `httpx` nor `sqlite3`, and a test
asserts that from the module's AST.

## Code Patterns

### Contract modelling

- **Pydantic everywhere on the wire and in the domain.** `_ContractModel` /
  `_Model` bases set `extra="ignore"`, so an additive v1 change stays compatible
  with older consumers. Every model documents that intent in its docstring.
- **Closed vocabularies are `StrEnum`.** `FilingStatus`, `Confidence`,
  `RefusalCode`, `ModelUnavailableReason`, `TurnRole`, `ApiErrorCode`.
- **Money is a type, not a convention.** Three annotated aliases carry the whole
  rule: `Money` (BeforeValidator refuses a float), `InputMoney` (converts a JSON
  number exactly once with `Decimal(str(value))`), `DisplayMoney`
  (PlainSerializer emits a number only when serialising to JSON).
- **Field-level invariants in the model, cross-field invariants in a
  `@model_validator`.** `TaxBracket._max_income_above_min` and
  `YoYDiff._two_distinct_years` are examples.

### Errors

- **Typed errors with machine-readable codes.** `ExtractionRefused` carries a
  `RefusalCode` plus an optional `rule` naming the violated business rule, and
  its `__str__` renders `[code] rule: message`.
- **One envelope, one renderer.** `_fail()` raises `ApiException`; six
  exception handlers translate every failure into `{code, message, detail?}`;
  the catch-all logs and returns a generic 500 with no stack trace.
- **Refuse rather than guess.** A missing year, an unparseable table, a
  non-contiguous bracket set and a schema mismatch all end in a typed refusal.

### Ports and adapters

- **Structural Protocols, no inheritance.** `@runtime_checkable class
  PersistencePort(Protocol)` and `ModelClientPort(Protocol)`; `Store` and
  `LocalModelClient` satisfy them by shape, which both suites verify.
- **Composition root with injectable seams.** `create_app(settings=None, *,
  store=None, model_client=None, extraction_pipeline=None)` builds production
  wiring only when an argument is absent.

### Determinism

- **Injectable reader and clock.** `PdfPreParser(page_reader=read_pdf_pages)`
  lets tests feed transcribed page content; `parse(..., uploaded_at=...)`,
  `calculate_tax(..., calc_id=...)`, `yoy_diff(..., diff_id=...)` and
  `extract(..., result_id=...)` all accept an id or timestamp so results are
  reproducible.
- **Deterministic tie-breaks.** RRF sorts by `(-score, chunk_id)`; FTS orders by
  `rank, chunk_id`; `list_slab_sets` orders by year then status; `list_turns`
  orders by `created_at, rowid`.
- **Temperature 0 on every chat call**, and `response_format` with
  `strict: True` plus the model's JSON schema.

### Concurrency

- **Server side:** `asyncio.Semaphore(1)` in a middleware; a second in-flight
  request gets 429 with `Retry-After: 1` before any work starts.
- **Client side:** `SingleFlightQueue` is one FIFO with at most one running
  entry; `cancelSelectionRequests()` rejects only *queued* `slabs`/`simulate`
  entries (never `chat`), and a 429 is retried once after `Retry-After`.
- **Hook side:** each effect keeps an `active` flag and clears its debounce timer
  on cleanup, so a stale response can never overwrite newer state.
- **Store side:** one connection with `check_same_thread=False`, a
  `threading.RLock`, `with self._conn` per write, WAL and `busy_timeout=5000`.

### Cross-cutting conventions

- `from __future__ import annotations` in every Python module; `__all__` in
  every module that exports.
- Module docstrings name the business rules implemented (`BR1.1-BR1.3`,
  `NFR6.6`, ...); a reader can trace any behaviour to a rule id.
- `"use client"` opens every interactive web component; `src/app/page.tsx`
  stays a server component.
- Web components are function components with an exported `Props` interface, a
  one-line JSDoc naming their intent, and `data-testid` on anything a test
  drives.
- Styling is Tailwind utilities plus named classes from `globals.css`; no CSS
  modules, no styled-components, no inline style except computed widths.

## Notable Structural Observations

- `u1_extraction/parser.py` is the largest file in the Python tree (633 lines)
  but is organised in four commented sections: the pdfplumber boundary, Markdown
  and numeric normalization, headings/deductions/year, and the parser class.
- `u2_api/main.py` mixes the composition root, middleware, exception handlers
  and all six routes. It is the single largest concentration of responsibility
  in the tree.
- `web/src/components/workspace-shell.tsx` is the only stateful container; every
  other component is presentational and receives props, which is why the test
  harness can render the whole app with one fetch fake.
- `web/src/lib/api-types.ts` is generated and both eslint- and prettier-ignored;
  it is the only file in the tree that is not hand-written source under `src/`.
