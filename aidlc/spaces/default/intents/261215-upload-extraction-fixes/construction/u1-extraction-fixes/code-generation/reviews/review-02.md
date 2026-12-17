## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T22:44:52Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | u1_extraction/extractor.py > _deduction_lines and SlabExtractor._deduction_for | _deduction_lines now prefers document-year sources, then year-less sources, and excludes explicit other-year sources, but _deduction_for only restricts to the document year when such a source exists; otherwise it takes the first matching source for the status, including an explicit other-year source that precedes a year-less one, and overrides the model amount with it. The prompt and the persisted deduction can therefore disagree, and a superseded prior-year amount can be persisted. No prompt-level regression covers the new _deduction_lines ordering; the existing document-year preference test uses a fake reply that ignores the prompt and passes through the already-correct _deduction_for path. | Use one shared source ordering in both paths (document-year first, then year-less, explicit other-year excluded, with fallback to the model amount when no source qualifies), and add regressions asserting both prompt lines and persisted deduction when an other-year source precedes a year-less or document-year source. | Resolved (reviewer) |
| R-02 | Major | tests/test_parser.py > test_bundled_sample_pdfs_are_present | The unit-scoped test command exits red: this test fails because rev-proc-2024-40.pdf and rev-proc-2025-32.pdf are absent from u1_extraction/assets. The code summary records it as pre-existing and deferred to the U2 sample-path removal, but the test and SAMPLE_DOCUMENTS live in U1 files, and the requirements record the samples as intentionally absent with no sample path, so approving this unit leaves its own named command red with no clear owner for the cleanup. | Remove or revise this obsolete presence test in this unit, or explicitly name the unit and timing that will remove it before the full-suite gate, rather than approving the unit command red by default. | Resolved (reviewer) |
| R-03 | Minor | u1_extraction/parser.py > map_tables_to_statuses | The claimed excess-headings behaviour (extra TABLE headings on a page end on the last heading, carried to the next page) has no regression; the new heading test covers only a single heading on a table-less page. | Add a case with more headings than tables on a page asserting which status the next page's table inherits. | Resolved (reviewer) |

> R-01 Reviewer note: `u1_extraction/extractor.py` now has one shared `_ordered_deduction_sources` used by both `_deduction_lines` and `SlabExtractor._deduction_for`: document-year sources first, then year-less, explicit other-year sources excluded, with fallback to the model amount when no source qualifies. Three regressions in `tests/test_extractor.py` assert both the captured prompt lines and the persisted deduction: other-year before year-less, other-year before document-year, and other-year-only falling back to the model amount.

> R-02 Reviewer note: `test_bundled_sample_pdfs_are_present` is absent from `tests/test_parser.py`, and the unit-scoped command named in this review now passes in full with no sample assets restored, so this unit no longer approves with its own command red.

> R-03 Reviewer note: `tests/test_parser.py` now covers the excess-headings case in `test_excess_table_headings_carry_the_last_heading_to_the_next_page`: two headings and one table on page 1 map that table to the first heading, and the last heading carries forward so the next page table inherits the second heading status.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `.venv/bin/pytest tests/test_parser.py tests/test_extractor.py -q` | PASS: dot line through to [100%] with no failures or errors reported | Confirms the R-01 and R-03 regressions pass and that the obsolete sample-presence test no longer leaves the unit command red (R-02). |

### Summary

All three open prior findings are fixed in the revised code and tests, and the unit-scoped test command is green. The other-year-only fallback keeps the model amount as required; its disclosed provenance-page note in the code summary does not change the persisted amount.
