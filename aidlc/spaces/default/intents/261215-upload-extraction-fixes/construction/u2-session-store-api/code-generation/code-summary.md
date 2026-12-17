# Code Summary — u2-session-store-api

## Files Created

- None in application source. (`web/openapi/taxlens-api.json` was regenerated in place.)

## Files Modified

- `u2_api/store.py` — idempotent migrations for `documents.upload_order` (with `uploaded_at` backfill) and `citations.chunk_id`; `PRAGMA secure_delete=ON`; epoch state (`begin_operation`/`end_operation`/`current_epoch`) with `SessionEndedError` guarding document/slab/chunk/turn/citation saves; `wipe_all()` emptying every table including FTS/embeddings plus VACUUM and WAL truncation, incrementing the epoch; `delete_year_cascade(year)` removing a year's document, slabs, brackets, chunks, FTS rows, and embeddings plus citations by year, `calculate_tax` tool calls by args `tax_year`, and those turns whole, in one transaction; `retained_years()`/`has_tax_year()`, bundle deletion, and upload-order stamping.
- `u2_api/main.py` — startup wipe after migrate, seeding nothing; `sample=true` branch and imports removed (a file is now required); the 4-document cap replaced by the two-year sequence (parse-once duplicate refusal before extraction → epoch-activated extract → persist → index → evict oldest only after full success; indexing failure compensates by deleting the bundle; session-ended persistence errors become a refusal); `SessionWipeManager` with the 10 s grace timer (any registration/heartbeat cancels) behind `POST /session/register|heartbeat` and `POST /session/reset|end`, session paths exempt from the busy-429 gate; `MAX_DOCUMENTS` replaced by `MAX_RETAINED_YEARS`.
- `u2_api/copilot.py` — epoch captured for the whole answer; citations now carry `chunk_id`.
- `u2_api/models.py` — `Citation.chunk_id`, `SessionRegisterRequest`/`SessionStatusResponse`.
- `u2_api/errors.py` — new `SESSION_ENDED` refusal code (409) for superseded upload/chat writes.
- `u2_api/model_client.py` — class-default chat timeout aligned to the configured 180 s (the factory already injected it); replies returned unchanged so `finish_reason` reaches the extractor (FR1.3 transport side). `u2_api/config.py` verified unchanged: shipped defaults are the instruction model, 8192 output budget, 180 s timeout, loopback validation intact.
- `tests_u2/test_store.py`, `tests_u2/test_api.py`, `tests_u2/test_copilot.py`, `tests_u2/test_retrieval.py`, `tests_u2/test_integration.py`, `tests_u2/test_models.py` — targeted regressions for order derivation, citation `chunk_id`, raw-file wipe assertion, cascade completeness, legacy migration, shipped defaults, duplicate refusal, third-year and completion-order eviction, failed-upload-no-change, indexing compensation, epoch-superseded upload/chat, pipeline duplicate-before-extraction, startup-over-seeded-store empty, reset idempotence, registration cancellation, reads-after-wipe errors, post-wipe abstention/search-empty, restart-starts-empty, and the new error code.
- `tests/test_parser.py` — obsolete `test_bundled_sample_pdfs_are_present` removed (this unit owned that cleanup; its premise is superseded by FR4.3), plus its now-unused import.
- `web/openapi/taxlens-api.json` — regenerated from the running app (session paths present, `sample` gone). `web/src/lib/api-types.ts` deliberately untouched (U3 regenerates it).

## Key Implementation Decisions

- Atomic owner split per ADR-004: the ApiLayer sequences parse → duplicate check → extract (epoch-activated) → persist → index → evict, and the Store cascade is one transaction; failures before eviction leave retained years unchanged, indexing failure compensates by deleting the new bundle.
- Session-ended refusal shape: HTTP 409 with the new `SESSION_ENDED` code, since no pre-existing code fit a superseded-epoch upload/chat.
- Pending wipe executes via a threading-timer manager serialised by the store lock and the epoch guard, rather than literally awaiting the asyncio single-flight semaphore (a timer thread cannot); session paths bypass the busy-429 gate so beacons/heartbeats are never rejected while busy. The final empty-store outcome matches FR5.3.
- Completion order is `documents.upload_order`; slab-only years seeded without a document row fall back to first-insertion order ahead of document-ordered years.

