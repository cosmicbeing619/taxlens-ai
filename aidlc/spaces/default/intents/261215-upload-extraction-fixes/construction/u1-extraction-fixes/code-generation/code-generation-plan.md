# Code Generation Plan — u1-extraction-fixes

## Summary

- Builds: verify and complete the U1 extraction fixes — reliable model-reply handling, correct tax-year/deduction reading, split-table merging, deterministic bound filling, plus shared deduction ordering and its prompt-level regressions
- Touches: u1_extraction/parser.py, u1_extraction/extractor.py, tests/test_parser.py, tests/test_extractor.py
- Tests: targeted regressions for FR1.3–FR2.5 in the existing pytest suite, full U1 suite green, 80% coverage floor checked at Build and Test

## Context

Brownfield unit: most of this behaviour was implemented in earlier sessions and is present in the tree (`table_status` mapping, `_status_blocks`, `_deduction_lines`, `_fill_internal_bounds`, explicit-year preference, deduction-context gating, empty/length reply messages). This plan verifies each requirement against the code as it stands, completes any gap the verification exposes, and proves it with the targeted tests — implement-then-test per layer, per the affirmed test-after contract. No port signature changes: the epoch guard for FR5.3 is U2 Store-side state, and the extractor keeps persisting through the unchanged persistence port.

## Steps

- [x] Step 1: Verify the existing test runner before any test-first step — run the unit-scoped pytest command from `unit-test-instructions.md` and record the baseline (pass count) for `tests/test_parser.py` and `tests/test_extractor.py`. (Runner readiness for all FRs below.)
- [x] Step 2: Parser layer — tax year and deductions (FR2.1, FR2.2, FR2.3). Verify/complete in `u1_extraction/parser.py`: explicit "taxable years beginning in YYYY" preferred over passing Rev. Proc. references (`_explicit_year`, `detect_tax_year`); deduction rows require page/table standard-deduction context (`_DEDUCTION_CONTEXT_RE`); IRS statutory phrasings recognised in `_STATUS_PATTERNS`; each `DeductionSource` carries its page tax year (`tax_year` field). Then run its tests: `test_detect_tax_year_prefers_an_explicit_statement`, `test_deduction_rows_need_standard_deduction_context`, `test_irs_statutory_phrasings_are_recognised`, `test_deduction_sources_carry_the_page_year`, `test_deduction_prefers_the_documents_year_section`. Data-model elements named: `ParseResult.deductions`, `DeductionSource.tax_year`.
- [x] Step 3: Parser layer — split rate-table status mapping (FR2.4, parser side). Verify/complete `map_tables_to_statuses` and the `ParseResult.table_status` field in `u1_extraction/parser.py`: fragments inherit the status of their `TABLE n` heading across page breaks; tables naming no filing status map to none; document order is preserved. Then run its tests: `test_split_rate_tables_inherit_their_status_across_pages` in `tests/test_parser.py` and `test_prompt_merges_a_status_split_across_pages` in `tests/test_extractor.py` (prompt half in Step 4). Data-model elements named: `ParseResult.table_status`.
- [x] Step 4: Extractor layer — labelled prompt blocks and deduction lines (FR2.4, extractor side). Verify/complete `_status_blocks` and `_deduction_lines` in `u1_extraction/extractor.py`: one merged block per filing status carrying the document tax year, the document's own deductions for that year, non-status tables excluded, and the copy-from-the-document instruction. Then run its tests: `test_prompt_merges_a_status_split_across_pages`, `test_prompt_carries_tables_and_schema_only`.
- [x] Step 5: Extractor layer — model reply handling (FR1.3, FR1.4). Verify/complete `_reply_content`, `_finish_reason`, and `_parse_reply` in `u1_extraction/extractor.py`: empty replies and `finish_reason: length` refuse with actionable messages naming the empty reply or output budget; one schema repair and one invariant repair, then refusal. Then run its tests: `test_budget_exhausted_empty_reply_names_the_output_budget`, `test_empty_reply_without_a_finish_reason_is_reported_as_empty`, plus the existing repair-retry tests in `tests/test_extractor.py`.
- [x] Step 6: Extractor layer — deterministic bound filling (FR2.5). Verify/complete `_fill_internal_bounds` in `u1_extraction/extractor.py`: a null internal `max_income` takes the next bracket's `min_income`, a warning is recorded, confidence becomes `partial`, and the final bracket stays unbounded. Then run its tests: `test_missing_internal_bounds_are_filled_from_the_next_bracket`, `test_bounded_final_bracket_is_normalized_with_warning`.
- [x] Step 7: Integration check within U1 — run the parse-then-extract integration suite (`tests/test_integration.py`) with fakes over transcribed grids, confirming the parser-to-extractor hand-off (single parse, `ParseResult` as data) end to end. Any live-model verification against the bundled IRS PDFs is recorded for Build and Test, not run as a unit test here.
- [x] Step 8: Quality gates for this unit — Ruff, Black, and mypy over `u1_extraction` and `tests` clean; then the coverage-floor command from `unit-test-instructions.md` in its own step (its threshold exit must not mask later steps).
- [x] Step 9: Documentation and traceability — `code-summary.md` and `traceability.json` for this unit, listing every source file this unit created, modified, or verified-complete, with deviations from this plan named.

