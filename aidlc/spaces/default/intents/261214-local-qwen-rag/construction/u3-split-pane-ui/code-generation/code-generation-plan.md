# Code Generation Plan - u3-split-pane-ui

Stories: US1.1 (upload button), US3.1 (compare display), US4.1, US5.1 (citations, tool trace), US6.1, US7.1 (start command) | Kind: ui | Directory: `u3-split-pane-ui` (code in `web/` at the workspace root, beside the Python packages)

## Story to Step Traceability

| Story | Steps |
|---|---|
| US1.1 | 5, 7, 8 |
| US3.1 | 9, 10 |
| US4.1 | 11, 12 |
| US5.1 | 13, 14 |
| US6.1 | 3, 9-16 |
| US7.1 | 1, 5, 17 |

## Steps

- [x] 1. Scaffold `web/`: Next.js App Router (`app/layout.tsx`, `app/page.tsx`), TypeScript `strict`, Tailwind config with the mockup tokens, `next.config.mjs` (CSP headers), `package.json`, `tsconfig.json`, `.eslintrc`, `.prettierrc`.
- [x] 2. Test bootstrap: Vitest + Testing Library + jsdom + axe-core, `vitest.config.ts`, `web/src/test/setup.ts`; generate `web/src/lib/api-types.ts` from Contract 2 with openapi-typescript.
- [x] 3. Visual system: `web/src/app/globals.css` (palette, fonts, tabular-nums utilities) and primitives in `web/src/components/ui/` (Button, Badge, Table, Input, Collapsible) restyled to the mockup.
- [x] 4. Formatting utilities (`web/src/lib/format.ts`: currency, percent, signed delta) with their tests (`web/src/lib/format.test.ts`).
- [x] 5. API client (`web/src/lib/api.ts`): typed fetch functions for /documents, /slabs, /simulate, /chat, /diff; a single-flight FIFO queue (cancel queued slab/simulate on selection change, never chat; 429 waits Retry-After or 1 s, one retry); error envelope mapping to a typed ApiError.
- [x] 6. Queue tests (`web/src/lib/api.test.ts`): serialization, cancellation rules, 429 retry, envelope parsing.
- [x] 7. WorkspaceShell (`web/src/components/workspace-shell.tsx` + `web/src/hooks/use-slabs.ts`, `use-simulate.ts`, `use-chat.ts`): navbar, layout, shared state (year, status, income, slabs, simResult, priorResult, highlightTarget), upload and sample actions.
- [x] 8. Shell tests: initial empty state, year/status change runs /slabs then /simulate in sequence, upload success/refusal, 4-document cap message.
- [x] 9. SlabTable (`web/src/components/slab-table.tsx`): rows, marginal "YOU ARE HERE", compare mode prior -> uploaded, provenance, totals, loading/empty/error/partial states, `data-testid`s, the highlight API (scroll, flash 2.2 s, focus, reduced motion).
- [x] 10. SlabTable tests: rendering, marginal row, compare deltas, flash + focus, each state.
- [x] 11. SimulatorPanel (`web/src/components/simulator-panel.tsx`): IncomeSlider, PresetChips, KpiCards, ReconciliationStrip, BracketBar, zero-income state.
- [x] 12. Simulator tests: slider and chips update, KPI values, bar segments, zero-income.
- [x] 13. CopilotDock (`web/src/components/copilot-dock.tsx` and children): MessageFeed, MessageBubble, ToolCallTrace (collapsible), CitationPill, SuggestedPrompts, ChatComposer, ResetButton.
- [x] 14. Copilot tests: send, tool trace expand, citation -> onCite, unanswerable reply (no pills, input enabled), reset.
- [x] 15. Integration tests (`web/src/test/integration.test.tsx`): mocked fetch, full flow upload -> table -> slider -> chat -> compare; the only fetch target is the configured API base.
- [x] 16. Accessibility tests (`web/src/test/a11y.test.tsx`): axe on each main state with zero serious/critical violations; keyboard-only path for the slider, table row focus and chat.
- [x] 17. Project wiring and record: `make check` includes the web stages (prettier, eslint, tsc, vitest, build), `code-summary.md`, `traceability.json`, `source-manifest.json`.

## Assumptions

- Step 1 places the Next.js app in `web/` (the root already holds the Python packages and their tooling); nothing upstream names a folder, but one is needed.
- Step 2 adds `api-types.ts` generated from Contract 2; it is generated, not hand-written, and committed for offline builds.
- Step 5 adds a `Retry-After` fallback of 1 s because Contract 2 does not declare that header.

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
