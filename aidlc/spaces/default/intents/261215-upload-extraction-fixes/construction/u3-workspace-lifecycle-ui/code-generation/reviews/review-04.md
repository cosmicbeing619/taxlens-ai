## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T23:35:31Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | web/src/components/workspace-shell.tsx > retained-year selection for the default view | After retaining 2026 and then uploading 2024, the notice reports tax year 2024 but the default Uploaded Year view still shows the greater retained year 2026, because the effective year is the greater retained year rather than the just-uploaded year; the shell tests only cover ascending uploads such as 2024 then 2026 | Make a successful upload select its year in the default view, or accept the greater-year display explicitly and add a shell test uploading 2026 then 2024 that pins the shown context-line year | Resolved (reviewer) |
| R-02 | Minor | web/src/components/workspace-shell.tsx > extraction badge documents count | The badge count increments on every successful upload and never decreases on eviction, so after a third-year upload evicts the oldest year the badge can read 3 docs beside only the two retained years | Relabel the count as cumulative uploads for this page load or derive it from retained documents, and add a third-upload case asserting the badge wording | Resolved (reviewer) |
| R-03 | Minor | web/src/hooks/use-tab-session.ts > readRegistry and writeRegistry storage-error handling with the pagehide handler | When localStorage is unavailable or blocked, registry reads always return empty and writes are silently dropped, so the pagehide handler treats every closing tab as the last tab and sends the end-session beacon even while another tab remains open; the other tab's next heartbeat is the only rescue | Detect an unavailable registry store and fall back to a defined behaviour for that case, such as not beaconing from a tab that cannot read the registry, or record the blocked-storage case as accepted with a test pinning it | Resolved (reviewer) |
| R-04 | Minor | web/src/components/workspace-shell.tsx > retainedYears state, retainedDocumentCount derivation and the slabs merge effect (lines 60, 72-78, 101-116) | A tab that is already open only ever adds years to its retained set, so if an upload in another browser tab evicts a year (the shared-store case FR5.2 covers), this tab's badge, compare context and slab footer keep showing the evicted year and counting it as a retained document until reload, against FR7.1's rule that no year from an evicted document is shown | Reconcile the retained set with the years the server actually holds for open tabs (for example replace rather than only merge when fresh slab or storage data arrives) and add a test where an external upload evicts a year this tab is showing | Resolved (reviewer) |

> R-04 Reviewer note: workspace-shell.tsx lines 118-190 now reconcile on focus and visibility regain: candidates from the retained set and the unfiltered listing are probed per tax year, evicted years are replaced out of the retained set instead of only merged, and the slab pane is refreshed. shell.test.tsx lines 440-535 pins the required case, an external 2026 upload evicting this tab's 2024, then asserts the badge shows TY 2025, 2026 with no 2024, the slab footer shows 2 docs indexed, and Compare YoY shows 2025 vs 2026.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| cd web && ./node_modules/.bin/vitest run src/test/shell.test.tsx src/test/tab-session.test.tsx | PASS: 2 test files passed, 27 tests passed (18 shell, 9 tab-session) | The named run is green and includes the new cross-tab eviction regression, supporting R-04 as Fixed. No Construction Verification Command is recorded yet, so none was run. |

### Summary

R-04 is fixed: an already-open tab now replaces evicted years on focus or visibility regain, and the regression test proves the evicted year leaves the badge, slab footer, and compare context. No new concerns were found in this differential advisory pass.
