# Requirements — TaxLens AI

## Intent Analysis

Upstream inputs: `intent-statement` (from Intent Capture) and `scope-document` (from Scope Definition), read against the affirmed `team-practices`.

The user wants a local-first fintech tax intelligence workspace that: extracts tax slab tables from yearly tax PDFs with real numeric accuracy, computes tax deterministically (never with LLM arithmetic), simulates brackets interactively, and answers questions grounded in the source documents with clickable citations. The entire stack must run locally on Qwen via an OpenAI-compatible endpoint, with local embeddings and SQLite/LanceDB storage, and the UI must faithfully match `mockup.html`. Secondarily, the work initializes the AIDLC workflow (AGENTS.md, inception plan, vision update).

## Functional Requirements

### FR1 Document Ingestion & PDF Pre-Parsing

- **FR1.1** The system accepts PDF uploads up to 10 MB / 50 pages, holding up to 4 documents total (2 tax years x 2), one concurrent request at a time.
- **FR1.2** The system extracts tables deterministically from each PDF using pdfplumber or Docling, converting them to clean Markdown tables *before* any LLM sees them.
- **FR1.3** Every extracted table row retains its provenance: source document, tax year, page number, and table index.
- **FR1.4** The system ships pre-bundled sample documents (IRS Rev. Proc. 2024-40 for Tax Year 2025 and Rev. Proc. 2025-32 for Tax Year 2026) with a one-click "Load Sample Docs" action.
- **FR1.5** On corrupt or encrypted PDFs, PDFs with no detectable tables, or tables whose year cannot be recognized, the system refuses with a clear message saying what failed and what to do next.
- **FR1.6** When tables exist but schema extraction is partial, the system proceeds best-effort and flags the result with a visible confidence indicator.

### FR2 Structured Slab Extraction via Local Qwen

- **FR2.1** The system asks the local Qwen model (via `LOCAL_LLM_BASE_URL`, OpenAI-compatible) for slab extraction using a JSON-schema `response_format` over the pre-parsed Markdown tables, producing the canonical `TaxYearSchema`: `document_id`, `tax_year`, `currency`, and per filing status a `standard_deduction` with `source_page` and ordered `brackets[]` of `rate_pct`, `min_income`, `max_income`, `source_page`.
- **FR2.2** Every extracted slab set passes invariant checks before use: brackets are contiguous (each `min_income` equals the previous `max_income`), rates ascend with the brackets, the final bracket is unbounded, and the deduction is non-negative. A failed invariant check refuses the extraction with the specific violated rule named.
- **FR2.3** Extracted slabs are persisted per tax year and filing status and survive restarts.

### FR3 Deterministic Tax Engine (No LLM Math)

- **FR3.1** A pure `calculate_tax(income, filing_status, year)` function computes total tax from the persisted slabs. It is the only computation path for tax figures.
- **FR3.2** The function also returns the effective rate, marginal bracket, taxable income, and per-bracket amounts (taxable in bucket, tax owed).
- **FR3.3** A YoY diff computes, for exactly two years at a time (prior vs. uploaded), each bracket's threshold delta and the standard-deduction delta.
- **FR3.4** `calculate_tax` is exposed to the Qwen copilot as a native tool call; the model never computes tax itself, and any numeric claim in a copilot reply is sourced from a tool result.

### FR4 Interactive Tax Simulator

- **FR4.1** A gross-income range slider ($0–$500,000, $1,000 step) and quick-preset chips ($65k, $120k, $210k, $350k) drive the simulation.
- **FR4.2** Three KPI cards (effective rate, marginal bracket, estimated total tax with the standard deduction) recalculate live on every input change.
- **FR4.3** A stacked bar shows how the income fills the deduction and each bracket, with a legend of per-bracket dollar amounts.
- **FR4.4** A reconciliation strip shows gross − standard deduction = taxable income, plus take-home after tax.
- **FR4.5** The navbar switches tax year (uploaded / prior / compare YoY) and filing status (Single, Married Filing Jointly, Head of Household), and every panel follows the selection.

### FR5 Grounded RAG Copilot

- **FR5.1** Rule and footnote text is chunked with metadata (year, page, section) and indexed for hybrid retrieval: BM25 via SQLite FTS5 plus dense vectors via sqlite-vec over local embeddings (`LOCAL_EMBEDDING_MODEL`; nomic-embed-text or bge-m3).
- **FR5.2** Every factual claim in a copilot answer carries an inline, clickable citation pill formatted `[Doc Year, Page X]`.
- **FR5.3** Clicking a citation pill scrolls the left pane to the matching slab row or source excerpt and briefly highlights it.
- **FR5.4** Each copilot turn renders a collapsible tool-call trace when a tool ran (for example `calculate_tax(120000, single, detected)` with its JSON result).
- **FR5.5** When the documents and tools cannot answer, the copilot explicitly states the information is not present in the provided records; it never guesses.
- **FR5.6** The copilot is stateless per question (each message independently retrieves and answers), keeping only the last 4 turns for pronoun resolution; a Reset control clears the conversation.
- **FR5.7** Suggested starter prompts are offered in the chat footer.

