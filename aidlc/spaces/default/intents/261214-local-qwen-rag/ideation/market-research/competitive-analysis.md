# Competitive Analysis — TaxLens AI

Upstream input: `intent-statement` (from Intent Capture & Framing) — the problem statement, target customer, success metrics, initiative trigger, initial scope signal, and assumptions that frame this market review.

## Competitive Landscape

TaxLens AI competes in three categories, all confirmed in Q1–Q2: [desc][Q1][Q2]

### 1. Generic "Chat with Your PDF" Tools

**Strengths:** Fast to set up; strong on general document Q&A; no domain-specific configuration needed. [Q2]

**Weaknesses:** Naive text chunking destroys tabular relationships — separates tax percentages from filing statuses and income boundaries; LLM arithmetic hallucinations on marginal vs. effective rates; no page/table provenance; cloud-only model calls. [desc][Q1][Q2]

**Pricing:** Subscription-based, typically per-user per-month. [Q2]

### 2. Consumer Tax Preparation Software (e.g., TurboTax, H&R Block)

**Strengths:** Strong on filing workflows; handles complex form logic; established brand trust. [Q2]

**Weaknesses:** Hides bracket mechanics behind form wizards; lacks interactive simulation; no year-over-year transparency; no citation-grounded Q&A against source documents. [Q2]

**Pricing:** Tiered pricing by form complexity; upsells on audit protection and state filing. [Q2]

### 3. Static Spreadsheet Tax Calculators

**Strengths:** Formula transparency; user controls every input; free or one-time cost. [Q2]

**Weaknesses:** Manual data entry every tax year; no automated PDF ingestion; no grounded Q&A; no citation pills; no deterministic pre-parser for table accuracy. [Q2]

**Pricing:** Free or one-time purchase. [Q2]

## Where TaxLens AI Differs

TaxLens AI treats tax documents as structured financial models first, unstructured text second — extracting slabs into deterministic JSON schemas with page/table provenance, paired with a tool-assisted, citation-grounded RAG copilot. [desc][Q4]

**Differentiators confirmed in Q4:** [desc][Q4]
- 100% local Qwen + local embeddings (no cloud calls)
- Deterministic PDF table pre-parser before Qwen JSON schema extraction
- Clickable page/table citation pills
- Year-over-Year diff mode
- Inspectable AIDLC artifacts with explicit human approval gates

## Target Audience

Technical evaluators — hiring managers and senior engineering leads reviewing fintech portfolio projects — who need credible extraction accuracy, zero-hallucination tax math, and disciplined AIDLC artifacts. [desc][Q2][Q7]

## Assumptions & Open Questions

None.
