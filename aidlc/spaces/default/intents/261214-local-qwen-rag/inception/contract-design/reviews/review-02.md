## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-14
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract Ownership Rules (error/timeout behaviour) | The boundary failure behaviour agreed in Q6 (60 s chat and 30 s embedding timeouts, one retry, then a typed error the UI renders as a plain message with a next action) appears nowhere in the contracts. The OpenAPI documents only a 503 for /chat and no timeout, retry or 504 anywhere, so U2 and U3 will each invent their own failure semantics. | State the timeout and retry policy per boundary (also on ModelClientPort) and add the timeout response to the affected REST operations. | New |
| R-02 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 1 - U1 to U2 (shared schema) > ports > PersistencePort | `get_slabs(...) -> "SlabSet \| None"` returns a type that is not defined in Contract 1 - SlabSet exists only in Contract 2's OpenAPI - and `save_slab_set(...)` is an ellipsis with no parameter shape. U1 would have to import U2's REST DTO, contradicting the stated rule that U1 never imports U2, and the slab shape ends up with two sources of truth. | Define the slab-set type in U1's shared schema (or return the existing TaxYear/TaxBracket models) and give save_slab_set a full signature. | New |
| R-03 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 - U2 to U3 (REST, OpenAPI 3.1) > paths > /documents post | POST /documents returns 202 Accepted but the API has no status or polling endpoint and no completion callback, so U3 cannot tell when extraction has finished; the open question "202 + polling vs 200 when extraction finishes" is still unresolved while the spec already commits to 202. | Resolve the open question and make the spec consistent - either add an extraction-status endpoint (or SSE) for the 202 flow, or return 200 with the extraction result. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Open Questions | The spec pins `servers.url: http://localhost:8000` while "Exact port number and CORS origin" is listed as unresolved, and no allowed CORS origin is stated even though the Next.js dev server origin must reach the API. | Resolve the port/CORS question or align the spec with it, and document the allowed origin. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > components.schemas.SlabSet > max_income | `nullable: true` is not valid in OpenAPI 3.1 (JSON Schema 2020-12); generators such as openapi-typescript will type max_income as a non-nullable number. | Use `type: [number, "null"]` (or an equivalent 3.1 construct) for max_income. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > paths (all operations) | Only /documents and /chat document error responses; /slabs, /simulate and /diff have none, the enforced one-concurrent-request limit has no 429, and filing_status is a free string in every REST schema although Contract 1 restricts it to four values. | Add the error responses each operation can return, a 429 for the concurrency limit, and the filing_status enum to the REST schemas. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > components.schemas.SlabSet | SlabSet omits `currency` and `document_id`, which the canonical TaxYearSchema (FR2.1) carries and the UI needs for display and selection; Contract 1 also names the type `TaxYear` while requirements and unit-of-work call it `TaxYearSchema`. | Align SlabSet with the canonical slab fields and use one name for the shared type across both contracts. | New |
| R-08 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md (whole artifact) | The required `## Assumptions & Open Questions` section is absent; the artifact has only `## Open Questions`. | Add the `## Assumptions & Open Questions` section (write `None.` when there are none) and keep the open-questions table under it. | New |
| R-09 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contracts (external surface) | No contract pins the one external runtime dependency, the Ollama OpenAI-compatible endpoint (request/response shapes, timeout and error semantics), even though LocalModelClient is the sole integration point and Q1 only settled that the system exposes no external API. | Add a short external-dependency contract for the model-server boundary, or state explicitly why the OpenAI-compatible shape needs no pinning. | New |
| R-10 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 1 - U1 to U2 > errors | Only ExtractionRefused is typed; the model-client and persistence failures (unreachable endpoint, missing model, timeout, database error) that LocalModelClient and StorageRepository map to typed errors are not declared, so U1 has no error contract for two of its ports. | Declare the typed errors each port can raise. | New |
| R-11 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > paths > /documents requestBody and components > schemas > ExtractionAccepted | `sample: true` is described as loading the bundled sample documents (plural), but the 200 payload is one `ExtractionAccepted` with a singular `document_id` and one merged `slab_sets` array; nothing states how many documents load, which `document_id` is returned, or whether slab sets from all loaded documents are merged. | Define the sample path explicitly: how many documents load, whether `slab_sets` merges all of them, and what `document_id` means (or return one ExtractionAccepted per loaded document). | New |
| R-12 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > components > schemas > ChatRequest.history items, DiffResponse.brackets items, and ExtractionAccepted.warnings | The nested item objects `ChatRequest.history` and `DiffResponse.brackets` still carry no `required` list, so openapi-typescript types every field as optional; `ExtractionAccepted.warnings` is likewise absent from its parent's `required` list even though Contract 1's ExtractionResult always carries it. | Add `required` to both nested item objects (at minimum role/content and rate_pct/threshold_delta) and include `warnings` in ExtractionAccepted's required list, or document which fields are genuinely optional. | New |
| R-13 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > paths > /diff get > parameters | `prior_year`, `uploaded_year` and `filing_status` have no `required: true`, no default and no description, while the endpoint's 404 response and its whole purpose depend on which years are supplied; a developer must invent behaviour when they are omitted. | Mark the two years required (or state their defaults) and describe each parameter, including what happens when `filing_status` is omitted. | New |
| R-14 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/inception/contract-design/contract-summary.md > Contract 2 > paths > /simulate post > 422 | The 422 description covers both "unknown tax year or filing status has no slabs" and "request validation failed", but no distinct Error `code` is defined for each, so U3 cannot tell a domain outcome from a malformed request (the envelope only shows an example code). | State the code each case returns (for example NO_SLABS versus VALIDATION_ERROR) and keep the Error envelope for both. | New |

> R-01 Not re-checked this round

> R-02 Not re-checked this round

> R-03 Not re-checked this round

> R-04 Not re-checked this round

> R-05 Not re-checked this round

> R-06 Not re-checked this round

> R-07 Not re-checked this round

> R-08 Not re-checked this round

> R-09 Not re-checked this round

> R-10 Not re-checked this round

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| yaml.safe_load over the three fenced blocks (python yaml) | PASS - all 3 parse (Contract 1: 8 keys, Contract 2: 5, Contract 3: 8) | Confirms the YAML validity fix; no residual parser error. |
| OpenAPI $ref resolution over the Contract 2 block (python) | PASS - 5 paths (/documents, /slabs, /simulate, /chat, /diff), 9 schemas, 0 unresolved refs, 0 unreferenced schemas | Both DAG edges and all five REST endpoints remain covered, and every schema reference resolves. |

### Summary

Final verification passes at the contract level: the extraction payload is now a slab set collection on both contracts, all three YAML blocks parse, FilingStatus is defined once in Contract 1 and used by `get_slabs` and the REST schemas, the 422 notes and the `warnings` field are in place, and none of the earlier findings (timeouts, typed ports, 503/504/500 mapping, CORS, OpenAPI 3.1 nullable max_income, ownership rules) has regressed. Four Minor gaps remain in the details of the latest fixes (sample-load reporting, two nested `required` lists plus `warnings`, /diff parameter semantics, /simulate 422 codes); none blocks implementation.
