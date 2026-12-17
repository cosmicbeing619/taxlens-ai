## Sources

- [desc] Initial description: "Read @vision.md and inspect @mockup.html. Update our architecture to run 100% locally using my local Qwen model (via an OpenAI-compatible local endpoint such as Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env) for RAG grounded Q&A, tool calling, and structured slab extraction, paired with local embeddings (e.g., nomic-embed-text or bge-m3) in SQLite/LanceDB.\n\nInitialize our AIDLC workflow by updating @vision.md and creating AGENTS.md and .aidlc/01-inception-plan.md. Include a deterministic PDF table pre-parser (Docling or pdfplumber) before passing clean Markdown tables to Qwen for JSON schema extraction so local quantized models achieve 100% numeric accuracy. Confirm that you understand the data schema, the no-LLM-math constraint, the local Qwen integration, and how the frontend components must match @mockup.html before we move to Phase 2."
- [scope] Workflow-selected scope: `feature`.
- [memory:M1] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Methodology**: test-after"
- [memory:M2] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Ordering**: implement each applicable testable layer, then write and run that layer's tests."

## Q1. [product owner] What competing products or solutions exist in the market?
Context: TaxLens AI competes with generic "chat with your PDF" tools, tax preparation software, and spreadsheet-based tax calculators. Confirm what competitors matter most for this evaluation.
A. Generic PDF chat tools (e.g., tools that naively chunk text without table awareness)
B. Consumer tax prep software (e.g., TurboTax, H&R Block)
C. Spreadsheet-based tax calculators
D. Not identified
X. Other (please specify)

[Answer]: X — All of A, B, and C: generic PDF chat wrappers (which shred multi-column tax tables), consumer tax prep software (TurboTax/H&R Block, which hide bracket mechanics behind form wizards), and static spreadsheet calculators (which require manual data entry every tax year).

## Q2. [product owner] What are their strengths, weaknesses, and pricing models?
Context: Each competitor class has distinct strengths (ease of use, breadth) and weaknesses (no table integrity, no deterministic math, cloud-only). Confirm what you want highlighted.
A. Generic PDF chat: strong on document Q&A, weak on tabular accuracy, subscription pricing
B. Tax prep software: strong on filing, weak on education/simulation, tiered pricing
C. Spreadsheet calculators: strong on transparency, weak on automation, free/one-time
D. Not yet defined
X. Other (please specify)

[Answer]: X — All of A, B, and C: generic PDF chat is fast to set up but fails on tabular accuracy and arithmetic; tax prep software handles filing well but lacks interactive simulation and year-over-year transparency; spreadsheets offer formula transparency but lack automated PDF ingestion and grounded Q&A.

## Q3. [product owner] What industry trends or regulatory shifts are relevant?
Context: Tax law changes annually (IRS Rev. Proc. updates), and local AI/privacy trends favor on-device inference. Confirm which trends matter most.
A. Annual tax bracket and deduction updates (IRS Rev. Proc. cycle)
B. Local-first AI / data privacy (no cloud model calls)
C. Deterministic computation for regulated domains
D. Not identified
X. Other (please specify)

[Answer]: X — All of A, B, and C: annual IRS Revenue Procedure inflation adjustments (requiring automated Year-over-Year diffing), enterprise demand for local-first/zero-cloud financial document privacy, and strict deterministic computation for regulated tax math.

## Q4. [product owner] What do customers expect as table-stakes vs. differentiators?
Context: For an evaluation audience, table stakes include accurate slab extraction and correct math; differentiators include local-only operation, citation-grounded answers, and AIDLC-disciplined artifacts. Confirm.
A. Table-stakes: accurate thresholds, correct tax math, clear UI
B. Differentiators: local Qwen + embeddings, deterministic PDF pre-parser, citation pills, YoY diff mode
C. Not yet defined
X. Other (please specify)

[Answer]: X — Both A and B: table-stakes are 100% accurate slab extraction, error-free marginal/effective tax math, and a crisp UI; our differentiators are 100% local Qwen + local embeddings, deterministic PDF table pre-parsing, clickable page/table citation pills, YoY diff mode, and inspectable AIDLC artifacts.

## Q5. [product owner] For internal initiatives: are there existing tools, SaaS products, or open-source alternatives?
Context: TaxLens AI is a greenfield portfolio project, not an internal tool. Confirm whether any existing tools should be considered.
A. None — greenfield build
B. Open-source PDF parsers (pdfplumber, Docling) as components
C. Local embedding models (nomic-embed-text, bge-m3) as components
D. Not applicable
X. Other (please specify)

[Answer]: X — Greenfield application built on proven open-source local components (B + C): pdfplumber or Docling for deterministic PDF table parsing, local embeddings (nomic-embed-text or bge-m3), SQLite/LanceDB for local persistence, and local Qwen via Ollama.

## Q6. [product owner] What is the build-vs-buy-vs-partner calculus?
Context: All AI components run locally (Qwen + embeddings), no cloud APIs. Confirm the build-vs-buy stance.
A. Build all components locally (Qwen via Ollama, local embeddings, SQLite/LanceDB)
B. Buy cloud APIs for LLM/embeddings (out of scope per local-first requirement)
C. Partner with tax data providers for slab updates
D. Not identified
X. Other (please specify)

[Answer]: A

## Q7. [product owner] What market size or addressable audience are we targeting?
Context: The primary evaluator is a technical hiring manager / senior engineering lead. Confirm the target audience scope.
A. Technical evaluators reviewing fintech portfolio projects
B. Individual taxpayers analyzing their own slabs
C. Tax preparers comparing years
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
