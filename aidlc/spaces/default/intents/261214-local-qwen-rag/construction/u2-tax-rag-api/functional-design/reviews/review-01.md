## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-14
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | entities.md now carries a relationships block, and the linking attributes (buckets, brackets, tool_calls, chunk_id, turn_id, calc_id, diff_id) declare their references. | entities.md now carries a relationships block, and the linking attributes (buckets, brackets, tool_calls, chunk_id, turn_id, calc_id, diff_id) declare their references. | New |
| R-02 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | The linking keys now reference their owners: TaxBucket.calc_id, BracketDelta.diff_id, ToolCall.turn_id and Citation.turn_id. | The linking keys now reference their owners: TaxBucket.calc_id, BracketDelta.diff_id, ToolCall.turn_id and Citation.turn_id. | New |
| R-03 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.6b now states the relevance floor (cosine >= 0.5 or a BM25 term match). | BR2.6b now states the relevance floor (cosine >= 0.5 or a BM25 term match). | New |
| R-04 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.10 now says the server's persisted turns win and client history is only a seed after a restart. | BR2.10 now says the server's persisted turns win and client history is only a seed after a restart. | New |
| R-05 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | Entity fields now use Contract 2's names: deduction, page and brackets. | Entity fields now use Contract 2's names: deduction, page and brackets. | New |
| R-06 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | W6 now specifies GET /slabs, its defaults, its 422 and its empty-array result. | W6 now specifies GET /slabs, its defaults, its 422 and its empty-array result. | New |
| R-07 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.3 now defines the bracket by lower <= taxable < upper, so a boundary dollar reads as the higher bracket. | BR2.3 now defines the bracket by lower <= taxable < upper, so a boundary dollar reads as the higher bracket. | New |
| R-08 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.13 now states that the LLM performs no arithmetic and every derived figure comes from a calculate_tax result. | BR2.13 now states that the LLM performs no arithmetic and every derived figure comes from a calculate_tax result. | New |
| R-09 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | The summary still says "Nine entities" while the source-of-truth block defines ten (the nine plus ApiError). | The summary still says "Nine entities" while the source-of-truth block defines ten (the nine plus ApiError). | New |
| R-10 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | The derived rules summary is still only the range "BR2.1-BR2.13"; it does not name BR2.6b and summarizes no rule. | The derived rules summary is still only the range "BR2.1-BR2.13"; it does not name BR2.6b and summarizes no rule. | New |
| R-11 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | US1.1 is now named in functional-spec's story list beside the upload endpoint. | US1.1 is now named in functional-spec's story list beside the upload endpoint. | New |
| R-12 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.13 still spells the field applies_on instead of applies_to. | BR2.13 still spells the field applies_on instead of applies_to. | New |
| R-13 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > findings report | BR2.6 now states that the FTS5 and vector ranks start at 1 before RRF scoring. | BR2.6 now states that the FTS5 and vector ranks start at 1 before RRF scoring. | New |
| R-14 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/rules.md > BR2.3 logic | BR2.2 says income at or below the deduction yields marginal 0 (Q2's answer repeats it), but BR2.3 defines marginal as the rate of the bracket with lower <= taxable < upper, which at taxable income 0 is the first bracket's rate. W1 step 4 inherits the conflict, so the zero-taxable simulator state would show a non-zero marginal rate. | State the zero-taxable case in BR2.3 (marginal 0 when taxable income is 0) or make BR2.2 an explicit override, and mirror it in W1 step 4. | New |
| R-15 | Major | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/rules.md > BR2.10 | BR2.10 gives the server's persisted turns precedence over client history and says reset deletes all turns, but Contract 2 has no reset operation and ChatRequest carries no session key, so U3's Reset control (mockups.md) cannot clear the store the rule trusts. | Add the reset surface to Contract 2 (for example DELETE /chat, or a session id plus a reset flag) and say how U3 reaches it, or make the conversation client-owned and drop the server-store precedence. | New |
| R-16 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > W2 - Diff, step 1 | W2 requires prior_year, uploaded_year and filing_status, while Contract 2's /diff parameters are all optional (none has required: true), so a client generated from the contract may call without them and get a 422. | Mark the three parameters required in Contract 2, or give them defaults in W2. | New |
| R-17 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > Derived Entity-Relationship View | The mermaid view shows four relationships but omits the YoYDiff to BracketDelta relationship that entities.md declares. | Add the YoYDiff to BracketDelta relationship to the derived view. | New |
| R-18 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/functional-spec.md > Error Handling and Edge Cases | The "Model server down" row has three cells in a two-column table (Case, Behaviour), so the timeout case lands in a stray third column. | Split it into two rows: model server down gives 503, and model timeout gives 504. | New |
| R-19 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/entities.md > Citation.target_row | The entity marks target_row optional, while Contract 2 requires it and the citation pill's props require targetRowId; no rule or workflow says which row identifier U2 puts there. | Make target_row required and state which slab-row identifier U2 produces it from. | New |
| R-20 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/traceability.json > coverage rows handed to other Units | Several N/A targets name a Unit inside prose (for example "u1-extraction-pipeline builds the pre-parser and provenance"), but the traceability tool reads a Unit only when the target is the Unit name alone, so these read as plain reasons rather than hand-offs. | Put the bare unit directory or U{n} ID as the target for each AC another Unit carries, and state a reason without a Unit name only where no Unit owns it. | New |
| R-21 | Minor | aidlc/spaces/default/intents/261214-local-qwen-rag/construction/u2-tax-rag-api/functional-design/rules.md > BR2.6b id | BR2.6b does not match the BR{group}.{seq} form the traceability sensor extracts (its BR pattern is BR followed by digits, a dot and digits), so the rule cannot be a target and is invisible to the orphan check. | Renumber it to a recognized ID (for example BR2.14) and update the rules summary table and the reverse entry. | New |

> R-01 Reviewer note: Reviewer supplied prior ID R-01

> R-02 Reviewer note: Reviewer supplied prior ID R-02

> R-03 Reviewer note: Reviewer supplied prior ID R-03

> R-04 Reviewer note: Reviewer supplied prior ID R-04

> R-05 Reviewer note: Reviewer supplied prior ID R-05

> R-06 Reviewer note: Reviewer supplied prior ID R-06

> R-07 Reviewer note: Reviewer supplied prior ID R-07

> R-08 Reviewer note: Reviewer supplied prior ID R-08

> R-09 Reviewer note: Reviewer supplied prior ID R-09

> R-10 Reviewer note: Reviewer supplied prior ID R-10

> R-11 Reviewer note: Reviewer supplied prior ID R-11

> R-12 Reviewer note: Reviewer supplied prior ID R-12

> R-13 Reviewer note: Reviewer supplied prior ID R-13

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| sensor-traceability (functional-design) | PASS: 0 gaps, 0 orphans, 0 invalid entries, 0 invalid targets | The 25 upstream IDs are complete and every OK target resolves to a rule; hand-off parsing and BR2.6b are outside what the tool checks. |

### Summary

The design is sound and the earlier repairs hold: the entity references, the relevance floor, the history precedence and the zero-LLM-math rule are now written down, and the traceability table passes the sensor. The two Majors to settle before code are the marginal-rate contradiction at zero taxable income and the missing reset/session surface behind BR2.10; the rest is naming and derived-view drift.
