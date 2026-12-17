# Project Vision: TaxLens AI — Fintech Tax Intelligence & Grounded RAG Workspace

> **AIDLC Artifact:** `vision.md` (Phase 1 — Inception Input)  
> **Target Agent Runtime:** OpenCode (`opencode`)  
> **Visual Reference:** `./mockup.html` (Static HTML/Tailwind UI Blueprint)

---

## 1. Executive Summary & Problem Statement
Yearly tax slab circulars and revenue procedures (e.g., IRS Revenue Procedures, national budget tax notifications) are dense, multi-table PDF documents filled with bracket thresholds, filing statuses, deductions, and conditional footnotes. 

Standard "chat with your PDF" prototypes fail on tax documents for two reasons:
1. **Naive Text Chunking Destroys Tabular Relationships:** Splitting tables by character count separates tax percentages (e.g., `22%`) from their corresponding filing statuses and income boundaries.
2. **LLM Arithmetic Hallucinations:** Relying on generative language models to compute marginal vs. effective tax rates leads to subtle, unacceptable numerical errors.

**TaxLens AI** solves this by treating tax documents as **structured financial models first** and **unstructured text second**. It extracts tax slabs into deterministic JSON schemas for real-time interactive simulation and multi-year comparison, while pairing them with a tool-assisted, citation-grounded RAG copilot.

---

## 2. Target Audience & Portfolio Positioning
* **Primary Evaluator:** Technical Hiring Manager / Senior Engineering Lead.
* **Product Positioning:** A crisp, institutional-grade **Fintech Tax Intelligence Workspace** (inspired by Linear, Stripe, and Ramp) rather than an academic or generic chatbot wrapper.
* **Core Demonstration Goals:**
  1. **Structured Extraction Reliability:** Deterministic schema enforcement (`TaxYearSchema`) with page/table provenance.
  2. **Deterministic + Generative Hybrid AI:** Offloading all tax math to pure TypeScript/Python functions exposed as tools to the LLM.
  3. **Disciplined AIDLC Engineering:** Traceable specifications, visual mockup alignment, and an automated golden evaluation suite.

---

## 3. Core Functional Scope (MVP)

### 3.1 Dual-Track Document Ingestion
* **Track A — Structured Slab Extraction:** Parse uploaded yearly tax PDFs into a strict canonical JSON schema capturing tax year, jurisdiction/regime, standard deductions, and ordered tax brackets (`min_income`, `max_income`, `rate_pct`, `base_tax`, `source_page`).
* **Track B — Rule & Footnote Indexing:** Chunk explanatory notes, exemptions, surcharges, and edge-case rules separately with metadata (`year`, `page_number`, `section_title`) for hybrid retrieval (keyword BM25 + dense vector embeddings).
* **Zero-Friction Onboarding:** Include a one-click **"Load Sample 2025 & 2026 Tax Docs"** trigger so evaluators can immediately explore extraction, year-over-year diffs, simulation, and grounded Q&A without uploading a file first.

### 3.2 Interactive Tax Slab Dashboard & Simulator
* **Extracted Slab Matrix:** Clean tabular display of all extracted tax percentages, income thresholds, and source provenance pills (e.g., `Source: p. 4, Table 1 • Verified`).
* **Interactive Income Simulator:** A real-time gross income slider and numeric input that computes:
  * Total Estimated Tax Liability
  * Effective Tax Rate (`%`)
  * Marginal Tax Bracket (`%`)
  * Bracket-by-Bracket Visual Fill Bar (showing exact dollar amounts taxed in each bucket)
* **Year-over-Year (YoY) Diff Mode:** When two tax years are loaded, automatically calculate and display bracket threshold shifts and deduction deltas (`+$750 threshold shift`, `-0% rate change`).

### 3.3 Grounded RAG & Tool-Assisted Copilot
* **Deterministic Tool Execution:** The chatbot MUST NEVER perform mental arithmetic. Any user query involving tax calculations (e.g., *"How much tax do I pay on $142,500?"*) must invoke the `calculate_tax(income, filing_status, year)` tool backed by the extracted JSON store.
* **Strict Citation Enforcement:** Every factual claim from the document text must include clickable inline citations formatted as `[Doc Year, Page X]` that highlight the corresponding row or source excerpt in the UI.
* **Explicit Abstention:** If a query cannot be answered from the uploaded tax documents or deterministic tools, the assistant must explicitly state that the information is not present in the provided records.

---

## 4. Non-Goals (Strict Scope Boundaries)
To keep the application focused, crisp, and achievable within a rapid AIDLC build cycle, the following are explicitly **out of scope**:
* Multi-user authentication, OAuth, or cloud database provisioning (use local SQLite / embedded vector storage + local filesystem/state).
* Full personal tax return filing (1040 form generation, W-2 OCR, or itemized deduction receipts).
* Multi-tenant SaaS billing or enterprise RBAC.

