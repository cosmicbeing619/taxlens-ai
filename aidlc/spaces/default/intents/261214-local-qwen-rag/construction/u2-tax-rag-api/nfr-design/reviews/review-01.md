## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-14
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/traceability.json > upstream_ids and coverage | NFR2.1 (exact Decimal tax math), NFR3.1 (80% coverage floor plus the 15-query golden eval), NFR7.1 (Ruff/Black clean) and NFR7.2 (mypy strict) are declared NFRs for this Unit in nfr-requirements/tech-stack-decisions.md and marked OK in nfr-requirements/traceability.json, but none appears here and no design artifact addresses them. NFR2.1 in particular leaves the money-precision strategy of the engine undesigned. | Add a row for each ID (OK with the concrete mechanism, or N/A with the reason) and state in the engine design how Decimal arithmetic and display-only rounding are enforced. | New |
| R-02 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/logical-components.md > Component Inventory | The dependency arrows are inverted: they show api -> engine -> retrieval -> copilot and store -> model_client, while the copilot is the component that drives retrieval, the engine and the model client, and the model client and store depend on nothing (store is shared by everyone). A developer wiring from this diagram builds the wrong dependency direction. | Redraw with the real directions: api -> engine, api -> copilot, copilot -> retrieval, copilot -> engine, copilot -> model_client, copilot -> store, retrieval -> model_client, retrieval -> store, with model_client and store having no outgoing edges. | New |
| R-03 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/security-design.md > Defense in Depth, NFR5.1 row | The local-only guarantee rests entirely on the configured value of LOCAL_LLM_BASE_URL; nothing validates that it is a loopback address, so a remote URL in .env would silently ship document chunks, questions and extracted slabs off the machine, against the project rule that tax documents never leave it. | Design a startup guard that refuses a non-loopback LOCAL_LLM_BASE_URL (127.0.0.1, ::1, localhost) with a plain message, and record it under NFR5.1 and BR2.12. | New |
| R-04 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/logical-components.md > Failure Domains and Blast Radius, model_client row | It claims the blast radius is "requests needing the model", but scalability-design NFR1.6 places one global semaphore around all request handling, so a stalled model call (up to the 60 s budget) makes every endpoint, including GET /slabs and POST /simulate, return 429. The real blast radius and the client behaviour during it are undesigned. | State the true blast radius (the whole API for the duration of a model call) and design the consequence: client-side serialization or retry, exempting read-only deterministic endpoints with the BR2.11 deviation recorded, or an explicit accepted 429 behaviour. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/security-design.md > Defense in Depth, NFR5.9 row | Data protection is covered only as locality: nothing says how the SQLite file and uploaded PDFs are protected at rest (file permissions, encryption, or an explicit decision that local disk trust is accepted), and no compliance regime is named even to record that none applies to this local single-user deployment. | Add one decision line each for at-rest protection of the database and uploaded documents, and for compliance scope. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/observability-design.md > Sample Log Line | The sample omits refusal_code, which NFR6.6 lists as a required field, and the design never says how request_id is generated or propagated (it is not in the REST contract either, so the UI cannot correlate a response with a log line). | Show a complete sample line (refusal_code present, null when absent) and state where request_id is created and how it reaches every log entry. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/security-design.md > Defense in Depth, NFR5.3 row | "Caps enforced before reading bytes" cannot hold for the 50-page cap, which is only knowable once the PDF is opened; the design does not say which layer checks it or how an over-page upload reaches its 413. | Say which caps are pre-read (size, document count) and where the page cap is enforced (on open, before extraction), with its 413 path. | New |
| R-08 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/nfr-design/security-design.md > Defense in Depth, NFR5.8 row | It says tracebacks stay in logs at DEBUG, but the observability design scopes DEBUG to per-stage timing and its field list has no exception or traceback field, so the two artifacts disagree on what DEBUG logging contains. | Reconcile them: name the exception fields logged at DEBUG and add them to the observability field list, or drop the traceback claim. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|

No runnable validation command was part of this pass; the stage's sensors (required-sections, upstream-coverage, linter, type-check, traceability) run at the approval gate.

### Summary

The NFR requirements are broadly mapped and the local-only, single-user posture is coherent, but four declared NFRs have no design coverage, the logical-components diagram misstates the dependency graph, the local-only guarantee is unenforced at the one outbound boundary, and the global single-request limit contradicts the claimed blast radius.
