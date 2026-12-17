# Decision Log — TaxLens AI (Ideation Phase)

## Upstream Inputs

This log records decisions from: `intent-statement`, `stakeholder-map`, `scope-document`, `intent-backlog`, `competitive-analysis`, `feasibility-assessment`, `constraint-register`, `wireframes`.

## Decisions by Stage

### Intent Capture & Framing (Stage 1)

| Decision | Value | Source |
|----------|-------|--------|
| Scope | `feature` (workflow-selected) | [scope] |
| Business problem | Eliminate tax table extraction errors via deterministic pre-parser + Qwen JSON schema; run 100% locally; zero LLM arithmetic; initialize AIDLC workflow | Q1 (X — All of A, B, C, D) |
| Customer | Technical evaluator (Hiring Manager / Senior Engineering Lead); simulated end-user persona | Q2 (A with C as simulated persona) |
| Success metrics | 100% numeric accuracy; 0% LLM arithmetic; UI matches @mockup.html; 100% local stack | Q3 (X — All four) |
| Trigger | Local-first privacy; deterministic numeric reliability; verifiable AIDLC workflow | Q4 (X — All three) |
| Stakeholders | Evaluator, Developer, End User persona | Q5 (X — All three) |
| Scope decision-maker | You (the person requesting this work) | Q6 (A) |
| Communication cadence | AIDLC approval gates at each stage; no separate cadence | Q7 (A) |
| Out of scope (v1) | Multi-user auth/OAuth/cloud DB; Form 1040 generation/W-2 OCR; multi-tenant SaaS billing/RBAC | Q8 (X — All of A, B, C) |

### Market Research & Competitive Analysis (Stage 2)

| Decision | Value | Source |
|----------|-------|--------|
| Competitors | Generic PDF chat, tax prep software, spreadsheet calculators | Q1 (X — All of A, B, C) |
| Strengths/weaknesses/pricing | All three competitor classes analyzed | Q2 (X — All of A, B, C) |
| Industry trends | Annual IRS Rev. Proc. cycle; local-first AI privacy; deterministic computation | Q3 (X — All of A, B, C) |
| Table-stakes vs differentiators | Both A and B confirmed | Q4 (X — Both A and B) |
| Existing tools | Greenfield built on open-source local components (pdfplumber/Docling, local embeddings, SQLite/LanceDB, local Qwen via Ollama) | Q5 (X — B + C) |
| Build-vs-buy | Build all components locally | Q6 (A) |
| Market size | Technical evaluators reviewing fintech portfolio projects | Q7 (A) |

### Feasibility & Constraints (Stage 3)

| Decision | Value | Source |
|----------|-------|--------|
| Existing systems | Greenfield, zero legacy/external integrations; only external runtime dependency is local Ollama | Q1 (A) |
| Regulatory/compliance | Local data residency + strict zero-egress privacy (A + D + E) | Q2 (X — A + D + E) |
| Tech stack/skills | Next.js + TypeScript frontend, Python FastAPI backend, local Qwen + embeddings via Ollama, SQLite/LanceDB | Q3 (X — A, B, C) |
| Budget/timeline | $0 cloud budget; timeline paced through AIDLC gated workflow | Q4 (X — Both A and B) |
| Organizational blockers | None — solo project | Q5 (A) |
| AWS services | None — 100% local stack | Q6 (A) |

### Scope Definition & Prioritization (Stage 4)

| Decision | Value | Source |
|----------|-------|--------|
| Minimum viable scope | Full vertical slice MVP: PDF pre-parser → TaxYearSchema JSON → calculator/YoY diff → RAG index → copilot → UI | Q1 (A) |
| Must-have | Expanded list: deterministic pre-parser, TaxYearSchema with invariant checks, calculate_tax() + YoY diff tools, local Qwen RAG with citation pills, @mockup.html UI, multiple filing statuses, 2025 vs 2026 YoY diff, pre-bundled sample docs | Q2 (X — adjusted MoSCoW) |
| Could-have | State/international tax regimes, capital gains brackets, tax credits, 3+ year trend charts | Q2 (X) |
| Won't-have | Multi-user auth/OAuth/cloud DB, Form 1040 generation, W-2 OCR, SaaS billing | Q2 (X) |
| Dependency chain | PDF pre-parser → TaxYearSchema JSON → calculator & YoY diff → RAG index → copilot API → split-pane UI | Q3 (A) |
| Sequencing | Risk-first — deterministic pre-parser + calculator tool first | Q4 (A) |
| Deadlines | No hard deadlines — paced through AIDLC gated workflow | Q5 (A) |
| Construction Units | 3 Units: (1) PDF Pre-Parser & Qwen Extraction, (2) Tax Engine & RAG Copilot API, (3) Split-Pane Fintech UI | Assumption |

### Rough Mockups & Concept Visualization (Stage 5)

| Decision | Value | Source |
|----------|-------|--------|
| Entry points/screens | Navbar → left canvas (KPIs + simulator + slab table) → right copilot dock, matching @mockup.html | Q1 (A) |
| Core user flow | Upload/load → extract slabs → simulate tax → Q&A with citations → YoY compare | Q2 (A) |
| Information hierarchy | KPIs → Simulator → Slab Table on left canvas; Copilot dock on right | Q3 (A) |
| Design system | @mockup.html visual system exactly (#F8FAFC bg, #FFFFFF cards, #0F172A ink, #059669 emerald, #2563EB cobalt, Inter + JetBrains Mono, Tailwind, Lucide) | Q4 (A) |
| Form factors | Desktop primary (60/40 split-pane); mobile-responsive stacked below 900px | Q5 (A) |
| Accessibility | WCAG 2.1 AA (keyboard navigable, ARIA labels, focus indicators, reduced motion) | Q6 (A) |

### Approval & Handoff (Stage 6)

| Decision | Value | Source |
|----------|-------|--------|
| Stakeholders agree on intent and scope | Yes | Q1 (A) |
| Critical risks acknowledged with mitigations | Yes | Q2 (A) |
| Budget/resource commitment | Yes — developer time, local hardware | Q3 (A) |
| Rough mockups reflect shared vision | Yes | Q4 (A) |
| Market research supports investment | Yes | Q5 (A) |
| Mobs staffed and scheduled | Yes — solo developer will staff and schedule all Units | Q6 (A) |

## Go/No-Go Recommendation

**GO** — All Ideation stages complete and approved. The 100% local architecture is technically feasible. Stakeholders agree; risks mitigated; resources committed; market research supports investment.

## Assumptions & Open Questions

- Construction will be partitioned into 3 cohesive Units (recorded at Scope Definition).
- Interactive Citation Highlighting: Clicking an inline citation pill scrolls to and highlights the corresponding slab row in the left pane (recorded at Rough Mockups).
- Open Question for Elaboration: Confirm backend architecture choice — Python FastAPI service vs TypeScript backend.
