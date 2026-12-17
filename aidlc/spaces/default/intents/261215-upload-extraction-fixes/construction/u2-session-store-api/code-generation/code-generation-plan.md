# Code Generation Plan — u2-session-store-api

## Summary

- Builds: configuration defaults, empty-start/session wipe, epoch guard, and the two-year FIFO window in the API service and store, plus epoch/wiping atomicity fixes and their branch tests
- Touches: u2_api/config.py, u2_api/store.py, u2_api/main.py, u2_api/model_client.py, u2_api/copilot.py, tests_u2/, tests/test_parser.py (obsolete sample test removal), web/openapi snapshot if the surface changes
- Tests: targeted regressions for FR1.1/FR1.2, FR4.1–FR4.3, FR5.1–FR5.4, FR6.1–FR6.6 in tests_u2, existing suite green, 80% coverage floor checked at Build and Test

## Context

U2 is the service unit (`service`, embedded in the local monolith) and depends on U1's completed contract shapes. Ordering is test-after per layer (affirmed Testing Contract): implement each layer, then write and run that layer's tests. The epoch mechanism is the revised design: Store-held epoch state activated by the ApiLayer, no U1 port changes. This unit also owns the cleanup the U1 review flagged: the obsolete bundled-sample presence test comes out here with the sample path itself.

## Steps

- [x] Step 1: Verify the existing test runner before any test-first step — run the unit-scoped pytest commands from `unit-test-instructions.md` and record the baseline for `tests_u2/test_store.py` and `tests_u2/test_api.py`.
- [x] Step 2: Configuration layer (FR1.1, FR1.2, FR1.3 transport). Verify/complete in `u2_api/config.py` and `u2_api/model_client.py`: shipped defaults are the instruction model (`qwen2.5:7b-instruct`), output budget 8192 (`LOCAL_LLM_MAX_TOKENS`), per-call chat timeout 180 s (`LOCAL_LLM_CHAT_TIMEOUT_SECONDS`), all env-overridable, loopback-only validation intact; the model client is constructed with the budget/timeout and every chat reply mapping preserves `finish_reason` for the extractor (FR1.3). Then run its tests: config/model-client tests in `tests_u2/` plus a targeted reply-mapping test proving `finish_reason` survives, if missing.
- [x] Step 3: Data-model / store layer (FR4.1, FR5.1, FR6.1, FR6.2, FR6.6). In `u2_api/store.py`: schema migrations for two named elements — `documents.upload_order` (monotonic completion order asked by FR6.5) and `citations.chunk_id` (exact chunk a citation points at, asked by the component catalogue) — applied idempotently; secure-delete enabled on the connection; `wipe_all()` emptying in place (delete all rows including FTS/embeddings, VACUUM, WAL checkpoint truncated) and incrementing the store epoch; `delete_year_cascade(tax_year)` deleting the document, slab sets, brackets, chunks, FTS rows, embeddings, and conversation rows referencing that year (citations by `doc_year`, tool calls by the `tax_year` in their recorded `calculate_tax` args, and those turns whole) in one transaction; retained-years listing in upload order. Then run its tests in `tests_u2/test_store.py`: wipe leaves no recoverable marker bytes in the raw store file, cascade completeness per table, order derivation.
- [x] Step 4: Repository/business logic layer (FR5.3, FR6.2–FR6.4). Epoch capture/activation in the Store (capture at operation start by the ApiLayer, superseded-epoch writes refused, deactivation on completion) and upload sequencing in `u2_api/main.py`'s pipeline adapter: parse once in the ApiLayer and hand the `ParseResult` to the extractor as data; duplicate tax year refused after parse, before extraction; extract under the activated epoch; persist; index through the retriever; only after full success evict the oldest-uploaded year when a third distinct year arrives; indexing failure compensates by deleting the just-persisted bundle; session-ended `PersistenceError` is caught here, the result discarded, and a session-ended refusal returned. Copilot turn/tool-call/citation writes go through the same activated epoch (capture in `u2_api/copilot.py`'s persistence path). Then run its tests: duplicate refusal, third-year eviction, failed-upload-no-change, indexing-failure compensation, epoch-superseded upload and chat writes discarded.
- [x] Step 5: API/endpoint layer (FR4.1, FR4.2, FR4.3, FR5.2, FR5.3, FR5.4). In `u2_api/main.py`: `create_app` calls the Store wipe after migrate and seeds nothing; the `sample=true` ingestion branch and its imports are removed (only explicit file uploads populate the app), and the obsolete `test_bundled_sample_pdfs_are_present` is removed from `tests/test_parser.py` (this unit owns that cleanup); the 4-document cap is replaced by the two-year window rules from Step 4; session endpoints added in the existing envelope style — tab registration/heartbeat (cancels a pending wipe) and reset/end-session (beacon-accepted as a pending wipe with the 10 s grace, executed through the single-flight gate once in-flight work settles, idempotent when already empty). Regenerate `web/openapi/taxlens-api.json` from the running app if the surface changed. Then run its tests in `tests_u2/test_api.py`: startup over a seeded store serves empty, reset idempotence, pending-wipe cancellation by registration, reads-after-wipe return the existing clear errors.
- [x] Step 6: Retrieval read-back check (FR5.4). Verify in `u2_api/retrieval.py`/`copilot.py` paths that search after wipe/eviction finds nothing and chat abstains/returns the existing clear behaviour rather than stale chunks; add a targeted test in `tests_u2/test_retrieval.py` or `tests_u2/test_copilot.py` if coverage is missing. Then run those test files.
- [x] Step 7: Quality gates for this unit — Ruff, Black, and mypy over the configured scope; then the coverage-floor command from `unit-test-instructions.md` in its own step (its threshold exit must not mask later steps). The full `tests_u2/` suite must be green apart from the coverage threshold itself when only the floor trips.
- [x] Step 8: Documentation and traceability — `code-summary.md`, `source-manifest.json`, and `traceability.json` for this unit by the conductor in Step 5 of the stage, listing every source file this unit created, modified, or deleted, with deviations named.