### FR6 Frontend Fidelity to mockup.html

- **FR6.1** The workspace is a 56 px navbar plus a 60/40 split pane (left analytical canvas, right copilot dock) on desktop.
- **FR6.2** The visual system matches the mockup: `#F8FAFC` background, `#FFFFFF` cards with `1px solid #E2E8F0` borders, `#0F172A` ink, `#059669` emerald for verified/positive, `#2563EB` cobalt for active/citation elements, Inter and JetBrains Mono fonts, Lucide icons, and `font-variant-numeric: tabular-nums` on every percentage, currency amount, and table column.
- **FR6.3** Below 900 px the layout stacks to a single column, keeping every control keyboard-accessible.
- **FR6.4** The UI provides the empty state (no documents loaded), the extraction-failure state, and the zero-taxable-income state, each with a clear next action.

### FR7 Local Runtime & Configuration

- **FR7.1** Runtime configuration comes from `.env`: `LOCAL_LLM_BASE_URL` (default `http://localhost:11434/v1`), `LOCAL_QWEN_MODEL`, and `LOCAL_EMBEDDING_MODEL`.
- **FR7.2** The application makes zero cloud model calls and emits no external telemetry; all inference, embeddings, and storage are local.
- **FR7.3** A single command starts the whole application (backend + frontend) on the developer's machine.

## Non-Functional Requirements

- **NFR1 Performance**: PDF ingestion (pre-parse + extraction) completes in under 15 s per document; the deterministic tax calculation completes in under 100 ms per call.
- **NFR2 Accuracy**: Extracted slab figures are 100% numerically accurate against the source tables; 0% of tax arithmetic is performed by the LLM.
- **NFR3 Test Quality**: The suite covers at least 80% of lines and branches (pytest for Python, Vitest for TypeScript) and the 15-query golden Q&A/math eval suite passes whenever retrieval or extraction changes.
- **NFR4 Accessibility**: The UI meets WCAG 2.1 AA (keyboard navigable, ARIA labels, visible focus indicators, reduced-motion support).
- **NFR5 Security & Privacy**: All tax PDFs, extracted slabs, and embeddings stay on the local machine; secrets are checked with gitleaks and dependencies are scanned offline.
- **NFR6 Reliability & Observability**: Failures surface a specific message (never a silent failure); the copilot exposes its tool traces; extraction provenance is visible per row.
- **NFR7 Maintainability**: TypeScript runs `strict: true` with no `any`; Prettier + ESLint gate TS and Ruff + Black gate Python.

## Constraints

- **C1** 100% local execution: zero cloud API calls for LLM or embeddings (hard).
- **C2** `LOCAL_LLM_BASE_URL` / `LOCAL_QWEN_MODEL` configurable via `.env` (hard).
- **C3** Local embeddings only (nomic-embed-text or bge-m3) (hard).
- **C4** Local persistence only (SQLite + sqlite-vec or LanceDB) (hard).
- **C5** Deterministic PDF table pre-parser strictly before Qwen JSON-schema extraction (hard).
- **C6** Zero LLM arithmetic: all tax math via pure calculator functions (hard).
- **C7** Frontend must match `mockup.html` layout, colors, and component hierarchy (hard).
- **C8** Data residency: all uploaded documents, extracted data, and vectors stay on local disk (hard).
- **C9** Zero cloud/infrastructure budget; solo developer; no cloud environments (soft).
- **C10** Greenfield: no legacy integrations; the only external runtime dependency is local Ollama (hard).

## Assumptions

- Consumer/developer workstation hardware runs quantized Qwen (7B–32B) acceptably; context is kept compact by passing only 2–4 pre-filtered Markdown table pages for extraction and top-k chunks for RAG.
- Sample documents are IRS Rev. Proc. 2024-40 (TY 2025) and Rev. Proc. 2025-32 (TY 2026), covering Single, Married Filing Jointly, Married Filing Separately, and Head of Household.
- The backend is a Python FastAPI service beside a Next.js frontend; vector storage is SQLite + sqlite-vec with FTS5 for BM25.
- The chat endpoint is non-streaming REST in v1.

## Out of Scope

- Multi-user authentication, OAuth, cloud databases, multi-tenant SaaS billing, enterprise RBAC.
- Full Form 1040 generation, W-2 OCR, itemized deduction receipts.
- State/international tax regimes, capital gains brackets, tax credits, 3+ year trend charts.
- Cloud LLM or embedding APIs, cloud vector databases.

## Open Questions

- Offline vulnerability-database refresh cadence and owner for dependency scanning (deferred from practices discovery).
- Exact single-command startup mechanism (script name/Makefile target) — settled during construction.
