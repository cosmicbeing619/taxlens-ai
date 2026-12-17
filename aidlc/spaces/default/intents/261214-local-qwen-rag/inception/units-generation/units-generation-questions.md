# Units Generation Questions

## Q1. [delivery lead] Is the 3-Unit decomposition confirmed as the plan?
Context: Earlier you recorded: (1) PDF Pre-Parser & Qwen Structured Extraction, (2) Deterministic Tax Engine & Hybrid RAG Copilot API, (3) Split-Pane Fintech UI. This stage formalizes the DAG.

A. Yes - exactly 3 Units: U1 extraction pipeline, U2 tax engine + RAG copilot API, U3 UI
B. Split U2 into two Units (tax engine; RAG copilot) for 4 Units
C. Split U3 into two Units (simulator/table; copilot dock) for 4 Units
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q2. [architect] What kind is each Unit?
Context: The kind decides which construction design artifacts apply (service = deployed executable, ui = frontend surface, spec = contract, library = reusable code, packaging = build/distribution).

A. U1 service, U2 service, U3 ui
B. U1 library, U2 service, U3 ui
C. All service
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q3. [architect] What does the dependency DAG look like?
Context: Topology only - Delivery Planning later chooses the build order.

A. U1 -> U2 -> U3 (strict chain: UI needs the API, API needs extracted data)
B. U1 -> U2, and U3 depends only on U2's published REST contract (same chain but U3 can start against mocks)
C. All three independent (integrate at the end)
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Q9. [architect] What are the integration points between Units?
Context: These are the contracts that cross Unit boundaries.

A. REST contract (FastAPI OpenAPI schema) between U3 and U2; TaxYearSchema JSON between U1 and U2; shared TypeScript/Python schema types generated from one source
B. No formal contracts - Units integrate by convention
C. Not yet defined
X. Other (please specify)

[Answer]: A

## Q5. [architect] What deployment model?
Context: The app is local-only; every Unit ships in one repo run by one command.

A. Monolithic deploy: one repo, one start command, all Units embedded (FastAPI + Next.js)
B. Independent deploy per Unit
C. Hybrid: backend Units embedded, UI separate dev server
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
