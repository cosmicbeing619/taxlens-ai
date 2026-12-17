## Sources

- [desc] Initial description: "Read @vision.md and inspect @mockup.html. Update our architecture to run 100% locally using my local Qwen model (via an OpenAI-compatible local endpoint such as Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env) for RAG grounded Q&A, tool calling, and structured slab extraction, paired with local embeddings (e.g., nomic-embed-text or bge-m3) in SQLite/LanceDB.\n\nInitialize our AIDLC workflow by updating @vision.md and creating AGENTS.md and .aidlc/01-inception-plan.md. Include a deterministic PDF table pre-parser (Docling or pdfplumber) before passing clean Markdown tables to Qwen for JSON schema extraction so local quantized models achieve 100% numeric accuracy. Confirm that you understand the data schema, the no-LLM-math constraint, the local Qwen integration, and how the frontend components must match @mockup.html before we move to Phase 2."
- [scope] Workflow-selected scope: `feature`.
- [memory:M1] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Methodology**: test-after"
- [memory:M2] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Ordering**: implement each applicable testable layer, then write and run that layer's tests."

## Q1. [architect] What existing systems must this integrate with?
Context: TaxLens AI is greenfield with no existing systems to integrate. Confirm there are no legacy systems, ERPs, or external services that must connect.
A. None — greenfield, no existing system integrations
B. Existing tax preparation software (to be specified)
C. Document management system (to be specified)
D. Not identified
X. Other (please specify)

[Answer]: A — Greenfield build with zero legacy or external system integrations; the only external runtime dependency is the local OpenAI-compatible inference server (Ollama at http://localhost:11434/v1).

## Q2. [architect] Are there regulatory/compliance requirements (PCI, HIPAA, SOC2, data residency)?
Context: Tax documents contain sensitive PII and financial data. Local-first operation addresses data residency, but confirm any specific compliance requirements.
A. Data residency — all data stays local (satisfied by 100% local stack)
B. PCI DSS (payment card data not in scope)
C. HIPAA (health data not in scope)
D. SOC2 (not required for portfolio evaluation)
E. None specified beyond local-first privacy
X. Other (please specify)

[Answer]: X — Local data residency and strict zero-egress privacy (A + D + E): all uploaded tax PDFs, extracted JSON slabs, and vector embeddings remain strictly on local disk with zero cloud model calls or external telemetry.

## Q3. [architect] What is the team's current tech stack and skill profile?
Context: The stack is defined by the local-first requirement: Next.js frontend, Python FastAPI or TypeScript backend, local Qwen + embeddings, SQLite/LanceDB. Confirm the team's comfort level.
A. Comfortable with Next.js + TypeScript + Python
B. Comfortable with local LLM/embedding tooling (Ollama, local models)
C. Comfortable with SQLite/LanceDB local persistence
D. Not yet defined
X. Other (please specify)

[Answer]: X — Comfortable across A, B, and C: Next.js + TypeScript frontend (matching @mockup.html), Python FastAPI backend with pdfplumber/Docling for deterministic table pre-parsing, local Qwen + local embeddings via Ollama, and SQLite/LanceDB local persistence.

## Q4. [architect] What are the budget and timeline constraints?
Context: This is a portfolio evaluation project with no production deployment budget. Timeline is gated by AIDLC approval stages. Confirm any constraints.
A. No production budget — local stack has zero cloud cost
B. Timeline driven by 29-stage AIDLC workflow with approval gates
C. Not yet defined
X. Other (please specify)

[Answer]: X — Both A and B: $0 cloud/infrastructure budget (100% local execution) and timeline paced through the 29-stage AIDLC gated workflow.

## Q5. [architect] Are there organizational blockers (change freeze, competing priorities)?
Context: This is a solo portfolio project. Confirm no organizational constraints.
A. None — solo project, no organizational blockers
B. Not yet defined
X. Other (please specify)

[Answer]: A

## Q6. [architect] What AWS services and accounts are currently in use?
Context: TaxLens AI runs 100% locally with no cloud dependencies. Confirm no AWS usage.
A. None — 100% local stack, no AWS services
B. Not applicable
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

- Hardware & Latency Constraint: Assume consumer/developer workstation hardware running a quantized local Qwen model (7B–32B); keep LLM context compact by passing only pre-filtered Markdown tax table pages (2–4 pages) for extraction and top-k retrieved chunks for RAG.
- Zero-Setup Evaluator Experience: Bundle sample-docs/ (IRS Rev. Proc. 2024-40 and 2025-32) and a one-click "Load Sample Docs" workflow so an evaluator can run the app locally without manual database setup.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