---

## 5. Technical Architecture & Stack

* **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS, `shadcn/ui`, Lucide Icons.
  * *Typography Constraint:* Enforce `font-variant-numeric: tabular-nums` on all percentages, currency amounts, and table columns.
* **Backend & AI Orchestration:** Next.js Route Handlers (or FastAPI microservice) using Vercel AI SDK / OpenAI-compatible structured outputs (`Zod` / `Pydantic`).
* **Storage & Hybrid Retrieval:** Local SQLite (`better-sqlite3` or Python `sqlite3` + `sqlite-vec` / `LanceDB`) combining lexical search (FTS5/BM25) for exact tax terminology and vector search for semantic rule queries.

### Canonical Data Contract (`TaxYearSchema`)
```json
{
  "document_id": "irs-rev-proc-2025",
  "tax_year": 2025,
  "currency": "USD",
  "filing_statuses": {
    "single": {
      "standard_deduction": 15000,
      "source_page": 3,
      "brackets": [
        { "rate_pct": 10.0, "min_income": 0, "max_income": 11925, "source_page": 4 },
        { "rate_pct": 12.0, "min_income": 11925, "max_income": 48475, "source_page": 4 },
        { "rate_pct": 22.0, "min_income": 48475, "max_income": 103350, "source_page": 4 }
      ]
    }
  }
}
```

---

## 6. UI/UX & Visual Blueprint Instructions (`./mockup.html`)
> **DIRECTIVE FOR OPENCODE AGENT:**  
> A standalone static HTML/Tailwind UI prototype exists at **`./mockup.html`** in the repository root. You MUST inspect `./mockup.html` before generating any frontend components and treat it as the **authoritative visual and layout specification**.

### Required Layout & Visual Fidelity Rules
1. **Split-Pane Workspace Architecture:**
   * **Top Header (`56px` height):** App title + badge, Document/Year selector (`2025 vs. 2026` toggle), Filing Status segmented control (`Single`, `Married Filing Jointly`, `Head of Household`), and primary `+ Upload Tax PDF` / `Load Sample Docs` actions.
   * **Left Analytical Canvas (`60%` desktop width, scrollable):**
     * **Row 1:** 3 high-contrast KPI cards (`Effective Tax Rate`, `Marginal Bracket`, `Estimated Tax & Deduction`).
     * **Row 2:** Interactive Gross Income Simulator card with range slider, quick-preset chips (`$65k`, `$120k`, `$210k`), and a horizontal stacked bar chart breaking down dollars taxed per bracket.
     * **Row 3:** Extracted Tax Slab Table displaying Rate (`%`), Taxable Income Range, Tax in Bracket, YoY Delta pill, and clickable Source Page badge.
   * **Right Grounded Copilot Dock (`40%` desktop width, fixed height):**
     * Header with grounded status indicator (`Grounded in 2 Docs • Calculator Tool Active`).
     * Scrollable message feed with structured assistant responses, inline clickable `[2025, p. 4]` citation pills, and collapsible tool-call trace badges (e.g., `⚡ Ran calculate_tax($120,000, single, 2025)`).
     * Footer with suggested starter prompt chips and crisp input bar.
2. **Aesthetic Direction:** High-craft light-mode fintech palette (`#F8FAFC` app background, `#FFFFFF` elevated cards with `1px solid #E2E8F0` borders, `#0F172A` primary slate ink, `#059669` emerald accents for verified/positive deltas, and `#2563EB` cobalt for active brackets/citations). Do NOT replace this layout with a generic centered chat box or Streamlit-style sidebar.

---

## 7. AIDLC Workflow & Verification Gates
OpenCode must execute this project across four gated phases, storing outputs in `.aidlc/`:

1. **Gate 1 — Inception (`AGENTS.md` & `.aidlc/01-requirements.md`):**
   * Read `vision.md` and `./mockup.html`.
   * Generate `AGENTS.md` codifying the no-LLM-math rule, visual alignment with `./mockup.html`, and TypeScript/Python conventions.
2. **Gate 2 — Elaboration (`.aidlc/02-architecture.md` & Extraction Pipeline):**
   * Implement `TaxYearSchema`, PDF parser, deterministic `calculateTax()` engine, and hybrid RAG indexer.
   * Verify extraction accuracy against two sample yearly tax documents before touching UI code.
3. **Gate 3 — Construction (Frontend Port from `./mockup.html` + RAG Wiring):**
   * Port the exact layout, color tokens, and component hierarchy from `./mockup.html` into modular Next.js + `shadcn/ui` components wired to live backend endpoints.
4. **Gate 4 — Verification (`tests/eval_rag.py` & `README.md`):**
   * Run a 15-case golden evaluation suite covering exact bracket lookups, `$1`-over-threshold edge cases, multi-year comparisons, and out-of-scope abstention tests.