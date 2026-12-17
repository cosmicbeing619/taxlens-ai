# Functional Design Questions - u1-extraction-pipeline

## Q1. [architect] How are tax tables recognized and isolated in a Rev. Proc. PDF?
Context: A Revenue Procedure contains many tables (inflation adjustment factors, brackets per filing status, phase-out amounts). Only some are slab tables.

A. Heuristic: a table is a slab candidate when its header row names a rate/percent column and an income/bracket column, and its rows contain a percent value plus dollar ranges; every candidate is extracted and the user sees which was used
B. Only tables on pages matched by a filename/section hint; everything else ignored
C. Extract every table and hand all of them to Qwen; let the model decide
D. Not yet defined
X. Other (please specify)

[Answer]: Do not require the header row itself to contain the word "rate" or "percent" (IRS Rev. Proc. headers use "If Taxable Income Is:" and "The Tax Is:"). Match slab-candidate tables by cell patterns (percentage values + "Over $X" / "Not over $X" dollar ranges), AND also extract Standard Deduction candidate tables/sections (dollar amounts paired with filing status names like Single / Married Filing Jointly) so standard_deduction is populated alongside brackets.

## Q2. [architect] How are numeric cells normalized before the model sees them?
Context: Source cells look like "$12,000", "22%", "over $51,000 but not over $115,000", "Not over $11,925", or empty.

A. Deterministic normalization in the pre-parser: strip $ and commas, parse percent to a float, split "over X but not over Y" into min/max, and map "Not over X" to min 0 / max X; raw text kept beside the normalized value
B. Pass raw text to Qwen and let it normalize during schema extraction
C. Normalize only currency; leave ranges to the model
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [architect] Which pages are sent to Qwen for extraction?
Context: Context is compact by design (2-4 Markdown table pages).

A. Only the pages that contain slab-candidate tables (after Q1), up to a hard cap of 4 pages; more candidates than that refuses with a message
B. The first 4 pages of the document
C. The whole document, chunked
D. Not yet defined
X. Other (please specify)

[Answer]: Raise the candidate page cap to 6 pages (and if more match, prioritize pages matching individual filing statuses + Standard Deduction rather than hard-refusing).

## Q4. [architect] What does invariant checking do with missing data?
Context: A table may lack a filing status, a final open-ended bracket, or a rate.

A. Missing filing status or rate refuses (invariant_violation with the rule named); a missing final bracket is repaired by setting max_income null on the last row and flagged as a warning; all findings go into warnings
B. Any missing field refuses
C. Missing fields are filled with defaults silently
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q5. [architect] What exactly makes an extraction partial (the confidence flag)?
Context: `confidence: full | partial` drives the amber badge in the UI.

A. partial when any of: a warning was recorded, a filing status expected in the document is absent, or some candidate rows were dropped as unparseable; full otherwise
B. partial only when Qwen's reply failed schema validation once and was retried
C. There is no partial; either it extracts or refuses
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q6. [architect] What is the refusal taxonomy for U1?
Context: Contract 1 declares ExtractionRefused with reason_code corrupt_pdf | encrypted_pdf | no_tables | unknown_year | invariant_violation.

A. Exactly those five codes; unknown_year triggers when no table carries a recognizable tax year and the document metadata has none either
B. Add codes for oversized input and model failure (model failure is ModelUnavailable, not a refusal)
C. Only two: no_tables and invariant_violation
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
