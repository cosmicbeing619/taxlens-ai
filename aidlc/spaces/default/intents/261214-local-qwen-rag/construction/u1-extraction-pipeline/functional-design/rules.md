# Business Rules - u1-extraction-pipeline

## Rules (source of truth)

```yaml
rules:
  - id: BR1.1
    statement: A table is a slab-table candidate only when its header names a rate/percent column and an income/bracket column, and at least one row holds a percent value plus a dollar range.
    category: validation
    applies_to: ParsedTable
    trigger: After deterministic table extraction from a page
    logic: IF header has (rate|percent) AND (income|bracket|threshold) AND any row parses a percent with a dollar range THEN mark is_slab_candidate = true ELSE false
    violation_behaviour: The table is not a candidate; it is not sent to the model (no refusal - other tables may be).
    source: FR1.2

  - id: BR1.2
    statement: Numeric cells are normalized deterministically before the model sees them.
    category: calculation
    applies_to: ParsedTable rows
    trigger: Candidate table normalization
    logic: >
      Strip "$" and ","; parse "N%" to float N; "over X but not over Y" becomes min X, max Y;
      "Not over X" becomes min 0, max X; an empty max becomes unbounded.
      IF a cell cannot be parsed THEN the row is dropped and one warning is recorded.
    violation_behaviour: Dropped rows are counted in warnings (which makes confidence partial, BR1.6).
    source: FR1.2

  - id: BR1.3
    statement: Only slab-candidate pages are sent to the model, at most four; extra candidates are dropped with a warning.
    category: constraint
    applies_to: Extraction request
    trigger: Candidate selection
    logic: IF candidate page count > 4 THEN keep the first 4 candidate pages and append a warning naming the dropped pages; ELSE send every candidate table.
    violation_behaviour: No refusal - the extraction proceeds on a bounded context and is marked partial.
    source: FR1.2

  - id: BR1.4
    statement: Every extracted slab set passes invariants before use - contiguous brackets starting at 0, ascending rates, an unbounded final bracket, non-negative deduction - and a failure refuses extraction naming the violated rule.
    category: validation
    applies_to: SlabSet, TaxBracket
    trigger: After schema-valid extraction, before persistence
    logic: >
      IF bracket[0].min_income != 0 OR any bracket[i].min_income != bracket[i-1].max_income
      OR rates not strictly ascending OR last max_income is not null OR deduction < 0
      THEN raise ExtractionRefused(reason_code=invariant_violation, rule=<name of the first violated rule>)
    violation_behaviour: Extraction refused; nothing persisted.
    source: FR2.2

  - id: BR1.5
    statement: A missing filing status or rate refuses extraction; no incomplete slab set is repaired or persisted.
    category: validation
    applies_to: ExtractionResult
    trigger: Post-extraction completeness check
    logic: IF filing_status absent OR any rate absent THEN raise ExtractionRefused(reason_code=invariant_violation, rule=<the missing field>) ELSE continue to BR1.4
    violation_behaviour: Refusal with the rule named.
    source: FR2.2

  - id: BR1.6
    statement: Confidence is partial when any warning was recorded, a detected filing status yielded no slab set, or candidate rows were dropped; full otherwise.
    category: calculation
    applies_to: ExtractionResult
    trigger: End of extraction
    logic: >
      expected_statuses = union of detected_status_headings over candidate tables;
      extracted_statuses = filing_status values in slab_sets.
      IF warnings not empty OR (expected_statuses - extracted_statuses) not empty OR dropped_rows > 0
      THEN confidence = partial ELSE full
    violation_behaviour: n/a (a report, not a gate).
    source: FR1.6

  - id: BR1.7
    statement: Refusals use exactly five codes and always carry a human message.
    category: policy
    applies_to: ExtractionRefused
    trigger: Any refusal path
    logic: >
      IF PDF unreadable/corrupt THEN corrupt_pdf
      ELSE IF encrypted THEN encrypted_pdf
      ELSE IF no tables at all OR no slab-candidate table THEN no_tables
      ELSE IF no year found in tables or metadata THEN unknown_year
      ELSE IF invariant failed THEN invariant_violation
    violation_behaviour: The message names what failed and the next action.
    source: FR1.5

  - id: BR1.8
    statement: Every extracted slab set keeps provenance end to end - document, tax year, page and source table per bracket.
    category: constraint
    applies_to: SlabSet, TaxBracket
    trigger: Persistence
    logic: Every TaxBracket carries source_page and source_table_id; every SlabSet carries document_id and tax_year; persistence refuses a record missing any of them.
    violation_behaviour: PersistenceError (provenance incomplete).
    source: FR1.3

  - id: BR1.9
    statement: Bundled sample documents (IRS Rev. Proc. 2024-40 and 2025-32) ship as U1 assets and are ingested through the same parse-and-extract pipeline as uploads; the one-click trigger belongs to the UI and API.
    category: policy
    applies_to: TaxDocument
    trigger: Sample load
    logic: IF the request carries sample=true THEN the API resolves the bundled PDF path from U1's assets and feeds it to W1 exactly like an upload.
    violation_behaviour: Missing asset file surfaces as corrupt_pdf with the path in the message.
    source: FR1.4

  - id: BR1.10
    statement: The extraction request carries only the normalized candidate tables plus the SlabSet JSON schema, and the reply must validate against that schema.
    category: constraint
    applies_to: Extraction request/reply
    trigger: Model call
    logic: >
      request = normalized Markdown tables only (no page text, no document metadata);
      response_format = JSON schema for SlabSet;
      IF reply fails schema validation THEN one repair retry quoting the validation error;
      IF the retry also fails THEN raise ExtractionRefused(reason_code=invariant_violation, rule=schema).
    violation_behaviour: Refusal after one repair retry.
    source: FR2.1

  - id: BR1.11
    statement: Slab sets persist transactionally and survive restart; a replacement for the same year and status is one transaction (old removed, new written) or nothing changes.
    category: constraint
    applies_to: SlabSet, TaxBracket
    trigger: Persistence
    logic: IF a slab set exists for (tax_year, filing_status) THEN replace it in the same transaction as the insert; on failure roll back and raise PersistenceError.
    violation_behaviour: PersistenceError; the previous set remains.
    source: FR2.3
```

## Rules Summary

| ID | Rule | Category | Source |
|---|---|---|---|
| BR1.1 | Slab-candidate recognition | validation | FR1.2 |
| BR1.2 | Deterministic numeric normalization (unparseable rows dropped + warned) | calculation | FR1.2 |
| BR1.3 | Candidate page cap 4 (drop + warn, no refusal) | constraint | FR1.2 |
| BR1.4 | Slab invariants refuse with the rule named | validation | FR2.2 |
| BR1.5 | Missing status/rate refuses; no repair | validation | FR2.2 |
| BR1.6 | Confidence full/partial (warnings, missing detected status, dropped rows) | calculation | FR1.6 |
| BR1.7 | Five refusal codes with messages (no_tables covers zero candidates) | policy | FR1.5 |
| BR1.8 | Provenance end to end incl. source table | constraint | FR1.3 |
| BR1.9 | Sample documents use the same pipeline | policy | FR1.4 |
| BR1.10 | Extraction request/reply contract with one repair retry | constraint | FR2.1 |
| BR1.11 | Transactional persistence and replacement | constraint | FR2.3 |

## Assumptions & Open Questions

- The upload size/page/document caps are enforced by the API layer (U2), not by a U1 rule.
- The six design questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
