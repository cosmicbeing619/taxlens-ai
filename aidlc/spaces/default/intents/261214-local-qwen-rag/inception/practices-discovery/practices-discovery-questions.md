# Practices Discovery Questions

## Q1. [release engineer] Where does the work live, and how do changes reach it?
Context: This settles the one branch that both the team's work and AI-DLC's records merge into. The current default from org.md is `main`, reached by pull request.

A. `main`, changes reach it by pull request (the org default)
B. `main`, changes pushed directly
C. A different integration branch (say which in Other)
D. Not yet defined
X. Other (please specify)

[Answer]: B — `main` branch with clean unit-level commits pushed directly after local test gates pass (solo portfolio repository).

## Q2. [release engineer] Build a thin end-to-end slice first?
Context: A walking skeleton is a minimal version that runs the whole way through, built first to prove the pieces connect before the real features go in. For this project that would be: one PDF pre-parsed, one slab extracted, one tax computed, shown in the mockup UI.

A. Yes — build the walking skeleton first
B. No — build unit by unit without a skeleton checkpoint
C. Not yet defined
X. Other (please specify)

[Answer]: B — Build unit-by-unit following our 3-Unit risk-first sequence (Unit 1: PDF Pre-Parser & Qwen Extraction → Unit 2: Deterministic Tax Engine & RAG Copilot → Unit 3: Split-Pane Fintech UI) without adding a separate skeleton unit.

## Q3. [quality engineer] How do we test: which methodology and in what order?
Context: The org default is test-after (implement a layer, then write and run its tests). The quality specialist objected that this should be your choice, not a default, and suggested alternatives.

A. test-after — implement each layer, then write and run its tests (org default)
B. TDD — write the failing test first, then implement
C. BDD — Given/When/Then scenarios first, then implement
D. custom — a mix (say which in Other)
X. Other (please specify)

[Answer]: A — Test-after methodology: implement each testable layer cleanly, then write and run its unit/integration tests.

## Q4. [quality engineer] What test tooling, coverage floor, and NFR checks?
Context: Feature scope adds an 80% line-coverage floor and CI execution before merge. The quality specialist flagged that line coverage alone is weak, and that nothing yet validates retrieval quality or latency for the RAG pipeline.

A. 80% line coverage + CI before merge; pytest/Vitest; no extra NFR checks yet
B. Same, plus branch coverage and a retrieval-quality eval (golden Q&A set) + latency budget
C. Minimal tests only
D. Not yet defined
X. Other (please specify)

[Answer]: B — 80% line + branch coverage with local pytest (Python) and Vitest (TypeScript) test runners, plus our 15-query golden Q&A/math eval suite and latency budget checks (<15s PDF ingestion, <100ms deterministic tax calculation).

## Q5. [release engineer] How does this ship?
Context: Org default is: deploy on merge to staging; production deploys gate on separate manual approval. For a local portfolio app, "deploy" may simply mean running locally.

A. Deploy on merge to staging; production gated on manual approval (org default)
B. Local-only app: no deployment environments; run on developer machine
C. Local staging + manual release step
D. Not yet defined
X. Other (please specify)

[Answer]: B — Local-only application: runs directly on the developer/evaluator machine with a single-command startup and pre-bundled sample docs (no cloud staging/production environments).

## Q6. [developer] What code style do we follow?
Context: Org default is: defer to project configs (Prettier + ESLint for TS, Black for Python), language-idiomatic naming, no project-wide rename rules. The developer specialist affirmed this.

A. Prettier + ESLint (TS/TSX), Ruff/Black (Python), idiomatic naming (org default)
B. Same, plus strict TypeScript (`strict: true`) and no `any`
C. Unopinionated / no enforced style
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q7. [security engineer] What security checks, all running offline?
Context: The stack is 100% local with zero egress, so any scanner that fetches over the network is disqualified. The security specialist proposed a local toolchain and flagged that the offline vulnerability database needs an owner and refresh cadence.

A. Offline toolchain: semgrep + bandit (SAST), gitleaks (secrets), osv-scanner/Trivy offline (deps), syft SBOM locally; vuln DB refreshed manually before each release
B. Minimal: gitleaks + dependency scan only
C. None for v1
D. Not yet defined
X. Other (please specify)

[Answer]: B

## Q8. [security engineer] Record the privacy constraints as hard rules?
Context: Your own requirements say all tax PDFs, extracted slabs, and embeddings stay on local disk with zero cloud calls and no telemetry. Recording them as NEVER rules makes them enforced constraints rather than intentions.

A. Yes — record `NEVER send tax documents, extracted slabs, or embeddings off the local machine` and `NEVER add cloud model calls or external telemetry`
B. Yes, but only the first rule
C. No — keep them as requirements, not practice rules
D. Not yet defined
X. Other (please specify)

[Answer]: A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