## Test Coverage Summary

- Layer tests per plan steps: configuration/defaults and `finish_reason` targeted tests passed; store tests passed including the raw-bytes wipe assertion; the eight duplicate/eviction/failure/compensation/epoch API tests passed; copilot/retrieval epoch and post-wipe tests passed.
- Quality gates: Ruff clean, Black clean after formatting, mypy clean over its configured scope.
- Coverage command: 88.81% line+branch, all `tests_u2/` tests passed (135). Full U1 suite `tests/` also green (83 passed) with the obsolete sample test removed.

## Tests Written but Not Executed in This Stage

- None written-but-unexecuted. One branch is exercised only through its seam: the real 10 s timer firing was covered via `execute_now()` per the unit-test instructions (no 10 s sleeps in tests); scheduling and cancellation are covered through the endpoints.
- Live-model end-to-end verification remains for Build and Test.

## Deviations from the Plan

1. Session-ended refusal shape (409 + `SESSION_ENDED`) and pending-wipe execution (timer thread + store lock, session paths exempt from the 429 gate) differ from a literal reading of the plan's single-flight wording; the outcomes required by FR5.2/FR5.3 are unchanged. Named here and in the build summary for the reviewer to weigh.
2. Duplicate refusal is checked twice by design: in the pipeline's parse-time check (real path) and at the route against the pre-pipeline retained set (so fake/other pipelines also refuse before persisting).
3. `delete_document_bundle()` and `ensure_upload_recorded()` were added as the store-side mechanics for the plan-named compensation and completion-order behaviours.
4. `LocalModelClient`'s standalone class-default timeout aligned from 60 s to the configured 180 s (`create_app` already injected 180 s).

## Revision After Stage-Gate Review (Steps 9–11)

- `u2_api/store.py` — the epoch check now runs inside the store lock in all six save methods (`ensure_upload_recorded`, `save_document`, `save_slab_set`, `save_chunks`, `save_turn`, `save_citations`), so check-and-write are one critical section with `wipe_all`; `save_chunks`/`save_citations` materialise caller iterables before locking (chunk dimension validation moved inside, after the check). Tests: a parametrized wipe-between-check-and-write test over all six saves asserting a totally empty store, plus generator-driven wipe-during-materialisation refusals.
- `u2_api/main.py` — `SessionWipeManager._execute`/`execute_now` hold the manager lock across `wipe_all()`, making execute-or-cancel atomic; `cancel()`/`register()` return whether a pending wipe was actually cancelled, and the register endpoint reports the manager's post-decision state. Test: a registration arriving mid-wipe is blocked until the wipe finishes, then truthfully told it did not cancel.
- `tests_u2/test_api.py` — targeted tests for the previously uncovered branches: pipeline-raised duplicate → 409, indexing `PersistenceError` compensation, indexing session-ended discard, eviction-failure compensation, and chat session-ended 409 mapping.
- Results: `tests_u2/` 149 passed; coverage 90.32% with the previously missing compensation branches now executed. Behavioural surface is confined to the two reviewed races (`cancel()`/`register()` now return a bool; chunk dimension validation runs under the lock after the epoch check).
- Second revision pass (Step 12): three tests fire `SessionWipeManager._execute` directly — stale generation after cancellation wipes nothing and leaves the newer pending wipe untouched, current generation wipes (and a repeat fire is a no-op), and a mid-callback registration blocks then is truthfully answered. No production change; `tests_u2/` 152 passed, coverage 90.80%, and the formerly missing `_execute` lines are now executed.
- Third revision pass (Step 13): verification only — full `tests_u2/` suite re-run green (152 passed), no source change.
- Fourth revision pass (Steps 14–15): storage failures during extraction or slab-set saves now compensate by deleting the new upload bundle before the error surfaces (session-ended 409 mapping preserved), matching the indexing/eviction compensation; `execute_now` advances the wipe generation like `cancel` when it executes, so a stale timer callback cannot skip a rescheduled wipe's grace. Tests cover a later slab-set save failing after an earlier one succeeded, an extraction-time storage failure, and the stale-callback-after-execute_now case. Full `tests_u2/` suite green (155 passed).
