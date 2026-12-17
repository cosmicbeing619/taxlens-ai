# Initiative Brief — TaxLens AI

## Upstream Inputs

This brief aggregates the following Ideation artifacts: `intent-statement`, `stakeholder-map`, `scope-document`, `intent-backlog`, `competitive-analysis`, `feasibility-assessment`, `constraint-register`, `wireframes`.

## Intent and Problem Statement

TaxLens AI is a fintech tax intelligence workspace that treats yearly tax slab circulars and revenue procedures as structured financial models first, unstructured text second. [desc]

**Problem:** Standard "chat with your PDF" prototypes fail on tax documents because naive text chunking destroys tabular relationships (separating tax percentages from filing statuses and income boundaries) and LLMs hallucinate arithmetic when computing marginal vs. effective tax rates. [desc][Q1]

**Solution:** Extract tax slabs into deterministic JSON schemas via a PDF table pre-parser + Qwen JSON schema extraction, then pair with a tool-assisted, citation-grounded RAG copilot for real-time interactive simulation and multi-year comparison. [desc][Q1]

## Target Customer

Primary: Technical evaluator — hiring manager or senior engineering lead reviewing a portfolio fintech application who needs credible extraction accuracy, zero-hallucination tax math, and disciplined AIDLC artifacts. [desc][Q2]

Simulated end-user: Individual analyzing yearly tax slabs and comparing tax years through an interactive workspace. [Q2]

## Market Validation Summary

**Competitive landscape** (confirmed Q1–Q2): [desc]

| Competitor | Strengths | Weaknesses |
|------------|-----------|------------|
| Generic PDF chat tools | Fast setup, general document Q&A | Shreds tabular accuracy, no provenance, cloud-only |
| Consumer tax prep software | Filing workflows, brand trust | Hides bracket mechanics, no simulation, no citations |
| Static spreadsheet calculators | Formula transparency, free | Manual entry every year, no ingestion, no Q&A |

**TaxLens AI differentiators:** 100% local Qwen + embeddings (no cloud calls), deterministic PDF table pre-parser before Qwen JSON schema, clickable citation pills, YoY diff mode, inspectable AIDLC artifacts with human approval gates. [desc][Q4]

## Feasibility and Risk Highlights

**Technically feasible** — all components have mature local implementations: [desc]

| Component | Local Option | Risk |
|-----------|-------------|------|
| LLM inference | Qwen via Ollama (http://localhost:11434/v1) | High — quantized model accuracy (mitigated by deterministic pre-parser) |
| Embedding model | nomic-embed-text or bge-m3 | Low |
| Vector storage | SQLite + sqlite-vec or LanceDB | Low |
| PDF table pre-parser | pdfplumber or Docling | Medium |
| Tax calculator | Pure TypeScript/Python functions | Low |
| Frontend | Next.js + shadcn/ui + Tailwind | Low |

**Key risk:** Quantized local Qwen (7B–32B) may hallucinate on complex multi-column tax tables. **Mitigation:** Deterministic PDF pre-parser converts tables to clean Markdown before Qwen JSON schema extraction; Qwen only extracts schema from structured text. [desc][Q1]

## Scope Boundary

**Must-have (MVP):** [desc][Q2]
- Deterministic PDF pre-parser → TaxYearSchema JSON extraction with invariant checks
- Deterministic calculate_tax() tool + YoY diff engine (zero LLM arithmetic)
- Local Qwen RAG with clickable citation pills
- Split-pane UI matching @mockup.html (navbar, KPI cards, simulator, slab table, copilot dock)
- Multiple filing statuses (Single, Married Joint, Married Separate, HOH)
- 2025 vs. 2026 YoY diff mode
- Pre-bundled sample docs with one-click "Load Sample Docs"

**Won't-have:** Multi-user auth/OAuth/cloud DB, full Form 1040 generation, W-2 OCR, multi-tenant SaaS billing, cloud LLM/embedding APIs. [desc][Q2]

**Success metrics:** [desc][Q3]
- 100% numeric accuracy on extracted tax slabs
- 0% LLM arithmetic (all math via deterministic calculator tools)
- UI layout/colors/components match @mockup.html
- 100% local stack — zero cloud calls

## Concept Visuals

8 wireframe screens aligned with @mockup.html:
1. Split-pane workspace (60/40 layout: left canvas, right copilot dock)
2. KPI cards row (Effective Rate, Marginal Bracket, Estimated Tax)
3. Interactive tax simulator (gross income slider, quick preset chips, stacked bracket fill bar)
4. Extracted tax slabs table (rate, bracket, tax in bucket, tax owed, YoY delta, provenance)
5. Grounded Tax Copilot chat (citation pills, tool call trace)
6. Empty state — no documents loaded
7. Error state — extraction failure
8. Zero taxable income state

All diagrams use plain ASCII. WCAG 2.1 AA compliant. Mobile-responsive below 900px (stacked layout). [desc][Q4][Q5][Q6]

## Team Plan

Solo developer project — no team formation or mob staffing needed. Construction will be partitioned into 3 cohesive Units:

| Unit | Scope |
|------|-------|
| Unit 1 | PDF Table Pre-Parser & Qwen Structured Extraction |
| Unit 2 | Deterministic Tax Engine & Hybrid RAG Copilot API |
| Unit 3 | Split-Pane Fintech UI matching @mockup.html |

Sequencing: Risk-first — build deterministic pre-parser + calculator tool first (Q4 confirmed). No hard deadlines; paced through AIDLC gated workflow. [desc][Q4][Q5]

## Go/No-Go Recommendation

**GO.** All Ideation stages complete and approved: Intent Capture, Market Research, Feasibility & Constraints, Scope Definition, Rough Mockups. Stakeholders agree on intent and scope; all critical risks acknowledged with mitigations; resources committed; mockups match shared vision; market research supports investment; solo developer will staff and schedule all Units. The 100% local architecture is technically feasible with deterministic pre-parser guaranteeing numeric accuracy for quantized local models.

## Assumptions & Open Questions

- Construction will be partitioned into 3 cohesive Units (recorded assumption). [assumption]
- Interactive Citation Highlighting: Clicking an inline citation pill scrolls to and highlights the corresponding slab row in the left pane (recorded assumption). [assumption]
- Open Question for Elaboration: Confirm backend architecture choice — Python FastAPI service vs TypeScript backend (deferred from Intent Capture). [assumption]
