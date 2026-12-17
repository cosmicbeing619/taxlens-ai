## Sources

- [desc] Initial description: "Read @vision.md and inspect @mockup.html. Update our architecture to run 100% locally using my local Qwen model (via an OpenAI-compatible local endpoint such as Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env) for RAG grounded Q&A, tool calling, and structured slab extraction, paired with local embeddings (e.g., nomic-embed-text or bge-m3) in SQLite/LanceDB.\n\nInitialize our AIDLC workflow by updating @vision.md and creating AGENTS.md and .aidlc/01-inception-plan.md. Include a deterministic PDF table pre-parser (Docling or pdfplumber) before passing clean Markdown tables to Qwen for JSON schema extraction so local quantized models achieve 100% numeric accuracy. Confirm that you understand the data schema, the no-LLM-math constraint, the local Qwen integration, and how the frontend components must match @mockup.html before we move to Phase 2."
- [scope] Workflow-selected scope: `feature`.
- [memory:M1] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Methodology**: test-after"
- [memory:M2] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Ordering**: implement each applicable testable layer, then write and run that layer's tests."

## Q1. [product owner] What business problem are we solving?
Context: The initial description asks to update TaxLens AI to run 100% locally with Qwen, add a PDF pre-parser, and set up the AIDLC workflow. Confirm the core problem this version addresses.
A. Tax slab extraction accuracy — quantized LLMs hallucinate numeric data from PDF tax tables
B. Local-first AI — no cloud model calls; everything runs on local Qwen via Ollama
C. Deterministic tax math — never let the LLM compute tax; use pure functions as tools
D. Workflow initialization — AGENTS.md, inception plan, and AIDLC gating
X. Other (please specify)

[Answer]: X — All of A, B, C, and D combined: eliminate tax table extraction errors using a deterministic PDF table pre-parser + Qwen JSON schema, run 100% locally via Ollama/OpenAI-compatible endpoint, guarantee zero LLM arithmetic via deterministic calculator tools, and initialize the AIDLC workflow.

## Q2. [product owner] Who is the customer, and what pain are they experiencing?
Context: The mockup shows a tax analysis workspace for a single user reviewing slab tables and chatting with a grounded copilot. Confirm the target user and their pain point.
A. Technical evaluator / hiring manager reviewing a fintech demo — needs credible extraction and math
B. Individual taxpayer — needs to understand their own tax brackets and liability
C. Tax preparer — needs to compare years and file accurately
D. Not yet defined
X. Other (please specify)

[Answer]: A (with C as the simulated persona) — Primary evaluator is a Technical Hiring Manager / Senior Engineering Lead reviewing a portfolio fintech app who needs credible extraction accuracy, zero-hallucination math, and disciplined AIDLC artifacts; the simulated end-user workflow is analyzing yearly tax slabs and comparing tax years.

## Q3. [product owner] What does success look like? What metrics matter?
Context: The vision lists core demonstration goals: structured extraction reliability, deterministic + generative hybrid AI, and disciplined AIDLC engineering. Confirm what measurable success means for this version.
A. 100% numeric accuracy on extracted tax slabs via deterministic pre-parser + Qwen JSON schema
B. All tax math computed by tools, never by the LLM (zero LLM arithmetic)
C. Frontend matches mockup.html layout, colors, and component hierarchy exactly
D. Local-only stack: Qwen + local embeddings + SQLite/LanceDB, no cloud calls
X. Other (please specify)

[Answer]: X — All four (A, B, C, and D): 100% numeric accuracy on extracted tax slabs, 0% LLM arithmetic (all math via deterministic tools), UI layout/colors/components faithfully matching @mockup.html, and a 100% local stack (local Qwen + local embeddings + SQLite/LanceDB).

## Q4. [product owner] What is the trigger for this initiative?
Context: The work updates an existing architecture to run locally and initializes AIDLC. Confirm what drove this decision.
A. Need to remove dependency on cloud/proprietary models for data privacy
B. Need deterministic numeric accuracy for tax documents that naive chunking breaks
C. Need to formalize the development workflow with AIDLC gates and plan approval
D. Not identified
X. Other (please specify)

