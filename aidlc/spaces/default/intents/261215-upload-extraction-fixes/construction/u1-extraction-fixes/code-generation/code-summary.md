# Code Summary — u1-extraction-fixes

## Files Created

- None. (Record artifacts for this stage — this summary, `traceability.json`, and `source-manifest.json` — are written by the conductor in Step 5.)

## Files Modified

- `u1_extraction/parser.py`
  - `map_tables_to_statuses`: a `TABLE n` heading on a table-less page now carries forward to the next page's table instead of being dropped; excess headings on a page end on the last heading.
  - `PdfPreParser.parse`: tax-year detection now receives all pages' text, not only kept candidate pages, so an explicit governing-year statement on a prose page is not missed.
- `u1_extraction/extractor.py`
  - `_status_blocks`: one merged block per filing status (first-appearance order), instead of only merging consecutive fragments when a status reappears.
  - `_deduction_lines`: document-year deduction sources win over year-less ones, consistent with `_deduction_for`; explicit other-year sections remain excluded.
  - `_parse_reply`: a non-empty reply truncated with `finish_reason: length` now refuses naming the output budget instead of a bare JSON parse error.
- `tests/test_parser.py` — added `test_rate_table_heading_on_a_tableless_page_applies_to_the_next_table`.
- `tests/test_extractor.py` — added `test_prompt_merges_one_block_per_status_when_a_status_reappears` and `test_truncated_reply_names_the_output_budget`.
- `construction/u1-extraction-fixes/code-generation/code-generation-plan.md` — plan steps ticked as completed (record artifact, not application source).

Verified already-present with no change needed: explicit-year preference, deduction-context gating, IRS statutory phrasings, `DeductionSource.tax_year`, `_fill_internal_bounds`, `_reply_content`/`_finish_reason`, and the one-repair-per-kind behaviour.

## Key Implementation Decisions

- Gap completions were made only where verification against FR2.1–FR2.5 / FR1.3 exposed them, each with a targeted regression: heading carry-forward plus document-wide year detection (Steps 2–3), one-block-per-status grouping and year-preferring deduction lines (Step 4), and budget-naming refusal for truncated `length` replies (Step 5).
- No port or signature changes in U1: the FR5.3 epoch guard is U2 Store-side state (ADR-001), and the extractor keeps persisting through the unchanged persistence port.

## Test Coverage Summary

- Targeted regressions run per layer during the build: parser year/deduction tests 5 passed; split-table tests passed including the new heading carry-forward test; prompt-block tests 4 passed; reply-handling tests 6 passed including the new truncated-reply test; bound-filling tests 2 passed; integration suite 7 passed.
- Quality gates: Ruff clean, Black clean, mypy clean over its configured scope (`u1_extraction`, `u2_api` — 16 files), coverage 93.36% (80% floor reached).
- Final unit-scoped run: 60 collected, 59 passed, 1 failed — the pre-existing `test_bundled_sample_pdfs_are_present`, failing because the bundled sample PDFs are absent from `u1_extraction/assets/` (the user removed them; recorded assumption in Requirements). The coverage command's non-zero exit is solely that test; the threshold itself passed.

## Tests Written but Not Executed in This Stage

- None of the added tests: all three were executed and pass.
- Live-model verification against real IRS PDFs was not run in this unit's tests (by design — no live model in the U1 suite); it is recorded for Build and Test.

## Deviations from the Plan

1. Step 9 (documentation/traceability) was left to the conductor per the dispatch brief: the developer did not write `code-summary.md`, `traceability.json`, or `source-manifest.json`, and did not tick Step 9. The conductor completes Step 9 with this file.
2. Pre-existing failing test `test_bundled_sample_pdfs_are_present` (baseline and final): the sample PDFs are absent because the user removed them. They were not restored (`make samples` is a manual, person-owned restore outside this plan), and the test's premise is superseded by FR4.3 (no sample path). The test must be removed or revised when the sample path comes out in U2; until then it is the one known-red test in the U1 suite, unrelated to this unit's changes.
3. Mypy scope: forcing mypy over `tests` yields 13 pre-existing errors on unrelated lines; `pyproject.toml` scopes mypy to `u1_extraction`/`u2_api`, and that configured scope is clean. Not changed (out of scope for this unit; no target was lowered — the configured scope is the project's own).

## Revision After Stage-Gate Review (Steps 10–12)

- `u1_extraction/extractor.py` — one shared `_ordered_deduction_sources` ordering used by both `_deduction_lines` and `_deduction_for`: document-year sources first, then year-less, explicit other-year sources excluded, falling back to the model amount (with qualifying-source provenance) when none qualify. Prompt lines and persisted deductions can no longer disagree or persist a superseded prior-year amount.
- `tests/test_extractor.py` — three regressions asserting both prompt lines (captured from the model call) and the persisted deduction: other-year before year-less, other-year before document-year, and other-year-only falling back to the model amount.
- `tests/test_parser.py` — excess-headings regression: two `TABLE n` headings on a one-table page map that table to the first heading and carry the last heading to the next page's table. `parser.py` needed no change.
- Obsolete sample test verified absent suite-wide (removed by U2); no sample assets restored. Full U1 suite green: 87 passed. Ruff/Black/mypy (configured scope) clean.
- Deviation noted: in the other-year-only fallback, deduction provenance falls to the first candidate table's page rather than the excluded prior-year page; the persisted amount is the model's either way.
- Second revision pass (Step 13): verification only — full U1 suite re-run green (87 passed), no source change.
- Third revision pass (Step 14): verification only — full U1 suite re-run green (87 passed), no source change.
- Fourth revision pass (Step 15): verification only — full U1 suite re-run green (87 passed), no source change.
