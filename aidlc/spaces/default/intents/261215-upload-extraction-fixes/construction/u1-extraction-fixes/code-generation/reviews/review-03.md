## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T23:05:10Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | u1_extraction/extractor.py > _deduction_lines and SlabExtractor._deduction_for | _deduction_lines now prefers document-year sources, then year-less sources, and excludes explicit other-year sources, but _deduction_for only restricts to the document year when such a source exists; otherwise it takes the first matching source for the status, including an explicit other-year source that precedes a year-less one, and overrides the model amount with it. The prompt and the persisted deduction can therefore disagree, and a superseded prior-year amount can be persisted. No prompt-level regression covers the new _deduction_lines ordering; the existing document-year preference test uses a fake reply that ignores the prompt and passes through the already-correct _deduction_for path. | Use one shared source ordering in both paths (document-year first, then year-less, explicit other-year excluded, with fallback to the model amount when no source qualifies), and add regressions asserting both prompt lines and persisted deduction when an other-year source precedes a year-less or document-year source. | Resolved (reviewer) |
| R-02 | Major | tests/test_parser.py > test_bundled_sample_pdfs_are_present | The unit-scoped test command exits red: this test fails because rev-proc-2024-40.pdf and rev-proc-2025-32.pdf are absent from u1_extraction/assets. The code summary records it as pre-existing and deferred to the U2 sample-path removal, but the test and SAMPLE_DOCUMENTS live in U1 files, and the requirements record the samples as intentionally absent with no sample path, so approving this unit leaves its own named command red with no clear owner for the cleanup. | Remove or revise this obsolete presence test in this unit, or explicitly name the unit and timing that will remove it before the full-suite gate, rather than approving the unit command red by default. | Resolved (reviewer) |
| R-03 | Minor | u1_extraction/parser.py > map_tables_to_statuses | The claimed excess-headings behaviour (extra TABLE headings on a page end on the last heading, carried to the next page) has no regression; the new heading test covers only a single heading on a table-less page. | Add a case with more headings than tables on a page asserting which status the next page's table inherits. | Resolved (reviewer) |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| .venv/bin/pytest tests/test_parser.py tests/test_extractor.py -q | PASS: every selected test passed to 100 percent with no failures reported | Confirms the parser and extractor regressions at the claimed source paths, including the shared deduction-ordering regressions, the excess-headings carry-forward test, and the truncated-reply budget test. No Construction Verification Command is recorded yet, so the full-suite and coverage figures in the code summary were not independently re-run in this pass. |

### Summary

The claimed fixes verify in source: one shared deduction ordering feeds both the prompt lines and the persisted deduction with explicit other-year sources excluded and a model-amount fallback, excess and tableless-page headings carry the last heading forward in the parser, and empty or budget-truncated replies refuse naming the output budget. The disclosed fallback-provenance deviation in the other-year-only case affects only the attributed source page, not the persisted amount, and needs no change before approval.
