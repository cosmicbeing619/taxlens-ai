# Requirements Analysis Questions

## Q1. [architect] What backend stack should serve the API?
Context: The intent statement left this open for elaboration. The frontend is Next.js. Options differ in how pdfplumber/Docling and the SQLite/LanceDB stack are reached.

A. Python FastAPI service (pdfplumber/Docling + Pydantic structured outputs + deterministic tax calculator) alongside the Next.js frontend
B. TypeScript backend only (Next.js route handlers; PDF parsing via a JS library)
C. Hybrid: Next.js frontend + Python worker service for PDF/AI, TS for the rest
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q2. [architect] Which local vector store carries the embeddings?
Context: Both are in scope; the team affirmed SQLite + sqlite-vec or LanceDB.

A. SQLite + sqlite-vec (one file, sqlite FTS5 for BM25 alongside)
B. LanceDB (columnar, built-in ANN indexing, vector-first)
C. Either works; decide during construction
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q3. [developer] What API shape should the app expose?
Context: The UI needs extraction, simulation, YoY diff, and copilot endpoints.

A. REST endpoints: POST /documents (upload/extract), GET /slabs, POST /simulate, POST /chat (non-streaming), GET /diff
B. Same but /chat streams tokens (SSE)
C. One generic /query endpoint handles everything
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q4. [quality engineer] What data limits should v1 enforce?
Context: Local quantized models have context limits; throughput matters for the evaluator experience.

A. PDFs up to 10 MB / 50 pages; up to 4 documents (2 years x 2); 1 concurrent request
B. No hard limits; rely on latency budgets only
C. Smaller: 5 MB / 25 pages, 2 documents
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q5. [quality engineer] How should bad input be handled?
Context: Real evaluators will upload things that are not clean tax tables.

A. Detect and refuse with a clear message: corrupt/encrypted PDF, no tables found, unrecognized year
B. Try best-effort extraction and flag low confidence
C. Both: refuse on unreadable files, best-effort with a confidence flag when tables exist but the schema is partial
D. Not yet defined
X. Other (please specify)

[Answer]: C

## Q6. [product owner] What are the exact YoY compare rules?
Context: The mockup shows a Compare YoY toggle with prior -> uploaded thresholds and deltas.

A. Exactly 2 years at a time (prior vs uploaded); deltas shown per bracket and for the deduction
B. Any number of years; compare the two most recent
C. Single-year view only in v1
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q7. [product owner] How should the copilot behave conversationally?
Context: The mockup shows a chat with reset, suggested prompts, tool-call traces, and citation pills.

A. Stateless per question: each message independently retrieves + answers; history kept only for display; Reset clears it
B. Stateful conversation: history sent to Qwen with each turn (subject to the context budget)
C. A with a small cap (last 4 turns) for pronoun resolution
D. Not yet defined
X. Other (please specify)

[Answer]: C

## Q8. [developer] How should Qwen be called for extraction and tool use?
Context: LOCAL_LLM_BASE_URL is OpenAI-compatible, so several calling styles exist.

A. Chat completions with JSON-schema response_format for slab extraction; native tool calling for calculate_tax
B. Prompt-engineered JSON only (parse the reply); tool calls emulated by parsing intent
C. Decide per task during construction
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
