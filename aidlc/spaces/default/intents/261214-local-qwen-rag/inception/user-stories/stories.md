# User Stories — TaxLens AI

Epic-level stories, one per feature area (US1–US7), each with Given/When/Then acceptance criteria. Personas: P1 Elena (Evaluator), P2 Marcus (Taxpayer), P3 Priya (Developer).

## US1.1 — Document ingestion with deterministic pre-parsing
**As** Marcus, **I want** to load sample tax documents or upload my own PDF and have its tables extracted deterministically, **so that** slab data comes from exact source tables rather than LLM guesswork.
**Priority:** Must Have · **Depends on:** none · **INVEST:** independent, valuable, estimable, small enough per source, testable.

### Acceptance criteria
- **AC1.1.1** Given a PDF up to 10 MB / 50 pages, When I upload it, Then it is accepted and counts against the 4-document cap.
- **AC1.1.2** Given an uploaded tax PDF, When pre-parsing runs, Then every table becomes a clean Markdown table before any model call, and each row keeps its document, year, page, and table index provenance.
- **AC1.1.3** Given the app with no documents, When I click "Load Sample Docs", Then IRS Rev. Proc. 2024-40 (TY 2025) and 2025-32 (TY 2026) are ingested.
- **AC1.1.4** Given a corrupt or encrypted PDF, or one with no detectable tables, When I upload it, Then I see a clear message naming what failed and what to do next, and nothing is persisted.
- **AC1.1.5** Given tables extracted but a partial schema, When extraction finishes, Then the result is shown with a visible confidence indicator.

## US2.1 — Structured slab extraction via local Qwen
**As** Elena, **I want** slabs extracted into a strict JSON schema by the local model with invariant checks, **so that** I can trust the numbers with page provenance.
**Priority:** Must Have · **Depends on:** US1.1 · **INVEST:** valuable, testable; extraction is one pipeline slice.

### Acceptance criteria
- **AC2.1.1** Given pre-parsed Markdown tables, When extraction runs, Then Qwen is called via the OpenAI-compatible endpoint with a JSON-schema response format and the reply populates TaxYearSchema (document_id, tax_year, currency, per-status standard_deduction + source_page, ordered brackets with rate_pct, min_income, max_income, source_page).
- **AC2.1.2** Given an extracted slab set, When invariant checks run, Then non-contiguous brackets, non-ascending rates, a bounded final bracket, or a negative deduction refuse the extraction, naming the violated rule.
- **AC2.1.3** Given a valid extraction, When the app restarts, Then slabs for each year and filing status are still available.

## US3.1 — Deterministic tax engine and YoY diff (no LLM math)
**As** Marcus, **I want** tax computed by a pure function and compared across years, **so that** every figure is exact and reproducible.
**Priority:** Must Have · **Depends on:** US2.1 · **INVEST:** valuable, testable, small.

### Acceptance criteria
- **AC3.1.1** Given slabs for a year and status, When calculate_tax(income, status, year) runs, Then it returns total tax, effective rate, marginal bracket, taxable income, and per-bracket buckets, and no other path computes tax.
- **AC3.1.2** Given two years loaded, When YoY diff runs, Then each bracket threshold delta and the deduction delta are shown for exactly prior vs. uploaded.
- **AC3.1.3** Given a copilot question requiring a number, When the copilot answers, Then the number comes from a calculate_tax tool result and the model never performs arithmetic itself.

## US4.1 — Interactive simulator
**As** Marcus, **I want** a live income slider with KPIs and a bracket-fill bar, **so that** I can see how each dollar is taxed.
**Priority:** Must Have · **Depends on:** US3.1 · **INVEST:** valuable, testable.

### Acceptance criteria
- **AC4.1.1** Given the simulator, When I drag the slider ($0–$500k, $1k step) or click a preset ($65k/$120k/$210k/$350k), Then all KPIs and the stacked bracket bar update immediately.
- **AC4.1.2** Given any income, When it renders, Then the KPI cards show effective rate, marginal bracket, and estimated tax with the standard deduction.
- **AC4.1.3** Given any income, When it renders, Then the reconciliation strip shows gross − deduction = taxable and take-home after tax.
- **AC4.1.4** Given the navbar, When I switch tax year (uploaded/prior/compare) or filing status, Then every panel follows the selection.

## US5.1 — Grounded RAG copilot with citations
**As** Marcus, **I want** to ask questions and get answers with clickable citations and tool traces, **so that** I can verify every claim in the source documents.
**Priority:** Must Have · **Depends on:** US2.1, US3.1 · **INVEST:** valuable, testable.

### Acceptance criteria
- **AC5.1.1** Given indexed rule text, When I ask a question, Then retrieval is hybrid (FTS5 BM25 + sqlite-vec vectors from the local embedding model).
- **AC5.1.2** Given a copilot answer with factual claims, Then each claim carries a clickable `[Doc Year, Page X]` citation pill.
- **AC5.1.3** Given an answer with a citation pill, When I click it, Then the left pane scrolls to and briefly highlights the matching slab row or excerpt.
- **AC5.1.4** Given a turn where a tool ran, Then a collapsible tool-call trace with its JSON result is rendered.
- **AC5.1.5** Given a question the documents and tools cannot answer, Then the copilot says the information is not present in the provided records and does not guess.
- **AC5.1.6** Given a conversation, When I ask a new question, Then it is answered independently using at most the last 4 turns for pronoun resolution, and Reset clears the conversation.
- **AC5.1.7** Given the empty chat, Then suggested starter prompts are offered in the footer.

## US6.1 — Mockup-faithful split-pane UI
**As** Elena, **I want** the workspace to match the mockup's layout, palette, and states exactly, **so that** the demo is credible at a glance.
**Priority:** Must Have · **Depends on:** US3.1, US4.1, US5.1 · **INVEST:** valuable, testable.

### Acceptance criteria
- **AC6.1.1** Given a desktop viewport, Then the layout is a 56 px navbar over a 60/40 split (left canvas, right copilot dock).
- **AC6.1.2** Given any rendered figure, Then the visual system matches the mockup tokens (#F8FAFC bg, #FFFFFF cards with 1px #E2E8F0 borders, #0F172A ink, #059669 emerald, #2563EB cobalt, Inter + JetBrains Mono, Lucide icons, tabular-nums on all percentages, currency, and table columns).
- **AC6.1.3** Given a viewport below 900 px, Then the layout stacks to one column and every control remains keyboard-accessible.
- **AC6.1.4** Given no documents, an extraction failure, or zero taxable income, Then the matching state is shown with a clear next action.
- **AC6.1.5** Given keyboard-only use, Then all interactive elements are reachable with visible focus and ARIA labels, meeting WCAG 2.1 AA.

## US7.1 — Local runtime and configuration
**As** Priya, **I want** one command to start a fully local stack configured from .env, **so that** nothing touches the cloud.
**Priority:** Must Have · **Depends on:** US2.1 · **INVEST:** valuable, testable.

### Acceptance criteria
- **AC7.1.1** Given a `.env`, Then LOCAL_LLM_BASE_URL (default http://localhost:11434/v1), LOCAL_QWEN_MODEL, and LOCAL_EMBEDDING_MODEL configure the runtime.
- **AC7.1.2** Given a running app, When any feature is exercised, Then no cloud model call and no external telemetry is emitted (verified by inspecting outbound traffic).
- **AC7.1.3** Given a fresh checkout, When I run the single documented start command, Then backend and frontend both come up on the developer's machine.