[Answer]: X — All three (A, B, and C): local-first privacy with zero cloud API dependencies, deterministic numeric reliability on multi-column tax tables, and a verifiable AIDLC workflow with explicit human approval gates.

## Q5. [product owner] Who are the key stakeholders and what does each care about?
Context: The vision names a Technical Hiring Manager / Senior Engineering Lead as the primary evaluator. Confirm who else has a stake and what they care about.
A. Evaluator — credible, institution-grade fintech demo with verified extraction
B. Developer — clear AGENTS.md, inception plan, and gated workflow to follow
C. End user — accurate tax simulation with citation-grounded answers
D. Not identified
X. Other (please specify)

[Answer]: X — All three (A, B, and C): the Hiring Manager/Evaluator (cares about extraction accuracy, grounded citations, and clean AIDLC artifacts), the Developer/Me (cares about clear AGENTS.md rules and gated execution), and the End User persona (cares about accurate tax simulation and cited Q&A).

## Q6. [product owner] Who decides scope or priority, and who influences those decisions?
Context: The scope is already set to `feature`. Confirm who owns scope decisions going forward.
A. You (the person requesting this work) — final say on scope and priority
B. Technical lead — advises on feasibility and implementation order
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q7. [product owner] Are there communication requirements or a reporting cadence?
Context: The work proceeds through AIDLC approval gates at each stage. Confirm any additional reporting needs.
A. Approval gates at each of the 29 feature-plan stages — no separate cadence needed
B. Not applicable
C. Not yet defined
X. Other (please specify)

[Answer]:A

## Q8. [product owner] What does this first version leave out?
Context: The scope is `feature` (already chosen). Name what this first version should not do; do not question whether the scope itself is right.
A. Multi-user auth, OAuth, cloud database — out of scope per the vision's non-goals
B. Full 1040 form generation, W-2 OCR, itemized deduction receipts — out of scope
C. Multi-tenant SaaS billing or enterprise RBAC — out of scope
D. Not yet defined
X. Other (please specify)

[Answer]: X — All of A, B, and C are explicitly out of scope for v1: no multi-user auth/OAuth/cloud DB, no full Form 1040 generation or W-2/receipt OCR, and no multi-tenant SaaS billing or enterprise RBAC.

## Assumptions & Open Questions

- Assumption 1 (Local Runtime): Inference runs locally via an OpenAI-compatible endpoint at http://localhost:11434/v1 configured via LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL, and LOCAL_EMBEDDING_MODEL in .env.
- Assumption 2 (Test Corpus): Primary sample documents are IRS Rev. Proc. 2024-40 (Tax Year 2025) and Rev. Proc. 2025-32 (Tax Year 2026) in sample-docs/, covering Single, Married Filing Jointly, Married Filing Separately, and Head of Household.
- Assumption 3 (Offline Persistence): All structured slabs, document chunks, and vector embeddings persist locally on disk (SQLite + sqlite-vec or LanceDB) with zero external network calls.
- Open Question for Elaboration: Confirm backend architecture choice — a lightweight Python FastAPI service (native pdfplumber/Docling + Pydantic structured outputs + deterministic tax calculator) paired with the Next.js frontend matching @mockup.html.

## Assumption Confirmation

Assumption 1 (Local Runtime): Inference runs locally via an OpenAI-compatible endpoint at http://localhost:11434/v1 configured via LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL, and LOCAL_EMBEDDING_MODEL in .env.
Assumption 2 (Test Corpus): Primary sample documents are IRS Rev. Proc. 2024-40 (Tax Year 2025) and Rev. Proc. 2025-32 (Tax Year 2026) in sample-docs/, covering Single, Married Filing Jointly, Married Filing Separately, and Head of Household.
Assumption 3 (Offline Persistence): All structured slabs, document chunks, and vector embeddings persist locally on disk (SQLite + sqlite-vec or LanceDB) with zero external network calls.
Open Question for Elaboration: Confirm backend architecture choice — a lightweight Python FastAPI service (native pdfplumber/Docling + Pydantic structured outputs + deterministic tax calculator) paired with the Next.js frontend matching @mockup.html.

A. Accept assumptions
B. Convert to follow-up questions

[Answer]: A. Accept assumptions

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
