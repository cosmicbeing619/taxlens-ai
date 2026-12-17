# Scope Document — TaxLens AI

## Upstream Inputs

- `intent-statement` — problem statement, target customer, success metrics, initiative trigger, initial scope signal, assumptions [desc]
- `feasibility-assessment` — technical viability, risk analysis, conclusion [desc]
- `constraint-register` — technical, organizational, regulatory, integration constraints [desc]

## Minimum Viable Scope

TaxLens AI's MVP delivers a full vertical slice: [desc][Q1]

1. **Deterministic PDF slab extraction** — Parse uploaded yearly tax PDFs (IRS Rev. Proc.) into TaxYearSchema JSON using pdfplumber/Docling as a deterministic pre-parser, then Qwen JSON schema extraction on clean Markdown tables
2. **Interactive bracket simulator** — Gross income slider, effective/marginal tax rate KPIs, stacked bracket fill bar, YoY diff mode
3. **Grounded local Qwen copilot** — RAG-based Q&A with clickable page/table citation pills, calculate_tax() tool for all math (zero LLM arithmetic)

## Scope Boundary

### In Scope (Must-Have)

| Capability | Description | Source |
|------------|-------------|--------|
| Deterministic PDF pre-parser | pdfplumber/Docling extracts clean Markdown tables from tax PDFs | [desc][Q2] |
| TaxYearSchema JSON extraction | Qwen extracts schema from structured Markdown with page/table provenance | [desc][Q2] |
| Invariant checks on extracted slabs | Numeric accuracy validation on extracted thresholds and rates | [desc][Q2] |
| Deterministic calculate_tax() tool | Pure function for marginal/effective tax computation; zero LLM arithmetic | [desc][Q2] |
| YoY diff engine | Bracket threshold shifts and deduction deltas between tax years | [desc][Q2] |
| Local Qwen RAG | Qwen via Ollama (LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL) for grounded Q&A | [desc][Q2] |
| Local embeddings | nomic-embed-text or bge-m3 for vector search | [desc][Q2] |
| SQLite/LanceDB persistence | Local hybrid BM25 + vector storage, zero network | [desc][Q2] |
| Clickable citation pills | [Doc Year, Page X] citations highlighting slab table rows | [desc][Q2] |
| Split-pane UI matching mockup.html | Navbar (56px), left canvas (60%), right copilot dock (40%) | [desc][Q2][Q7] |
| Multiple filing statuses | Single, Married Joint, Married Separate, Head of Household | [desc][Q2] |
| 2025 vs. 2026 YoY diff | Threshold shifts and deduction deltas | [desc][Q2] |
| Pre-bundled sample docs | rp-24-40.pdf and rp-25-32.pdf with one-click "Load Sample Docs" | [desc][Q2] |

### Out of Scope (Won't-Have)

- Multi-user authentication, OAuth, cloud database [desc][Q2]
- Full Form 1040 generation, W-2 OCR, itemized deduction receipts [desc][Q2]
- Multi-tenant SaaS billing or enterprise RBAC [desc][Q2]
- State/international tax regimes (UK/India), capital gains brackets, tax credits [desc][Q2]
- 3+ year multi-year trend charts [desc][Q2]
- Cloud LLM/embedding APIs or cloud vector databases [desc][Q2]

## Success Metrics

| Metric | Target | Source |
|--------|--------|--------|
| Numeric accuracy on extracted tax slabs | 100% via deterministic pre-parser + Qwen JSON schema | [desc][Q3] |
| LLM arithmetic | 0% — all tax math via deterministic calculator tools | [desc][Q3] |
| UI fidelity | Layout, colors, components match mockup.html | [desc][Q3] |
| Stack locality | 100% local — Qwen + embeddings + SQLite/LanceDB, zero cloud calls | [desc][Q3] |

## Constraints

| ID | Constraint | Type | Source |
|----|-----------|------|--------|
| TC-1 | 100% local execution — zero cloud API calls | Hard | [desc][Q6] |
| TC-2 | LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL configurable via .env | Hard | [desc] |
| TC-3 | Local embeddings: nomic-embed-text or bge-m3 only | Hard | [desc] |
| TC-4 | Local persistence: SQLite + sqlite-vec or LanceDB only | Hard | [desc] |
| TC-5 | Deterministic PDF table pre-parser before Qwen JSON schema | Hard | [desc] |
| TC-6 | Zero LLM arithmetic — pure calculator tool functions | Hard | [desc] |
| TC-7 | Frontend must match mockup.html layout, colors, components | Hard | [desc] |
| RC-1 | Data residency — all data stays on local disk | Hard | [Q2] |
| RC-2 | Zero egress privacy — no cloud calls, no telemetry | Hard | [Q2] |

## Assumptions & Open Questions

- Construction will be partitioned into 3 cohesive Units: (1) PDF Table Pre-Parser & Qwen Structured Extraction, (2) Deterministic Tax Engine & Hybrid RAG Copilot API, (3) Split-Pane Fintech UI matching @mockup.html. [assumption]
