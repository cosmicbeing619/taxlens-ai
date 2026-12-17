## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T23:08:38Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | u2_api/store.py > _check_write_epoch and the save methods (ensure_upload_recorded, save_document, save_slab_set, save_chunks, save_turn, save_citations) | The epoch check reads the epoch state without holding the store lock, and every save method checks before acquiring that lock. The wipe timer can therefore run a whole wipe (delete rows, increment the epoch, VACUUM) between the check and the lock acquisition, after which the save writes its rows into the already-wiped store. Data from an ended session can then reappear after the wipe, even though the upload or chat is meant to be discarded as session-ended. The existing tests wipe deterministically before the writes, so this window is uncovered. | Move the epoch check inside the store lock in each save method so the check and the write are one critical section with wipe_all, and add a test that puts a wipe between the check and the write (or a concurrent wipe during a save) so the store stays empty. | Resolved (reviewer) |
| R-02 | Minor | u2_api/main.py > SessionWipeManager._execute, cancel and register_tab | _execute clears the pending flag and releases the manager lock before calling wipe_all, while cancellation takes only the manager lock. A registration or heartbeat arriving while the wipe is executing is answered with pending_wipe false as if it had cancelled the wipe, but the wipe still runs and empties the store under a live tab. | Make the execute-or-cancel decision atomic: hold the manager lock across the wipe_all call, or re-check the generation inside the store lock before deleting, and only report a wipe as cancelled when the registration actually stopped it. | Resolved (reviewer) |
| R-03 | Minor | u2_api/main.py > upload_document indexing and eviction exception branches, and the chat session-ended branch | The new failure-compensation branches are not executed by the suite: the coverage run lists lines 611-619 (indexing PersistenceError compensation and its session-ended refusal), 632-636 (eviction-failure compensation), 705-712 (chat session-ended mapping), and 559 (route mapping of a pipeline-raised duplicate) as missing, even though overall coverage passes the floor. The generic indexing failure and the store-level epoch refusal are tested, but these route branches are not. | Add targeted tests for the indexing PersistenceError compensation, the eviction-failure compensation, the chat session-ended 409 mapping, and the pipeline-raised duplicate mapping, or explicitly accept these branches as untested at the gate. | Resolved (reviewer) |
| R-04 | Minor | u2_api/main.py > SessionWipeManager._execute lines 173-183 | The coverage run lists lines 178-183 as missing: the timer callback that production grace-period wipes actually run through is never executed by the suite, because the atomicity test drives the execute_now seam instead. The callback mirrors the tested lock-holding pattern by inspection, so the residual risk is low, but the stale-generation guard in the callback itself is unproven. | Add a test that fires the timer callback directly (or with a near-zero grace delay), covering both a stale generation after cancellation and a mid-callback registration. | Resolved (reviewer) |

> R-04 Reviewer note: tests_u2/test_api.py now fires SessionWipeManager._execute directly in three tests: stale generation after cancellation wipes nothing and leaves the newer pending wipe untouched, current generation wipes and a repeat fire is a no-op, and a registration arriving mid-callback blocks, then is truthfully answered as cancelling nothing with the store empty. This executes the generation guard and lock-held wipe in u2_api/main.py _execute that were previously unreached.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| .venv/bin/pytest tests_u2/ -q | PASS: 152 tests completed with no failures or errors | The full unit suite passes, including the three new timer-callback tests; this confirms the R-04 fix in execution, not only by inspection. |

### Summary

The sole open prior finding is fixed: the production timer callback path, including its stale-generation guard and mid-wipe registration behaviour, is now directly tested and the unit suite is green.
