## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-15T23:46:44Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | web/src/components/workspace-shell.tsx > retained-year selection for the default view | After retaining 2026 and then uploading 2024, the notice reports tax year 2024 but the default Uploaded Year view still shows the greater retained year 2026, because the effective year is the greater retained year rather than the just-uploaded year; the shell tests only cover ascending uploads such as 2024 then 2026 | Make a successful upload select its year in the default view, or accept the greater-year display explicitly and add a shell test uploading 2026 then 2024 that pins the shown context-line year | Resolved (reviewer) |
| R-02 | Minor | web/src/components/workspace-shell.tsx > extraction badge documents count | The badge count increments on every successful upload and never decreases on eviction, so after a third-year upload evicts the oldest year the badge can read 3 docs beside only the two retained years | Relabel the count as cumulative uploads for this page load or derive it from retained documents, and add a third-upload case asserting the badge wording | Resolved (reviewer) |
| R-03 | Minor | web/src/hooks/use-tab-session.ts > readRegistry and writeRegistry storage-error handling with the pagehide handler | When localStorage is unavailable or blocked, registry reads always return empty and writes are silently dropped, so the pagehide handler treats every closing tab as the last tab and sends the end-session beacon even while another tab remains open; the other tab's next heartbeat is the only rescue | Detect an unavailable registry store and fall back to a defined behaviour for that case, such as not beaconing from a tab that cannot read the registry, or record the blocked-storage case as accepted with a test pinning it | Resolved (reviewer) |
| R-04 | Minor | web/src/components/workspace-shell.tsx > retainedYears state, retainedDocumentCount derivation and the slabs merge effect (lines 60, 72-78, 101-116) | A tab that is already open only ever adds years to its retained set, so if an upload in another browser tab evicts a year (the shared-store case FR5.2 covers), this tab's badge, compare context and slab footer keep showing the evicted year and counting it as a retained document until reload, against FR7.1's rule that no year from an evicted document is shown | Reconcile the retained set with the years the server actually holds for open tabs (for example replace rather than only merge when fresh slab or storage data arrives) and add a test where an external upload evicts a year this tab is showing | Resolved (reviewer) |
| R-05 | Major | web/src/components/workspace-shell.tsx > retained-years merge effect and cross-tab reconciliation | A tab opened or refreshed after two years were uploaded learns only the latest year: the merge effect seeds retained years from the slabs the server returns, the server answers an unfiltered slabs request with the latest year only, and reconciliation probes only years this tab already knows or that listing returns. The earlier retained year is therefore never discovered in that tab, the badge under-counts retained documents, and compare reports fewer than two years retained even though the server holds both years. | Seed reconciliation with a shared retained-year source both tabs can read (for example retained years recorded beside the tab registry and pruned by probing), or have the server listing enumerate retained years, and add a test where a fresh shell mounts against a two-year store whose unfiltered listing returns only the latest year | New |
| R-06 | Minor | web/src/hooks/use-tab-session.ts > readRegistry | The comment says a malformed registry value reads as unavailable, but entries whose last-seen value is not a finite number are silently filtered, so a registry containing only such an entry reads as genuinely empty and the tab can beacon as the last tab. A live other tab should cancel the resulting server pending wipe at its next heartbeat, which limits the impact. | Treat any entry with a non-finite last-seen value as an unavailable registry, matching the documented blocked-storage behaviour, and pin it with a malformed-registry test | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| cd web && ./node_modules/.bin/vitest run src/test/shell.test.tsx src/test/tab-session.test.tsx | PASS: 2 test files passed, 27 tests passed (shell.test.tsx 18, tab-session.test.tsx 9), duration 2.51s; only a Vite CJS Node API deprecation warning | Confirms the just-uploaded-year, retained-count, blocked-storage, and cross-tab reconciliation tests in these files pass as claimed. This mandated subset does not by itself re-verify the code summary's full-suite 90-test claim |

### Summary

The claimed revision behaviour is present in the source and its pinning tests pass; the one finding the person should weigh at the gate is that a freshly opened or refreshed tab cannot discover the earlier of two server-retained years, so its badge and compare availability understate what the server holds.
