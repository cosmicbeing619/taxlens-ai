# Accessibility Checklist - TaxLens AI

Target: WCAG 2.1 AA (NFR4). Each item names how it is verified; automated checks are backed by a manual pass.

## Perceivable

- [ ] 1.1.1 Non-text content: logo and icons are decorative (`aria-hidden`) or named; citation pills have text labels.
- [ ] 1.3.1 Info and relationships: semantic header/main/complementary landmarks; table uses `caption`, `th scope="col"`, totals in `tfoot`.
- [ ] 1.3.2 Meaningful sequence: DOM order navbar -> canvas -> dock matches visual order.
- [ ] 1.4.1 Use of color: marginal row also carries the "YOU ARE HERE" text pill; deltas carry +/- signs, not color alone.
- [ ] 1.4.3 Contrast (minimum): body text #0F172A on #FFFFFF; cobalt #2563EB on white for large/bold only where >=3:1; citation pill text passes 4.5:1 on #EFF6FF.
- [ ] 1.4.4 Resize text: layout holds at 200% zoom (stacked at <900px CSS width).
- [ ] 1.4.10 Reflow: no horizontal scrolling at 320px width except the intended table card overflow.
- [ ] 1.4.12 Text spacing: no clipping with increased line height/letter spacing.

## Operable

- [ ] 2.1.1 Keyboard: slider, chips, toggles, citation pills, tool-trace disclosure, chat input, reset and upload are all operable.
- [ ] 2.1.2 No keyboard trap: tool-trace and chat have no traps.
- [ ] 2.4.1 Bypass blocks: skip link to main content.
- [ ] 2.4.3 Focus order: navbar -> simulator -> table -> dock.
- [ ] 2.4.5 Multiple ways: navbar segments + chips reach the same states.
- [ ] 2.4.7 Focus visible: cobalt ring at 2px offset on every interactive element.
- [ ] 2.5.3 Label in name: visible labels match accessible names ("Load Sample Docs", "+ Upload PDF").

## Understandable

- [ ] 3.1.1 Language of page: `lang="en"`.
- [ ] 3.2.1 On focus: no context change on focus alone.
- [ ] 3.3.1 Error identification: extraction refusals name the failure (corrupt, encrypted, no tables, unknown year) and the next action.
- [ ] 3.3.2 Labels or instructions: input placeholder plus hidden label.

## Robust

- [ ] 4.1.1 Parsing: no duplicate IDs (table rows keyed by rate).
- [ ] 4.1.2 Name, role, value: `aria-pressed` toggles, `aria-expanded` disclosures, `aria-valuetext` slider.

## Dynamic behavior (Q6)

- [ ] `aria-live="polite"` on KPI values, the reconciliation strip, and the chat feed.
- [ ] After a citation click: focus moves to the highlighted slab row (`tabindex="-1"`), flash ~2.2s.
- [ ] `prefers-reduced-motion: reduce` disables the row flash and typing animation.
- [ ] Toast is `role="status"`.

## Screen-by-screen spot checks

| Screen | Check |
|---|---|
| Workspace | Landmarks: header, main, complementary dock; h1 "TaxLens AI", h2 per card |
| KPI cards | Live region announces updated figures |
| Simulator | Slider aria-valuetext updates; chips aria-pressed |
| Slab table | Header associations; marginal row announced by text |
| Copilot | Feed live region; citation buttons named "Source: <doc>, page N" |
| Empty/error | Message is focusable and announced; disabled controls communicated |

## Verification method

1. Automated: axe-core pass on each screen (0 violations at serious/critical level required).
2. Manual: keyboard-only walkthrough of every story's happy path + error state, screen-reader spot check (NVDA or VoiceOver), and reduced-motion check.
3. Recorded in the stage checklist at each release gate.

## Assumptions & Open Questions

- Screen-reader verification uses NVDA on Windows or VoiceOver on macOS, whichever the evaluator machine provides.
