## Sources

- [desc] Initial description: "Read @vision.md and inspect @mockup.html. Update our architecture to run 100% locally using my local Qwen model (via an OpenAI-compatible local endpoint such as Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env) for RAG grounded Q&A, tool calling, and structured slab extraction, paired with local embeddings (e.g., nomic-embed-text or bge-m3) in SQLite/LanceDB.\n\nInitialize our AIDLC workflow by updating @vision.md and creating AGENTS.md and .aidlc/01-inception-plan.md. Include a deterministic PDF table pre-parser (Docling or pdfplumber) before passing clean Markdown tables to Qwen for JSON schema extraction so local quantized models achieve 100% numeric accuracy. Confirm that you understand the data schema, the no-LLM-math constraint, the local Qwen integration, and how the frontend components must match @mockup.html before we move to Phase 2."
- [scope] Workflow-selected scope: `feature`.
- [memory:M1] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Methodology**: test-after"
- [memory:M2] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Ordering**: implement each applicable testable layer, then write and run that layer's tests."

## Q1. [product owner] What is the minimum viable scope that delivers value?
Context: TaxLens AI's MVP must deliver deterministic slab extraction, interactive simulation, and grounded Q&A. Confirm what constitutes MVP.
A. Extract tax slabs from uploaded PDFs into TaxYearSchema JSON + interactive simulator + grounded copilot with citations
B. Only slab extraction (no simulator or copilot)
C. Only simulator (no extraction or copilot)
D. Only copilot (no extraction or simulator)
X. Other (please specify)

[Answer]: A — Full vertical slice MVP: deterministic PDF slab extraction into TaxYearSchema JSON + interactive bracket simulator (with YoY diff) + grounded local Qwen copilot with clickable page/table citations.

## Q2. [product owner] What capabilities are must-have vs. nice-to-have?
Context: Use MoSCoW prioritization. Confirm what falls in each category.
A. Must-have: deterministic PDF pre-parser, TaxYearSchema JSON, calculate_tax tool, local Qwen RAG, mockup.html UI, citation pills
B. Should-have: YoY diff mode, multiple filing statuses, sample docs bundle
C. Could-have: state tax, capital gains, credits, multi-year trends beyond 2 years
D. Won't-have: multi-user auth, OAuth, cloud DB, 1040 generation, W-2 OCR, SaaS billing
X. Other (please specify)

[Answer]: X — Adjusted MoSCoW prioritization:
- Must-have: Deterministic PDF pre-parser, TaxYearSchema JSON extraction with invariant checks, deterministic calculate_tax() and YoY diff tools, local Qwen RAG with clickable citation pills, @mockup.html split-pane UI, multiple filing statuses (Single, Married Joint, Married Separate, Head of Household), 2025 vs. 2026 YoY diff mode, and pre-bundled sample docs (rp-24-40.pdf & rp-25-32.pdf) with one-click load.
- Could-have: State/international tax regimes (UK/India), capital gains brackets, tax credits, and 3+ year multi-year trend charts.
- Won't-have: Multi-user auth, OAuth, cloud DB, full Form 1040 generation, W-2/receipt OCR, and SaaS billing.

## Q3. [product owner] What are the dependencies between capabilities?
Context: Slab extraction must precede simulation; simulation needs the calculator tool; copilot needs both extraction and RAG index. Confirm the dependency order.
A. PDF pre-parser → TaxYearSchema JSON → calculator tool → simulator UI → RAG index → copilot Q&A
B. All capabilities independent — can build in any order
C. RAG index first, then extraction, then simulator
D. Not yet defined
X. Other (please specify)

[Answer]: A — Strict dependency chain: PDF table pre-parser → TaxYearSchema JSON + validation → deterministic calculator & YoY diff engine → RAG chunk/vector index → grounded Qwen copilot API → split-pane Next.js UI matching @mockup.html.

## Q4. [product owner] What is the sequencing preference (risk-first, value-first, dependency-first)?
Context: Given the deterministic pre-parser is the highest-risk component (quantized model accuracy), confirm sequencing preference.
A. Risk-first — build deterministic pre-parser + calculator tool first, then UI, then copilot
B. Value-first — build simulator UI first to show evaluator value, then extraction
C. Dependency-first — build in strict dependency order regardless of risk
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q5. [product owner] Are there hard deadlines tied to specific capabilities?
Context: This is a portfolio evaluation project. Confirm any hard deadlines.
A. No hard deadlines — paced through 29-stage AIDLC gated workflow
B. Evaluation deadline for hiring review (to be specified)
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

- For the upcoming Units of Work breakdown, partition Construction into 3 cohesive Units: (1) PDF Table Pre-Parser & Qwen Structured Extraction, (2) Deterministic Tax Engine & Hybrid RAG Copilot API, and (3) Split-Pane Fintech UI matching @mockup.html.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
