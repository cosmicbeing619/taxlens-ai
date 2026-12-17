# Functional Specification - u1-extraction-pipeline

Stories this Unit implements: US1.1, US2.1.

## Workflows

### W1 - Parse (PdfPreParser)

1. Receive a PDF. Size/page/document caps were already enforced by the API layer (U2); anything reaching here is within them.
2. Detect whether the file is readable and not encrypted; if not, raise ExtractionRefused(corrupt_pdf | encrypted_pdf) and stop.
3. For each page, extract tables deterministically (pdfplumber) and convert each to Markdown, recording page number, table index and recognized status headings.
4. If there are no tables at all, raise ExtractionRefused(no_tables) and stop.
5. Classify each table as a slab candidate (BR1.1).
6. If there is no slab candidate, raise ExtractionRefused(no_tables) with the message "no slab tables recognized" and stop - the model is never called with an empty set.
7. Normalize numeric cells of every candidate table (BR1.2).
8. If candidate pages exceed 4, keep the first 4 and record a warning (BR1.3).
9. Detect the tax year from candidate table headers, page text or document metadata; if none, raise ExtractionRefused(unknown_year) and stop.
10. Hand the candidate Markdown tables to W2.

### W2 - Extract (SlabExtractor)

1. Build the prompt: the normalized Markdown tables plus the SlabSet JSON schema - nothing else (BR1.10).
2. Call the model client with the JSON-schema response format (60 s budget, one retry on timeout).
3. Validate the reply against the schema. On failure, send one repair retry quoting the validation error; on a second failure, raise ExtractionRefused(invariant_violation, rule=schema).
4. Apply completeness (BR1.5): a missing filing status or rate refuses.
5. Apply invariants (BR1.4): refuse on the first violated rule, naming it - including a bounded final bracket.
6. Persist each SlabSet with its brackets and deduction transactionally, replacing any existing set for the same year and status (BR1.8, BR1.11).
7. Compute confidence (BR1.6) and return ExtractionResult {document_id, slab_sets, confidence, warnings}.

### W3 - Refuse

1. Pick exactly one code by the BR1.7 order.
2. Produce a message naming what failed and the next action.
3. Persist nothing.

## State Machine - SlabSet

```
[parsed] --schema ok--> [normalized] --invariants ok--> [persisted]  (terminal: ok)
    |                         |
    +----- refused -----------+--> [refused]                        (terminal: refusal)
```

- `parsed` -> `normalized`: the model reply validates against the schema (after at most one repair retry).
- `normalized` -> `persisted`: invariants hold and provenance is complete; a replacement of an older set is one transaction.
- `parsed` -> `refused`: schema invalid after retry, missing status/rate, or invariant violation (a bounded final bracket is a violation, not a repair).

## Derived Entity-Relationship View

```mermaid
erDiagram
    TaxDocument ||--o{ ParsedTable : "is parsed into"
    TaxDocument ||--o{ SlabSet : "yields"
    TaxDocument ||--o{ ExtractionResult : "has"
    SlabSet ||--o{ TaxBracket : "contains"
```

## Derived Rules Summary

See `rules.md` (source of truth): BR1.1 candidate recognition, BR1.2 normalization, BR1.3 page cap with warning, BR1.4 invariants, BR1.5 completeness, BR1.6 confidence, BR1.7 refusal codes, BR1.8 provenance, BR1.9 sample pipeline, BR1.10 request/schema contract, BR1.11 transactional persistence.

## Error Handling and Edge Cases

| Case | Behaviour |
|---|---|
| Empty PDF / zero pages | corrupt_pdf refusal |
| Encrypted PDF | encrypted_pdf refusal |
| Pages with no tables at all | no_tables refusal |
| Tables exist but no slab candidate | no_tables refusal ("no slab tables recognized"); the model is not called |
| More than 4 candidate pages | Keep first 4, warning, confidence partial |
| Unparseable row | Row dropped, warning, confidence partial |
| Model timeout | One retry, then ModelUnavailable(timeout) - not a refusal |
| Model returns invalid JSON | One repair retry quoting the validation error, then ExtractionRefused(invariant_violation, rule=schema) |
| Missing filing status or rate | invariant_violation refusal naming the field |
| Bounded final bracket | invariant_violation refusal naming "final bracket unbounded" |
| Duplicate upload for the same year/status | The new set replaces the old in one transaction |

## Assumptions & Open Questions

- The six design questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