## Revision Steps (after stage-gate review)

- [x] Step 10: Shared deduction-source ordering (review R-01, Major). In `u1_extraction/extractor.py`, make `_deduction_lines` and `SlabExtractor._deduction_for` use one ordering: document-year sources first, then year-less sources, explicit other-year sources excluded, falling back to the model amount when no source qualifies — so the prompt lines and the persisted deduction can never disagree or persist a superseded prior-year amount. Then run regressions asserting both the prompt lines and the persisted deduction when an other-year source precedes a year-less or document-year source.
- [x] Step 11: Excess-headings regression (review R-03, Minor). Add a parser test with more `TABLE n` headings than tables on a page asserting which status the next page's table inherits (last heading carries forward), in `tests/test_parser.py`.
- [x] Step 12: Obsolete sample test verification (review R-02, Major). Confirm `test_bundled_sample_pdfs_are_present` is absent (removed by U2 with the sample path) and the full U1 suite is green; no sample assets are restored.

- [x] Step 13: Second-revision verification. Re-run the full U1 suite (`tests/`) and confirm green with no code change expected; this unit's review findings R-01–R-03 are already resolved (Steps 10–12) and this step exists only because the stage replay revisits every unit.

- [x] Step 14: Third-revision verification. Re-run the full U1 suite (`tests/`) and confirm green with no code change expected; no open findings remain for this unit and this step exists only because the stage replay revisits every unit.

- [x] Step 15: Fourth-revision verification. Re-run the full U1 suite (`tests/`) and confirm green with no code change expected; no open findings remain for this unit.

## Out of Scope for This Unit

- Configuration defaults and wires (FR1.1, FR1.2) — U2.
- Epoch enforcement and persistence refusal handling — U2 Store/API side; U1's port and extractor signatures do not change.
- Live-model runs against Ollama — Build and Test verification, not unit tests.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.",
  "scope": "bugfix",
  "test_strategy": "minimal",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "Tests are a first-class deliverable in every Bolt.\n\n- **Methodology**: test-after\n- **Methodology evidence**: Affirmed by the human at the affirmation gate (Q3), after the quality specialist objected that methodology must be an explicit choice rather than inherited from the org default.\n- **Ordering**: Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.\n- **Coverage floor**: 80% line + branch coverage, enforced locally before pushing to `main`.\n- **Test runners**: pytest for Python, Vitest for TypeScript.\n- **Retrieval-quality eval**: the 15-query golden Q&A/math eval suite must pass whenever retrieval or extraction changes.\n- **Latency budgets**: under 15 s for PDF ingestion and under 100 ms for the deterministic tax calculation.\n\nThe active Test Strategy still applies in every scope and determines test\nvolume and types; the floors above are additive and are never weakened to make\na step pass."
    }
  ],
  "obligations": {
    "strategy": "minimal",
    "strategy_volume": [
      "One verifiable test per requirement at the narrowest effective level.",
      "At least one happy-path unit test per component.",
      "Unit tests are the default; a bugfix/security scope floor may require an integration or E2E regression when that is the narrowest level that reproduces the defect."
    ],
    "scope_floor": [
      "Include a targeted regression for the bug or vulnerability.",
      "Keep the existing test suite green."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:e3417b9b09555c8788c1fdd17eaf2beafd8037d4f6c5441ec24f5988cb709569",
  "contract_sha256": "sha256:adf8881922b0462474a8d2ca3ba78da511858366449167a189251b40f8e26202"
}
```
