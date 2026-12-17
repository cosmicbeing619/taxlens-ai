# Code Summary — u3-workspace-lifecycle-ui

## Files Created

- `web/src/hooks/use-tab-session.ts` — tab registry hook: sessionStorage tab id, shared localStorage registry, 5 s heartbeat, 30 s stale pruning, pagehide removal with last-tab-only end-session beacon.
- `web/src/test/tab-session.test.tsx` — registry tests (register, prune, refresh-keeps-data, last-tab beacon) with fake timers/storage.

## Files Modified

- `web/src/lib/api.ts` — sample upload method/field removed; queued session register/heartbeat calls added; `endSession()` sends the reset via `navigator.sendBeacon` with a keepalive-fetch fallback, bypassing the single-flight queue.
- `web/src/lib/api-types.ts` — regenerated from the U2 OpenAPI snapshot (session endpoints present, `sample` gone); never hand-edited.
- `web/src/components/workspace-shell.tsx` — Load Sample handler removed; tab-session hook wired in; compare now selects the two retained years (lesser retained year as the earlier side, never uploaded-minus-one) with a compare-unavailable state below two retained years; year notice/badge/context unchanged in shape, now only ever showing retained years.
- `web/src/components/navbar.tsx` — Load Sample button removed from the bar.
- `web/src/components/slab-table.tsx` — empty-state copy no longer mentions loading samples.
- `web/src/components/upload-dropzone.tsx` — the label control (not keyboard-focusable) replaced with a real `<button>` activating the hidden input, natively disabled while uploading (Step 5's explicit allowance; ESLint was already clean, the keyboard path was the gap).
- `web/src/lib/api.test.ts`, `web/src/test/shell.test.tsx`, `web/src/test/integration.test.tsx`, `web/src/test/a11y.test.tsx`, `web/src/test/setup.ts` — sample-flow tests rewritten to drive real file uploads; session routes added to the fetch fakes; retained-pair (including non-consecutive 2024/2026) and compare-unavailable cases covered; the 409 fallback message updated from the removed 4-document cap to U2's duplicate-year refusal.
- `construction/u3-workspace-lifecycle-ui/code-generation/code-generation-plan.md` — plan steps ticked (record artifact, not application source).

## Files Deleted

- `web/src/components/load-sample-button.tsx` — removed with the sample flow (FR4.3).

## Key Implementation Decisions

- Any live tab registration/heartbeat cancels the server pending wipe (U2 grace), so the client treats duplicated sessionStorage ids as harmless (ADR-002).
- The end-session beacon is the one deliberate queue bypass; register/heartbeat stay queued like every other call.

## Test Coverage Summary

- API client tests: 14 passed. Tab-session tests: 8 passed. Shell + integration: 17 passed. Accessibility (axe + keyboard walk): 7 passed.
- Gates: Prettier, ESLint, and `tsc --noEmit` clean. Coverage command (own step): 86 tests passed across 9 files, 96.18% lines / 90.78% branches, above the configured 80% thresholds, exit clean.

## Tests Written but Not Executed in This Stage

- None — every written test was executed in the commands above.
- Full end-to-end verification against the running backend remains for Build and Test.

## Deviations from the Plan

1. Types regeneration used the direct `openapi-typescript` binary instead of `npm run generate:api-types` (the npm shim did not resolve the binary in this environment); output is the identical generated file from the same snapshot.
2. Upload control changed from label to a real button under Step 5's explicit allowance (keyboard verification gap), changing `upload-dropzone.tsx` beyond a pure verification pass.
3. A non-failing React `act(...)` stderr warning appears in the pre-existing a11y copilot-exchange test; all 86 tests pass.

## Revision After Stage-Gate Review (Steps 8–10)

- `web/src/components/workspace-shell.tsx` — a successful upload now selects its own tax year (greatest year produced) as the default Uploaded Year view while it remains retained, falling back to the greater retained year initially; test uploads 2026 then 2024 and pins the `Uploaded Year (2024)` context line.
- Same file — the cumulative upload counter is gone; the document count shown by the badge (and slab footer/copilot header, which shared the counter) derives from the retained years, so an eviction decreases it. Test uploads 2024 → 2025 → 2026 against a mock evicting server and asserts `2 docs - TY 2025, 2026`.
- `web/src/hooks/use-tab-session.ts` — registry reads now distinguish unavailable (throwing/malformed storage) from genuinely empty; a tab that cannot read the registry does not beacon on pagehide (server register/heartbeat still run, backend-start wipe remains the backstop), and the beacon also requires the removal write to persist. Test pins the throwing-storage case: register/heartbeat still called, `endSession` not called.
- Results: shell/tab-session/integration 28 passed; full web coverage run 89 passed, 96.17% lines / 90.78% branches; Prettier/ESLint/`tsc` clean on touched files. The pre-existing non-failing `act(...)` warning remains.
- Second revision pass (Step 11): verification only — full web suite re-run green (89 passed, 9 files), no source change.
- Third revision pass (Step 12): an already-open tab now reconciles its retained years with the server on window focus/visibility regain — it replaces (not merges) its set from per-year slab probes, so a year evicted by another tab's upload stops showing in badge/context/footer/compare until reload no longer applies. Regression added (external 2026 upload evicts this tab's 2024; focus drops it). Full web suite 90 passed, coverage 95.96% lines / 90.53% branches.
- Fourth revision pass (Step 13): verification only — full web suite re-run green (90 passed, 9 files), no source change.