## Revision Steps (after stage-gate review)

- [x] Step 9: Epoch check inside the store lock (review R-01, Major). In `u2_api/store.py`, move the epoch check inside the store lock in every save method (`ensure_upload_recorded`, `save_document`, `save_slab_set`, `save_chunks`, `save_turn`, `save_citations`) so check-and-write are one critical section with `wipe_all`. Then run its tests, including a deterministic test that puts a wipe between check and write (or a concurrent wipe during a save) and asserts the store stays empty.
- [x] Step 10: Atomic wipe execute-or-cancel (review R-02, Minor). In `u2_api/main.py`'s `SessionWipeManager`, make execute-or-cancel atomic (hold the manager lock across the `wipe_all` call, or re-check the generation inside the store lock before deleting) so a registration is only reported as cancelling when it actually stopped the wipe. Then run its tests: registration arriving mid-wipe gets a truthful answer and the final state matches it.
- [x] Step 11: Compensation-branch tests (review R-03, Minor). Add targeted tests for the indexing `PersistenceError` compensation, eviction-failure compensation, chat session-ended 409 mapping, and pipeline-raised duplicate mapping in `tests_u2/test_api.py` (and copilot tests if the chat branch lives there). Then run the affected test files.

- [x] Step 12: Timer-callback coverage (second review R-04, Minor). Add tests in `tests_u2/test_api.py` that fire `SessionWipeManager._execute` directly (or with a near-zero grace): a stale generation after cancellation wipes nothing, a current generation wipes, and a mid-callback registration is answered truthfully. No production-code change expected; if the callback needs a seam to be testable, keep it minimal and report it.

- [x] Step 13: Third-revision verification. Re-run the full `tests_u2/` suite and confirm green with no code change expected; this unit's review findings R-01–R-04 are already resolved (Steps 9–12) and this step exists only because the stage replay revisits every unit.

- [x] Step 14: Storage-failure compensation symmetry (third review R-05, Minor). In `u2_api/main.py`'s `upload_document`, delete the new upload bundle on storage-failure paths raised during extraction or while saving slab sets (matching the existing indexing/eviction compensation), before returning the error. Then run its tests, including a case where a later slab-set save fails after an earlier one succeeded and nothing of the new year remains retained.
- [x] Step 15: `execute_now` generation advance (third review R-06, Minor). In `SessionWipeManager.execute_now`, advance the generation the way `cancel` does, so a stale timer callback waiting on the lock cannot match a later scheduled wipe's generation and skip its grace. Then run its tests, including firing the stale callback after `execute_now` plus a reschedule.

## Out of Scope for This Unit

- Web tab registry, Load Sample button removal, and retained-pair compare selection — U3 (this unit provides the server endpoints and retained-year reads they consume).
- Regenerating `web/src/lib/api-types.ts` — U3, after the OpenAPI snapshot changes.
- Live-model end-to-end verification — Build and Test.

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
