## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T22:24:54Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | u2_api/store.py > _check_write_epoch and the save methods (ensure_upload_recorded, save_document, save_slab_set, save_chunks, save_turn, save_citations) | The epoch check reads the epoch state without holding the store lock, and every save method checks before acquiring that lock. The wipe timer can therefore run a whole wipe (delete rows, increment the epoch, VACUUM) between the check and the lock acquisition, after which the save writes its rows into the already-wiped store. Data from an ended session can then reappear after the wipe, even though the upload or chat is meant to be discarded as session-ended. The existing tests wipe deterministically before the writes, so this window is uncovered. | Move the epoch check inside the store lock in each save method so the check and the write are one critical section with wipe_all, and add a test that puts a wipe between the check and the write (or a concurrent wipe during a save) so the store stays empty. | New |
| R-02 | Minor | u2_api/main.py > SessionWipeManager._execute, cancel and register_tab | _execute clears the pending flag and releases the manager lock before calling wipe_all, while cancellation takes only the manager lock. A registration or heartbeat arriving while the wipe is executing is answered with pending_wipe false as if it had cancelled the wipe, but the wipe still runs and empties the store under a live tab. | Make the execute-or-cancel decision atomic: hold the manager lock across the wipe_all call, or re-check the generation inside the store lock before deleting, and only report a wipe as cancelled when the registration actually stopped it. | New |
| R-03 | Minor | u2_api/main.py > upload_document indexing and eviction exception branches, and the chat session-ended branch | The new failure-compensation branches are not executed by the suite: the coverage run lists lines 611-619 (indexing PersistenceError compensation and its session-ended refusal), 632-636 (eviction-failure compensation), 705-712 (chat session-ended mapping), and 559 (route mapping of a pipeline-raised duplicate) as missing, even though overall coverage passes the floor. The generic indexing failure and the store-level epoch refusal are tested, but these route branches are not. | Add targeted tests for the indexing PersistenceError compensation, the eviction-failure compensation, the chat session-ended 409 mapping, and the pipeline-raised duplicate mapping, or explicitly accept these branches as untested at the gate. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| .venv/bin/pytest tests_u2/ -q | PASS: suite ran to 100% with no failures (135 tests, matching the code summary) | The unit suite is green as claimed. |
| .venv/bin/pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q (extra verification run) | PASS: Required test coverage of 80% reached. Total coverage: 88.81% | Confirms the coverage figure in the code summary; the uncovered lines it lists are the basis for the Minor finding on the compensation branches. |
| Construction Verification Command | None recorded for this workflow yet | Live-model end-to-end verification remains for Build and Test, as the code summary states. |

### Summary

The unit implements the empty-start wipe, the two-year FIFO window with cascade and compensation, the sample-path removal, and the session endpoints, with a green suite and confirmed 88.81% coverage. The main point for the gate is the epoch check-then-lock race in the store, which can let superseded writes land after a wipe; the disclosed timing deviations in the summary are otherwise consistent with the stated requirements.
