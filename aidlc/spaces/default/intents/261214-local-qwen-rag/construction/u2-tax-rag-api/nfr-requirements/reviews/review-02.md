## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-14
**Iteration:** 2
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/traceability.json > coverage rows for NFR2, NFR3 and NFR7 | All three are marked OK, but their targets are business-rule IDs (BR2.1, BR2.4, BR2.13), a test command and lint tools; no NFR2.y, NFR3.y or NFR7.y requirement exists in any of the unit's NFR artifacts, so the OK status points at nothing a reader can trace. | Add the missing detailed requirements in the owning artifacts (for example exact-Decimal tax figures and zero LLM arithmetic for NFR2, the coverage floor plus the golden eval for NFR3, the Ruff/Black/mypy gates for NFR7), give each an NFRx.y ID, and point coverage at those IDs - or mark the row N/A with the reason. | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/performance-requirements.md > NFR1.4, with reliability-requirements.md NFR6.2 and NFR6.5 | NFR1.4 calls 60 s a hard budget for POST /chat and NFR6.2 promises the 504 after that 60 s budget, while NFR6.5 and Contract 3 allow one retry on timeout - so the worst case is about 120 s and the timeout test has no single bound to assert. | Decide whether 60 s is per attempt or the whole request, state it once, and make the retry fit inside the budget (or raise the stated budget to cover two attempts) in both artifacts. | Resolved (reviewer) |
| R-03 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/observability-requirements.md > NFR6.8 | NFR6.8 says slab rows carry source_table_id through GET /slabs to the UI, but neither Contract 1's TaxBracket nor Contract 2's SlabSet schema has that field - only source_page and bracket_id - so the UI cannot rely on it. | Add source_table_id to the SlabSet bracket schema in Contract 2 (and Contract 1 with U1), or restate NFR6.8 in terms of the fields that are actually published. | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/security-requirements.md > whole artifact (no authentication or authorization row) | The artifact never states that the API has no authentication or authorization and why; the Q&A answer records "no authn (local single-user)" but that reasoning did not reach the security requirements, and CORS/origin handling (Contract 2 allows the localhost:3000 dev origin) is not discussed as a threat consideration. | Add a row recording the trust model: single-user local process bound to 127.0.0.1, no authn/authz, which origins may call it, and whether mutating endpoints check Origin. | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/tech-stack-decisions.md > DB row | The rationale says "SQLite chosen at Q2", but Q2 is the security-scope question; the database choice appears in Q6. | Correct the reference to Q6. | Unresolved |
| R-06 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/tech-stack-decisions.md > Lint/format/types row | mypy is labelled "Team-affirmed", but the affirmed practices and requirements name only Ruff and Black for Python (and Prettier/ESLint for TypeScript), so the affirmation claim is not accurate for mypy. | Give mypy its own rationale (strict typing at the contract boundary) or mark it as a project choice rather than team-affirmed. | Unresolved |
| R-07 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/security-requirements.md > NFR5.7 | It says `.env` is gitignored, but the workspace .gitignore has no .env entry. | Add .env (and .env.*) to .gitignore, or drop the claim. | Resolved (reviewer) |
| R-08 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/scalability-requirements.md > NFR1.8 | NFR1.8 says SQLite WAL lets reads interleave, but NFR1.6 (and BR2.11, and Contract 2's 429 on every endpoint) allows exactly one in-flight request, so no read can ever interleave with a write at the API level. | Say what WAL is actually for (crash safety, future relaxation) or scope the single-request limit to mutating endpoints and update the contract. | Unresolved |
| R-09 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/performance-requirements.md > NFR1.3, with Contract 3 timeouts | POST /documents targets under 15 s, but the model port allows a 30 s embedding timeout and Contract 2 lists a 60 s model timeout for the same endpoint; the artifact does not say which bound applies to ingestion or what a timeout there returns. | State the embedding timeout and the REST outcome for an ingestion timeout, and reconcile them with the 15 s target. | Unresolved |
| R-10 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/security-requirements.md > NFR5.3 | "U2 enforces the size/page/document caps before reading bytes" cannot hold for the page cap: the page count is only known after the PDF is parsed, so the page check happens after the bytes are read. | Say which caps are checked up front (size, document count) and that the page cap is checked from the parser's page count, with its error mapped to 413. | Unresolved |
| R-11 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/traceability.json > NFR5 coverage row | The NFR5 target lists NFR5.1 through NFR5.8, but security-requirements.md now also declares NFR5.9 (trust model), so the newly added requirement has no traceability entry while the row still reads OK. | Add NFR5.9 to the NFR5 target, or state why it is outside coverage, so every declared NFRx.y is traced. | New |
| R-12 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-requirements/security-requirements.md > Assumptions & Open Questions | The section says "None." while NFR5.7 records that .env must be added to .gitignore before it is created (open item). An open item that lives in a requirement row but not in the open-questions section is a contradiction a reader cannot resolve. | List the .env gitignore item under Assumptions & Open Questions, or settle it by adding .env to .gitignore and dropping the parenthetical. | New |

> R-01 Reviewer note: traceability.json now targets NFR2.1, NFR3.1, NFR7.1 and NFR7.2, and tech-stack-decisions.md defines each one under Derived Quality Requirements. No OK row points at a business-rule ID, a test command or a tool name any more.

> R-02 Reviewer note: NFR1.4 now states one 60 s total wall clock per request including the one retry, with each attempt getting the remaining budget. NFR6.2 (504 after the 60 s budget) and NFR6.5 (one retry) now agree with it.

> R-03 Reviewer note: NFR6.8 now promises source_page only, a field both Contract 1's TaxBracket and Contract 2's SlabSet bracket schema publish. The unbacked source_table_id is gone.

> R-04 Reviewer note: NFR5.9 now records the trust model: 127.0.0.1 bind, no authn/authz because there is one local user, and CORS limited to the http://localhost:3000 dev origin, matching Contract 2.

> R-05 Reviewer note: The DB row in tech-stack-decisions.md still says "SQLite chosen at Q2"; Q2 in nfr-requirements-questions.md is the security-scope question. The database choice is Q6.

> R-06 Reviewer note: The Lint/format/types row still marks Ruff, Black and mypy as "Team-affirmed"; the team practices affirm Ruff and Black for Python only.

> R-07 Reviewer note: NFR5.7 no longer claims .env is gitignored (the workspace .gitignore has no .env entry). It now says .env must be added to .gitignore before it is created and labels it an open item.

> R-08 Reviewer note: NFR1.8 still says SQLite WAL lets reads interleave, while NFR1.6, BR2.11 and Contract 2's 429 on every endpoint allow exactly one in-flight request.

> R-09 Reviewer note: NFR1.3 still targets under 15 s for POST /documents with no reconciliation against the 30 s embedding timeout or the 60 s chat timeout in Contracts 1 and 3, and no stated REST outcome for an ingestion timeout.

> R-10 Reviewer note: NFR5.3 still says U2 enforces the size/page/document caps "before reading bytes"; the page count only exists after the PDF is parsed.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (none provided) | not run | The dispatch named no validation command. The stage's sensors (required-sections, upstream-coverage, linter, type-check, traceability) run at the approval gate; I checked traceability by matching every coverage target against the NFRx.y IDs declared in the six artifacts, which is how the NFR5.9 omission was found. |

### Summary

The three blocking gaps are genuinely closed: the derived NFR2.1, NFR3.1, NFR7.1 and NFR7.2 now exist behind the traceability targets, the 60 s chat budget covers the retry, and NFR6.8 promises only the published source_page. What remains is five Minor findings from pass 1 that the repair did not touch (the Q2 reference, the mypy affirmation, WAL interleaving, the 15 s ingestion reconciliation, the page cap) plus two small repair-introduced gaps: NFR5.9 is missing from traceability, and the .env open item is not recorded in the open-questions section. None of these blocks implementation, so the set is READY.
