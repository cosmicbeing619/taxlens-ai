# Functional Specification - u2-tax-rag-api

Stories this Unit implements: US1.1 (upload endpoint), US2.1 (API side), US3.1, US4.1 (API side), US5.1 (service side), US7.1.

## Workflows

### W1 - Simulate (POST /simulate)

1. Validate {income, filing_status, tax_year?} (tax_year defaults to the most recent persisted year; negative income is a 422).
2. Read the SlabSet for (year, status) through the persistence port; none is a 422.
3. Run calculate_tax (BR2.2): taxable = max(0, income - deduction); walk brackets filling buckets.
4. Compute marginal and effective rates (BR2.3).
5. Reconcile buckets (BR2.4); a mismatch is a 500.
6. Return the CalculationResult mapped field-for-field onto SimulateResponse (Contract 2 names: deduction, tax, effective_rate, marginal_rate, taxable_income, buckets).

### W2 - Diff (GET /diff)

1. Require prior_year, uploaded_year, filing_status; both years must exist (404 otherwise).
2. Pair brackets by rate and compute threshold deltas; compute the deduction delta (BR2.5).
3. Return YoYDiff as DiffResponse.

### W3 - Index (part of POST /documents)

1. After U1 extraction, split rule/footnote text into chunks (<=1200 chars, metadata year/page/section).
2. Embed each chunk through the model port; store vectors in sqlite-vec and text in FTS5.
3. Replacing a document replaces its chunks atomically.

### W4 - Chat (POST /chat)

1. Validate the message and at most 4 history turns (BR2.10).
2. Retrieve top 5 chunks by RRF (BR2.6).
3. Build the prompt: system policy (answer only from sources, cite, abstain), retrieved chunks with [year, page], last 4 turns, the calculate_tax tool definition.
4. Tool loop (BR2.7): run at most 2 iterations, appending each tool result.
5. Citation check (BR2.8); on failure or no sources, answer with the abstention message (BR2.9).
6. Persist the assistant turn and citations; return ChatResponse {answer, citations, tool_calls}.

### W5 - Upload (POST /documents)

1. Enforce one concurrent request (429) and the upload caps (413 / 409).
2. Hand the PDF to U1's parse/extract pipeline through its ports.
3. Index the rule text (W3).
4. Return ExtractionAccepted {document_id, confidence, warnings, slab_sets}.
5. Any refusal from U1 maps to a 422 with the Error envelope.

### W6 - Slab Reads (GET /slabs)

1. Read optional tax_year (default: the most recent persisted year) and filing_status (default: single).
2. Invalid values (unknown year or status enum) are a 422 in the Error envelope.
3. Return every SlabSet matching the filters as an array (empty array when none).

## State Machine - ConversationTurn

```
[idle] --user message--> [user_turn persisted] --tools--> [tool results appended]
   --final answer--> [assistant turn + citations persisted] --> [idle]
   --citation check fails--> [abstention turn persisted] --> [idle]
   --reset--> [idle] (all turns deleted)
```

## Derived Entity-Relationship View

```mermaid
erDiagram
    CalculationResult ||--o{ TaxBucket : "contains"
    DocumentChunk ||--o{ EmbeddingRecord : "vectorized as"
    ConversationTurn ||--o{ ToolCall : "records"
    ConversationTurn ||--o{ Citation : "carries"
```

## Derived Rules Summary

See `rules.md` (source of truth): BR2.1-BR2.13.

## Error Handling and Edge Cases

| Case | Behaviour |
|---|---|
| Second concurrent request | 429 with the Error envelope (BR2.11) |
| Upload over 10 MB / 50 pages | 413 |
| Fifth document | 409 |
| Corrupt/encrypted/no-table PDF | 422 from U1's refusal, message passed through |
| Unknown year or status | 422 |
| Missing year in /diff | 404 |
| Model server down | 503; timeout | 504 (from the model client) |
| Zero retrieval results | Copilot answers from tools or abstains (BR2.9) |
| Answer contains an uncited number | Replaced by the abstention message (BR2.8) |

## Assumptions & Open Questions

- The six design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
