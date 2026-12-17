# Entities - u2-tax-rag-api

Upstream inputs: `unit-of-work` (U2), `requirements`, `components`, `contract-summary`, `stories`.

## Entity Model (source of truth)

```yaml
entities:
  - name: CalculationResult
    description: One deterministic tax computation for an income, status and year.
    attributes:
      - { name: calc_id, type: string, required: true, unique: true }
      - { name: income, type: decimal, required: true, min: 0 }
      - { name: filing_status, type: FilingStatus, required: true }
      - { name: tax_year, type: integer, required: true }
      - { name: deduction, type: decimal, required: true, min: 0 }
      - { name: taxable_income, type: decimal, required: true, min: 0 }
      - { name: tax, type: decimal, required: true, min: 0 }
      - { name: effective_rate, type: decimal, required: true, min: 0, max: 100 }
      - { name: marginal_rate, type: decimal, required: true, min: 0, max: 100 }
      - { name: buckets, type: list, required: true, references: TaxBucket }
    constraints:
      - sum(buckets.owed) == tax and sum(buckets.in_bucket) == taxable_income (exact Decimal equality).

  - name: TaxBucket
    description: The part of the taxable income that falls inside one bracket.
    attributes:
      - { name: calc_id, type: string, required: true, references: CalculationResult }
      - { name: rate_pct, type: decimal, required: true }
      - { name: lower, type: decimal, required: true }
      - { name: upper, type: decimal, required: false }
      - { name: in_bucket, type: decimal, required: true, min: 0 }
      - { name: owed, type: decimal, required: true, min: 0 }

  - name: YoYDiff
    description: Threshold and deduction deltas between exactly two years for one filing status.
    attributes:
      - { name: diff_id, type: string, required: true, unique: true }
      - { name: prior_year, type: integer, required: true }
      - { name: uploaded_year, type: integer, required: true }
      - { name: filing_status, type: FilingStatus, required: true }
      - { name: deduction_delta, type: decimal, required: true }
      - { name: brackets, type: list, required: true, references: BracketDelta }
    constraints:
      - prior_year != uploaded_year.

  - name: BracketDelta
    description: One rate's threshold movement between the two years.
    attributes:
      - { name: diff_id, type: string, required: true, references: YoYDiff }
      - { name: rate_pct, type: decimal, required: true }
      - { name: threshold_delta, type: decimal, required: true }

  - name: DocumentChunk
    description: A retrievable piece of rule or footnote text with provenance.
    attributes:
      - { name: chunk_id, type: string, required: true, unique: true }
      - { name: document_id, type: string, required: true }
      - { name: tax_year, type: integer, required: true }
      - { name: page, type: integer, required: true, min: 1 }
      - { name: section_title, type: string, required: false }
      - { name: text, type: string, required: true }
    constraints:
      - text is non-empty and at most 1200 characters (chunk bound).

  - name: EmbeddingRecord
    description: The vector for one chunk from the configured local embedding model.
    attributes:
      - { name: embedding_id, type: string, required: true, unique: true }
      - { name: chunk_id, type: string, required: true, references: DocumentChunk }
      - { name: model_name, type: string, required: true }
      - { name: dimensions, type: integer, required: true, min: 1 }
    constraints:
      - One embedding per chunk per model; re-indexing replaces it.

  - name: ConversationTurn
    description: One message in the copilot conversation.
    attributes:
      - { name: turn_id, type: string, required: true, unique: true }
      - { name: role, type: enum, required: true, allowed_values: [user, assistant] }
      - { name: content, type: string, required: true }
      - { name: tool_calls, type: list, required: true, default: [], references: ToolCall }
      - { name: created_at, type: datetime, required: true }

  - name: ToolCall
    description: One recorded model tool invocation.
    attributes:
      - { name: turn_id, type: string, required: true, references: ConversationTurn }
      - { name: name, type: string, required: true }
      - { name: args, type: object, required: true }
      - { name: result, type: object, required: true }

  - name: Citation
    description: A pointer from an assistant claim to its source.
    attributes:
      - { name: citation_id, type: string, required: true, unique: true }
      - { name: turn_id, type: string, required: true, references: ConversationTurn }
      - { name: doc_year, type: integer, required: true }
      - { name: page, type: integer, required: true, min: 1 }
      - { name: target_row, type: string, required: false }

  - name: ApiError
    description: The one error envelope every endpoint returns.
    attributes:
      - { name: code, type: string, required: true }
      - { name: message, type: string, required: true }
      - { name: detail, type: string, required: false }

relationships:
  - { from: CalculationResult, to: TaxBucket, cardinality: one-to-many, direction: CalculationResult -> TaxBucket }
  - { from: YoYDiff, to: BracketDelta, cardinality: one-to-many, direction: YoYDiff -> BracketDelta }
  - { from: DocumentChunk, to: EmbeddingRecord, cardinality: one-to-many, direction: DocumentChunk -> EmbeddingRecord }
  - { from: ConversationTurn, to: ToolCall, cardinality: one-to-many, direction: ConversationTurn -> ToolCall }
  - { from: ConversationTurn, to: Citation, cardinality: one-to-many, direction: ConversationTurn -> Citation }
```

## Summary

Nine entities across U2's components: computation outputs (`CalculationResult`, `TaxBucket`, `YoYDiff`, `BracketDelta`), retrieval (`DocumentChunk`, `EmbeddingRecord`), conversation (`ConversationTurn`, `ToolCall`, `Citation`), and the error envelope (`ApiError`). Field names follow Contract 2's DTOs (`deduction`, `page`, `brackets`). `TaxBracket`/`SlabSet` are U1's and are read, never re-owned here.

## Assumptions & Open Questions

- The six design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
