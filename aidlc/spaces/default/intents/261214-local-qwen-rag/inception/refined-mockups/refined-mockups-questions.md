# Refined Mockups Questions

## Q1. [designer] How do we build the component library?
Context: The vision names shadcn/ui; the mockup is plain Tailwind. The choice affects fidelity and speed.

A. shadcn/ui primitives for interactive widgets (dialog, tooltip, tabs) restyled to the mockup tokens, hand-built Tailwind for the rest
B. Pure Tailwind, porting the mockup's exact markup structure component by component
C. A third-party fintech UI kit
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q2. [designer] Which interaction patterns are needed?
Context: The mockup shows inline everything: no modals, a collapsible tool-call trace, a flashing table row on citation click, and a slider.

A. All inline (no modals): collapsible tool trace, citation-click scroll + flash highlight, slider + chips, segmented nav toggles
B. Add a modal for PDF upload
C. Add a drawer for bracket details
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q3. [designer] What loading states must each screen handle?
Context: Ingestion has a 15 s budget, so loading states are visible, not theoretical.

A. Skeleton placeholders for KPI cards and the slab table, an inline "Indexing <file>" progress line in chat, and disabled controls while extraction runs
B. A single full-screen spinner while extracting
C. No explicit loading states; the UI just waits
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q4. [designer] How should the partial-schema confidence indicator look?
Context: FR1.6 requires a visible confidence flag when extraction is best-effort.

A. An amber badge in the table header ("Partial extraction") plus a per-row dot on rows missing fields
B. A toast notification only
C. An amber border on the whole table card
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q5. [designer] What responsive breakpoints should the refined mockups specify?
Context: The mockup already collapses nav labels at 1180px and stacks the panes at 900px.

A. Keep the mockup's: nav labels hide at 1180px, split-pane stacks at 900px, everything remains keyboard-usable
B. Desktop only (no responsive behavior)
C. Add a tablet breakpoint at 1024px
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q6. [designer] What accessibility behaviors need explicit specification?
Context: WCAG 2.1 AA is affirmed; beyond contrast and keyboard order, dynamic updates need ARIA.

A. aria-live="polite" on KPI/reconciliation updates and the chat feed; focus moves to the highlighted row after a citation click; aria-pressed on toggles; prefers-reduced-motion disables the flash
B. Standard semantics only (labels, focus outlines); no live regions
C. Full audit with axe before each release
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
