# Code Generation Plan — u3-workspace-lifecycle-ui

## Summary

- Builds: web workspace lifecycle UI — tab-session registry, Load Sample removal, retained-pair compare, accessible upload control, plus just-uploaded-year default view, retained-count badge, and blocked-storage behaviour
- Touches: web/src/lib/api.ts, web/src/lib/api-types.ts (generated), web/src/components/workspace-shell.tsx, web/src/components/navbar.tsx, web/src/components/load-sample-button.tsx (deleted), web/src/hooks/, web/src/test/
- Tests: Vitest targeted regressions for the tab registry, session client calls, retained-pair compare, and sample removal; eslint/prettier/tsc clean; coverage floor checked at Build and Test

## Context

U3 is the web unit (`ui`, embedded in the local monolith) and depends on U2's completed HTTP surface: session register/heartbeat/reset endpoints exist, `sample=true` ingestion is gone, and the OpenAPI snapshot is regenerated. Ordering is test-after per layer (affirmed Testing Contract): implement each layer, then write and run that layer's tests. The generated `web/src/lib/api-types.ts` is regenerated from U2's snapshot in Step 2 and never hand-edited.

## Steps

- [x] Step 1: Verify the existing test runner before any test-first step — run the unit-scoped Vitest commands from `unit-test-instructions.md` for `src/test/shell.test.tsx` and `src/lib/api.test.ts` and record the baseline.
- [x] Step 2: API client layer (FR4.3 client side, FR5.2/FR5.3 transport). In `web/src/lib/api.ts`: regenerate `web/src/lib/api-types.ts` from the checked-in OpenAPI snapshot; remove the sample upload method and `sample` form field (already gone server-side); add session calls — register/heartbeat on tab registration and heartbeat, and the end-session reset sent via `navigator.sendBeacon` with a `fetch` keepalive fallback, deliberately bypassing the single-flight queue. Then run its tests in `web/src/lib/api.test.ts`, updated from the sample-upload cases to file-upload and session-transport cases.
- [x] Step 3: Tab registry layer (FR5.2 client side). Add the tab-session hook (new file under `web/src/hooks/`): sessionStorage tab id, shared localStorage registry with last-seen timestamps, 5 s heartbeat refresh, 30 s stale pruning on load/unload updates, pagehide removal of the tab's own entry and end-session beacon only when the registry is then empty. Duplicated tab ids are harmless because any live registration cancels the server-side pending wipe (ADR-002). Then run its tests: a new `web/src/test/tab-session.test.tsx` with fake timers/storage covering register, prune, refresh-keeps-data (re-registration), and last-tab beacon.
- [x] Step 4: Workspace shell layer (FR4.3, FR4.4, FR6.5, FR7.1). In `web/src/components/workspace-shell.tsx` and `navbar.tsx`: remove the Load Sample button, its handler, and `web/src/components/load-sample-button.tsx`; update empty-state copy that mentions loading samples (`slab-table.tsx`); compare now uses the two retained years — the earlier side is the lesser retained tax year, never uploaded-minus-one — and compare is unavailable with a clear state when fewer than two years are retained; year notice/badge/context continue to show only retained years. Wire the Step 3 hook into the shell lifecycle. Then run its tests: updated `web/src/test/shell.test.tsx` (file-upload trigger instead of `load-sample`, retained-pair compare including a non-consecutive pair) and `web/src/test/integration.test.tsx` (file-upload flow instead of the sample flow).
- [x] Step 5: Upload control accessibility (FR3.1). Verify the dropzone pattern in `web/src/components/upload-dropzone.tsx` end to end: keyboard-operable activation of the file picker, correct disabled behaviour while uploading, and no `jsx-a11y` violations. Change the control only if verification shows a keyboard or labelling gap (for example a real button activating the hidden input). Then run its tests: `web/src/test/a11y.test.tsx` (axe + keyboard walk) and ESLint over the touched files.
- [x] Step 6: Quality gates for this unit — Prettier, ESLint, and `tsc --noEmit` clean over `web/`; then the coverage command from `unit-test-instructions.md` in its own step (its threshold exit must not mask later steps).
- [x] Step 7: Documentation and traceability — `code-summary.md`, `source-manifest.json`, and `traceability.json` for this unit by the conductor in Step 5 of the stage, listing every source file created, modified, or deleted, with deviations named.

## Revision Steps (after stage-gate review)

- [x] Step 8: Just-uploaded year becomes the default view (review R-01, Minor). In `web/src/components/workspace-shell.tsx`, a successful upload selects its own tax year in the default Uploaded Year view, instead of the greater retained year. Then run its tests, including a shell test uploading 2026 then 2024 that pins the shown context-line year.
- [x] Step 9: Badge count from retained documents (review R-02, Minor). Derive the extraction badge count from the currently retained years/documents rather than a cumulative per-page-load counter, so an eviction decreases it. Then run its tests, including a third-upload case asserting the badge wording/count beside the two retained years.
- [x] Step 10: Blocked-storage behaviour defined (review R-03, Minor). In `web/src/hooks/use-tab-session.ts`, detect an unavailable/blocked localStorage registry and fall back to defined behaviour (a tab that cannot read the registry does not send the end-session beacon on pagehide). Then run its tests, pinning the blocked-storage case with a throwing storage mock.

- [x] Step 11: Second-revision verification. Re-run the full web Vitest suite and confirm green with no code change expected; this unit's review findings R-01–R-03 are already resolved (Steps 8–10) and this step exists only because the stage replay revisits every unit.

- [x] Step 12: Cross-tab retained-set reconciliation (second review R-04, Minor). In `web/src/components/workspace-shell.tsx`, reconcile an already-open tab's retained years with the years the server actually holds (replace rather than only merge when fresh slab data arrives, e.g. on focus/visibility regain), so a year evicted by an upload in another tab stops showing in badge/context/footer. Then run its tests, including a shell test where an external upload evicts a year this tab is showing.

- [x] Step 13: Fourth-revision verification. Re-run the full web Vitest suite and confirm green with no code change expected; no open findings remain for this unit.

## Out of Scope for This Unit

- Server session endpoints, grace timing, and wipe execution — U2 (built); this unit only registers, heartbeats, and beacons.
- Any change to slab extraction or tax computation behaviour.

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
