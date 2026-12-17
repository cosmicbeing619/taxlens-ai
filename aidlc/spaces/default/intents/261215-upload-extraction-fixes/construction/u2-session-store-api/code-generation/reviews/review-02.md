## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T22:52:50Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | u2_api/store.py > _check_write_epoch and the save methods (ensure_upload_recorded, save_document, save_slab_set, save_chunks, save_turn, save_citations) | The epoch check reads the epoch state without holding the store lock, and every save method checks before acquiring that lock. The wipe timer can therefore run a whole wipe (delete rows, increment the epoch, VACUUM) between the check and the lock acquisition, after which the save writes its rows into the already-wiped store. Data from an ended session can then reappear after the wipe, even though the upload or chat is meant to be discarded as session-ended. The existing tests wipe deterministically before the writes, so this window is uncovered. | Move the epoch check inside the store lock in each save method so the check and the write are one critical section with wipe_all, and add a test that puts a wipe between the check and the write (or a concurrent wipe during a save) so the store stays empty. | Resolved (reviewer) |
| R-02 | Minor | u2_api/main.py > SessionWipeManager._execute, cancel and register_tab | _execute clears the pending flag and releases the manager lock before calling wipe_all, while cancellation takes only the manager lock. A registration or heartbeat arriving while the wipe is executing is answered with pending_wipe false as if it had cancelled the wipe, but the wipe still runs and empties the store under a live tab. | Make the execute-or-cancel decision atomic: hold the manager lock across the wipe_all call, or re-check the generation inside the store lock before deleting, and only report a wipe as cancelled when the registration actually stopped it. | Resolved (reviewer) |
| R-03 | Minor | u2_api/main.py > upload_document indexing and eviction exception branches, and the chat session-ended branch | The new failure-compensation branches are not executed by the suite: the coverage run lists lines 611-619 (indexing PersistenceError compensation and its session-ended refusal), 632-636 (eviction-failure compensation), 705-712 (chat session-ended mapping), and 559 (route mapping of a pipeline-raised duplicate) as missing, even though overall coverage passes the floor. The generic indexing failure and the store-level epoch refusal are tested, but these route branches are not. | Add targeted tests for the indexing PersistenceError compensation, the eviction-failure compensation, the chat session-ended 409 mapping, and the pipeline-raised duplicate mapping, or explicitly accept these branches as untested at the gate. | Resolved (reviewer) |
| R-04 | Minor | u2_api/main.py > SessionWipeManager._execute lines 173-183 | The coverage run lists lines 178-183 as missing: the timer callback that production grace-period wipes actually run through is never executed by the suite, because the atomicity test drives the execute_now seam instead. The callback mirrors the tested lock-holding pattern by inspection, so the residual risk is low, but the stale-generation guard in the callback itself is unproven. | Add a test that fires the timer callback directly (or with a near-zero grace delay), covering both a stale generation after cancellation and a mid-callback registration. | New |

> R-01 Reviewer note: All six save methods now run the epoch check inside the store lock: ensure_upload_recorded (store.py lines 405-409), save_document (441-442), save_slab_set (475-476), save_chunks (609-610, after materialising the caller's iterable at line 607), save_turn (725-726) and save_citations (751-752, after materialising at line 749), so check-and-write are one critical section with wipe_all. The parametrized wipe-between-check-and-write test over all six saves (test_store.py lines 423-450) plus the generator wipe-during-materialisation tests (453-484) assert a totally empty store and pass in the suite run below.

> R-02 Reviewer note: Execute-or-cancel is now atomic under the manager lock: _execute (main.py lines 178-183) and execute_now (187-195) hold the lock across wipe_all, cancel/register return whether a pending wipe was actually cancelled (145-171), and the register endpoint reports the post-decision pending state (537-542). The mid-wipe registration test (test_api.py lines 461-519) shows the registration blocked until the wipe finishes, then truthfully told it cancelled nothing, with the store empty to match.

> R-03 Reviewer note: Targeted tests now cover each named branch: indexing PersistenceError compensation (test_api.py lines 217-227), indexing session-ended discard (230-245), eviction-failure compensation (248-267), chat session-ended 409 mapping (659-680) and pipeline-raised duplicate mapping (320-332). The coverage diagnostic below confirms the formerly missing route branches in main.py are no longer listed as missing.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| .venv/bin/pytest tests_u2/ -q | PASS: suite ran to 100% with no failure markers | All unit tests pass, including the new R-01 race tests, the R-02 mid-wipe registration test and the R-03 compensation-branch tests. |
| .venv/bin/pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 --cov-report=term-missing -q | PASS: total coverage 90.32%, above the 80% floor | The formerly missing compensation branches (indexing, eviction, chat session-ended, pipeline duplicate) no longer appear in the missing list for main.py; the remaining gap noted is the timer callback at lines 178-183, raised as a Minor new finding. |

### Summary

All three prior findings are fixed in the revised source: the epoch check and write are now one locked critical section, wipe execute-or-cancel is atomic and truthfully reported, and every named compensation branch has a targeted test. The only residual concern is a Minor test-coverage gap on the timer callback, which does not block readiness.
