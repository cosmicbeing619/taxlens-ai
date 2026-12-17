# Code Generation Plan - u1-extraction-pipeline

Stories: US1.1, US2.1 | Kind: library | Directory: `u1-extraction-pipeline` (code at workspace root under `u1_extraction/`)

## Story to Step Traceability

| Story | Steps |
|---|---|
| US1.1 (ingestion, pre-parse, provenance, refusals, partial flag) | 3, 5, 7, 8 |
| US2.1 (Qwen schema extraction, invariants, persistence) | 3, 5, 9, 10, 11 |

## Steps

- [x] 1. Project skeleton and production configuration: `u1_extraction/__init__.py`, `pyproject.toml` (project metadata, `[tool.ruff]`, `[tool.black]`, `[tool.mypy]`, `[tool.pytest.ini_options]`, `[tool.coverage.*]`), `requirements.txt` (pinned with hashes), `Makefile` with the `check` target (ruff, black --check, mypy, pytest with coverage).
- [x] 2. Bootstrap the test runner: `tests/` package, `tests/conftest.py` with fixtures (fake model client, in-memory persistence port, sample Markdown tables). Recorded command in `unit-test-instructions.md`.
- [x] 3. Data model and errors (source: Contract 1, `entities.md`): `u1_extraction/models.py` - `FilingStatus` enum (`single`, `married_joint`, `married_separate`, `head_of_household`); `TaxDocument` (`document_id`, `filename`, `tax_year`, `page_count`, `table_count`, `uploaded_at`); `TaxBracket` (`bracket_id`, `rate_pct`, `min_income`, `max_income` nullable, `source_page`, `source_table_id`); `SlabSet` (`slab_set_id`, `tax_year`, `filing_status`, `currency`, `document_id`, `standard_deduction`, `deduction_source_page`, `brackets`); `ExtractionResult` (`result_id`, `document_id`, `slab_sets`, `confidence`, `warnings`). `u1_extraction/errors.py` - `ExtractionRefused` (`reason_code`, `rule`, `message`), `ModelUnavailable` (`reason_code`, `message`), `PersistenceError` (`message`).
- [x] 4. Data model tests (test-after, `tests/test_models.py`): enum membership, nullable `max_income`, validation of `rate_pct` bounds and `max_income > min_income`, error payloads.
- [x] 5. Ports: `u1_extraction/ports.py` - `PersistencePort` (`save_document`, `save_slab_set`, `get_slabs`, `list_slab_sets`) and `ModelClientPort` (`chat`, `embed`) Protocols with the docstring'd timeout/error contract.
- [x] 6. Ports tests (`tests/test_ports.py`): fake implementations satisfy the Protocols (runtime_checkable), timeout attributes documented.
- [x] 7. Parser (`u1_extraction/parser.py`, BR1.1-BR1.3, BR1.7, BR1.9): pdfplumber page loop, Markdown table conversion, slab-candidate detection by cell patterns (percent + `Over $X` / `Not over $X` dollar ranges - header wording not required), standard-deduction section detection (dollar amount + filing-status names), status-heading detection, numeric normalization (strip `$`/`,`, percent to float, range split, "Not over X" -> 0..X), unparseable rows dropped with a warning, candidate page cap 6 with filing-status and deduction pages prioritized, tax-year detection, refusal mapping (`corrupt_pdf`, `encrypted_pdf`, `no_tables`, `unknown_year`), sample-asset path resolution.
- [x] 8. Parser tests (`tests/test_parser.py`): fixtures from the sample document pages (Markdown), cases: no tables, no candidates, encrypted, corrupt, unknown year, >6 candidate pages, unparseable rows, status headings.
- [x] 9. Extractor (`u1_extraction/extractor.py`, BR1.4-B1.6, BR1.10, BR1.11): prompt builder (tables + SlabSet JSON schema only), one model call with `response_format`, Pydantic validation, one repair retry quoting the validation error, invariants (contiguous from 0, ascending rates, unbounded final bracket, non-negative deduction) refusing with the rule named, completeness refusal, confidence computation, persistence through the port (transactional replace), `ExtractionResult` assembly.
- [x] 10. Extractor tests (`tests/test_extractor.py`): happy path, invariant violation names the rule, bounded final bracket refuses, schema-invalid reply -> one retry -> refusal, partial confidence cases, persistence error propagation.
- [x] 11. Integration tests (`tests/test_integration.py`): end-to-end over a sample Markdown page set with the fake model and in-memory port - US1.1 and US2.1 acceptance flows, including the replacement of an older slab set.
- [x] 12. Test configuration and coverage: confirmed in `pyproject.toml`; `make check` runs the full contract.
- [x] 13. Documentation and traceability: module docstrings, `code-summary.md`, `traceability.json` via the sensor command, `source-manifest.json`.

## Assumptions

- Step 3 adds `ExtractionResult.result_id` (a stable id for one extraction outcome); nothing upstream asks for it, but the entity record needs an identifier and Step 9 uses it in logs.
- Step 7 adds `ParsedTable.detected_status_headings` as a working (non-persisted) attribute needed for BR1.6's expected-status comparison.
- Steps 1 and 2 add `pyproject.toml`, `requirements.txt` and `Makefile` - project configuration the work needs; no upstream artifact asks for them.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.",
  "scope": "feature",
  "test_strategy": "standard",
  "project_type": "greenfield",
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
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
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
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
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
  "input_sha256": "sha256:532e54ba0f92d0678e981521559575f5a96e285e665490b816f0d3046210417c",
  "contract_sha256": "sha256:da533433415a07cbb531d6fd5d8c7c9c7ab4ca159eb0007d0706f169f86853f3"
}
```
