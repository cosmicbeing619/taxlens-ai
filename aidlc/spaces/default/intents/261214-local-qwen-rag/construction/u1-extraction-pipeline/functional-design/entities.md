# Entities - u1-extraction-pipeline

Upstream inputs: `unit-of-work` (U1's definition), `requirements` (FR1-FR7, NFR1-NFR7), `components` (the U1 component catalogue entries).

## Entity Model (source of truth)

```yaml
entities:
  - name: TaxDocument
    description: An ingested tax PDF and its provenance.
    attributes:
      - { name: document_id, type: string, required: true, unique: true }
      - { name: filename, type: string, required: true }
      - { name: tax_year, type: integer, required: true, min: 1900, max: 2100 }
      - { name: page_count, type: integer, required: true, min: 1, max: 50 }
      - { name: table_count, type: integer, required: true, min: 0 }
      - { name: uploaded_at, type: datetime, required: true }
    constraints:
      - Size and count caps (10 MB, 50 pages, 4 documents) are enforced by the API layer before a document reaches this pipeline.
    relationships: []

  - name: ParsedTable
    description: A table extracted deterministically from one page, as clean Markdown.
    attributes:
      - { name: table_id, type: string, required: true, unique: true }
      - { name: document_id, type: string, required: true }
      - { name: page_number, type: integer, required: true, min: 1 }
      - { name: table_index, type: integer, required: true, min: 0 }
      - { name: markdown_text, type: string, required: true }
      - { name: row_count, type: integer, required: true, min: 0 }
      - { name: is_slab_candidate, type: boolean, required: true, default: false }
      - { name: detected_status_headings, type: list, required: true, default: [] }
    constraints:
      - A table is a slab candidate only when its header names a rate/percent column and an income/bracket column, and at least one row holds a percent value plus a dollar range.
      - detected_status_headings holds the filing-status names (Single, Married filing jointly, Married filing separately, Head of household) recognized in the page's headings.
    relationships:
      - { target: TaxDocument, cardinality: many-to-one, direction: ParsedTable -> TaxDocument }

  - name: SlabSet
    description: The normalized tax slabs for one filing status of one tax year.
    attributes:
      - { name: slab_set_id, type: string, required: true, unique: true }
      - { name: tax_year, type: integer, required: true }
      - { name: filing_status, type: enum, required: true, allowed_values: [single, married_joint, married_separate, head_of_household] }
      - { name: currency, type: string, required: true, default: USD }
      - { name: document_id, type: string, required: true }
      - { name: standard_deduction, type: decimal, required: true, min: 0 }
      - { name: deduction_source_page, type: integer, required: true, min: 1 }
    constraints:
      - Unique on (tax_year, filing_status): a newer extraction for the same year and status replaces the older one, so the single-set lookup get_slabs(tax_year, filing_status) is unambiguous.
    relationships:
      - { target: TaxDocument, cardinality: many-to-one, direction: SlabSet -> TaxDocument }

  - name: TaxBracket
    description: One ordered tax bracket inside a slab set.
    attributes:
      - { name: bracket_id, type: string, required: true, unique: true }
      - { name: rate_pct, type: decimal, required: true, min: 0, max: 100 }
      - { name: min_income, type: decimal, required: true, min: 0 }
      - { name: max_income, type: decimal, required: false, default: null }
      - { name: source_page, type: integer, required: true, min: 1 }
      - { name: source_table_id, type: string, required: true }
    constraints:
      - max_income, when present, is strictly greater than min_income.
      - The first bracket starts at 0 and the last has no max_income.
    relationships:
      - { target: SlabSet, cardinality: many-to-one, direction: TaxBracket -> SlabSet }

  - name: ExtractionResult
    description: The successful return of one extraction (Contract 1's shared type).
    attributes:
      - { name: result_id, type: string, required: true, unique: true }
      - { name: document_id, type: string, required: true }
      - { name: slab_sets, type: list, required: true }
      - { name: confidence, type: enum, required: true, allowed_values: [full, partial] }
      - { name: warnings, type: list, required: true, default: [] }
    constraints:
      - Refusals are NOT a field here: they surface as the typed ExtractionRefused error.
    relationships:
      - { target: TaxDocument, cardinality: many-to-one, direction: ExtractionResult -> TaxDocument }
```

## Refusal (typed error, not an entity)

`ExtractionRefused` is raised, not stored: it carries `reason_code` (corrupt_pdf | encrypted_pdf | no_tables | unknown_year | invariant_violation), an optional `rule`, and a human `message`. `ModelUnavailable` (unreachable | missing_model | timeout) and `PersistenceError` are the other typed errors from Contract 1.

## Summary and Upstream Mapping

- `TaxDocument` - the ingested PDF (owner: PdfPreParser).
- `ParsedTable` - a working entity of the parser, not persisted beyond the run.
- `SlabSet` - upstream `TaxYear` under its canonical contract name: same concept, one slab set per year + filing status.
- `StandardDeduction` from the Domain Design catalogue is folded into `SlabSet.standard_deduction` plus `deduction_source_page` (a deduction is one value per slab set).
- `TaxBracket` - one bracket of a slab set.
- `ExtractionResult` - the shared return type (owner: SlabExtractor), matching Contract 1 exactly.

## Assumptions & Open Questions

- Entity naming against upstream: `TaxYear` (Domain Design) = `SlabSet` (Contract 1). Recorded above; no further open item.
- Refusal representation is settled: a typed raised error, never an entity field.
