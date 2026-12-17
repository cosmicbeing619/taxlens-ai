# Personas — TaxLens AI

## P1. Elena — Technical Evaluator (primary)

- **Role**: Hiring manager / senior engineering lead reviewing a fintech portfolio project.
- **Goals**: Judge extraction accuracy, verify the math is deterministic (no LLM arithmetic), assess UI craft against the mockup, and read the AIDLC artifacts as evidence of engineering discipline.
- **Pain points**: Demos that look polished but compute wrong; black-box chat wrappers; unverifiable numbers.
- **Context**: Spends 10 minutes with the app, may load sample docs, tries edge inputs, and inspects provenance/citations.
- **Priority**: 1 (primary).

## P2. Marcus — Taxpayer (simulated end user)

- **Role**: Individual taxpayer analyzing his own yearly tax slabs.
- **Goals**: Understand his effective vs. marginal rate, see how income fills each bracket, compare this year with last year, and ask grounded questions with citations.
- **Pain points**: Opaque tax software; no year-over-year transparency; distrust of chatbot arithmetic.
- **Context**: Uploads his Rev. Proc. PDFs (or loads samples), drags the income slider, chats with the copilot.
- **Priority**: 2.

## P3. Priya — Developer/Builder

- **Role**: The developer building and porting the app from the mockup.
- **Goals**: Clear contracts between units, testable acceptance criteria, a deterministic engine she can trust, and a local stack with no cloud dependencies.
- **Pain points**: Ambiguous specs; non-reproducible AI output; UI drift from the mockup.
- **Context**: Implements in the 3-Unit risk-first sequence, runs pytest/Vitest, pushes to `main`.
- **Priority**: 3.

## Relationships

Elena judges what Marcus uses; Priya builds it. Stories address them in that order of importance: evaluable correctness first, end-user value second, buildability third.
