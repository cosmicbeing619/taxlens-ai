# Interaction Specification - TaxLens AI

Component-level specifications in the component-spec-template format. All interactions are inline (no modals). [Q2]

## IncomeSlider

| Field | Value |
|---|---|
| Component | IncomeSlider |
| Description | Range input driving live tax simulation ($0-$500,000, step $1,000) |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Thumb at current income, track filled to value | page load |
| hover | Thumb scales 1.12 | mouseover |
| focus | Cobalt focus-visible ring | Tab key |
| disabled | No slabs loaded | empty/error state |
| loading | Slabs refreshing | extraction in progress |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| value | number | yes | 120000 | Current gross income |
| min / max / step | number | yes | 0 / 500000 / 1000 | Range bounds |
| onChange | function | yes | — | Fires on every input event |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full width, same behavior |
| tablet (768-1024px) | Full width |
| desktop (>1024px) | Full width within simulator card |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | native `input[type=range]` |
| Keyboard interaction | Arrow keys +/- step, Home/End to bounds |
| Label / aria-label | Visible label "Gross annual income"; aria-valuetext "$120,000" |
| Contrast ratio | Track fill #2563EB on #E2E8F0 (>=3:1) |
| Screen reader | Announces value text on change |
| Focus management | Retains focus while value updates |

## CitationPill

| Field | Value |
|---|---|
| Component | CitationPill |
| Description | Inline [Doc Year, Page X] button that reveals the source row |
| Category | navigation |

### States

| State | Description | Trigger |
|---|---|---|
| default | Cobalt-tinted pill, file icon + text | render |
| hover | Darker blue fill | mouseover |
| focus | Cobalt ring | Tab key |
| target-flash | Source row highlights ~2.2s | click |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| year | string | yes | — | Document tax year |
| page | number | yes | — | Source page |
| targetRowId | string | yes | — | Slab row to reveal |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Same; scrolls the stacked card into view |
| desktop (>1024px) | Scrolls the row within the canvas |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | button |
| Keyboard interaction | Enter/Space activates |
| Label / aria-label | "Source: 2025 revenue procedure, page 4" |
| Contrast ratio | #2563EB on #EFF6FF >= 4.5:1 |
| Screen reader | "Source IRS Rev. Proc, page 4" |
| Focus management | On activate: scroll target row into view and move focus to it |

## ToolCallTrace

| Field | Value |
|---|---|
| Component | ToolCallTrace |
| Description | Collapsible tool invocation with arguments and JSON result |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| collapsed | Header with lightning icon, name/args, chevron down | default |
| expanded | JSON pre block visible, chevron rotated | click/Enter |
| focus | Ring on header button | Tab key |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| name | string | yes | calculate_tax | Tool name |
| args | string | yes | — | Rendered argument summary |
| result | object | yes | — | JSON result pretty-printed |
| defaultOpen | boolean | no | false | Initial disclosure state |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full width, pre scrolls horizontally |
| desktop (>1024px) | Full width of bubble |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | button with aria-expanded on header |
| Keyboard interaction | Enter/Space toggles |
| Label / aria-label | "Tool call calculate_tax - show details" |
| Contrast ratio | #475569 on #FFFFFF >= 4.5:1 |
| Screen reader | Announces expanded/collapsed |
| Focus management | Focus stays on the header button |

## ChatComposer

| Field | Value |
|---|---|
| Component | ChatComposer |
| Description | Copilot input row with send button and suggested prompts |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Placeholder "Ask about brackets, deductions, YoY changes..." | render |
| focus-within | Cobalt border + soft ring | input focus |
| disabled | No documents indexed | empty/error state |
| pending | Send disabled while the answer computes | submit |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| onSubmit | function | yes | — | Receives the message text |
| disabled | boolean | no | false | Blocks input |
| suggestions | string[] | no | [] | Starter prompt chips |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Fixed at bottom of the dock, safe-area padding |
| desktop (>1024px) | Fixed at bottom of the dock |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | form + input + button |
| Keyboard interaction | Enter submits; Shift+Enter not needed (single-line) |
| Label / aria-label | Hidden label "Ask the tax copilot"; send button aria-label "Send message" |
| Contrast ratio | Placeholder #94A3B8 on #FFFFFF (informational text 4.5:1 target) |
| Screen reader | Feed is aria-live polite; new answers announced |
| Focus management | Input keeps focus after submit |

## SlabTable

| Field | Value |
|---|---|
| Component | SlabTable |
| Description | Extracted slabs with rate, bracket, in-bucket, owed, YoY delta and provenance |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| loading | Skeleton rows | extraction running |
| empty | "No documents loaded" panel | no slabs |
| error | Error panel with retry | extraction failed |
| partial | Amber header badge + per-row dots | best-effort extraction [Q4] |
| success | Full rows with total footer | slabs persisted |
| marginal-row | Cobalt-tinted row with YOU ARE HERE pill | income inside that bracket |
| row-flash | Brief highlight | citation click |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| slabs | object[] | yes | — | Per-bracket data |
| year | string | yes | uploaded | Which year |
| compare | boolean | no | false | Show prior -> uploaded deltas |
| confidence | string | no | full | full or partial |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Rows become stacked cards with data-label prefixes |
| tablet (768-1024px) | Table scrolls horizontally |
| desktop (>1024px) | Full 6-column table |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | table with caption and scope=col headers |
| Keyboard interaction | Rows reachable via citation-driven focus (tabindex=-1) |
| Label / aria-label | Caption "Extracted tax slabs, uploaded year, single filer" |
| Contrast ratio | Text #0F172A on #FFFFFF; muted cells #94A3B8 only for em-dash placeholders |
| Screen reader | Row headers read rate and bracket |
| Focus management | Citation click moves focus to the flashed row |

## KpiCard

| Field | Value |
|---|---|
| Component | KpiCard |
| Description | One headline figure with label and sub-line |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| default | Label, big value, sub-line | render |
| loading | Skeleton block | extraction running |
| updated | Polite live-region announcement | value change |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| label | string | yes | — | Uppercase label |
| value | string | yes | — | Formatted figure |
| sub | string | no | — | Supporting line |
| delta | object | no | — | Signed chip (compare mode) |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Stacked full width |
| tablet (768-1024px) | 1-2 per row |
| desktop (>1024px) | 3 per row |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | group with aria-label |
| Keyboard interaction | None (static) |
| Label / aria-label | The label text itself |
| Contrast ratio | #0F172A on #FFFFFF >= 4.5:1 |
| Screen reader | aria-live=polite on the value element |
| Focus management | None |

## YearStatusControl

| Field | Value |
|---|---|
| Component | YearStatusControl |
| Description | Navbar segmented toggles for tax year and filing status |
| Category | navigation |

### States

| State | Description | Trigger |
|---|---|---|
| pressed | Active segment white with shadow | selected |
| unpressed | Muted label | not selected |
| disabled | Compare disabled with one year loaded | single year |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| options | string[] | yes | — | Segment labels |
| value | string | yes | — | Selected |
| onChange | function | yes | — | Selection handler |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Toggles wrap; still full labels |
| tablet (900-1180px) | Labels hidden next to nav-label |
| desktop (>1180px) | Full |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | group with aria-label; buttons with aria-pressed |
| Keyboard interaction | Tab into group; Enter/Space toggles |
| Label / aria-label | "Tax year" / "Filing status" group labels |
| Contrast ratio | Active #0F172A on #FFFFFF; inactive #64748B on #F1F5F9 >= 4.5:1 |
| Screen reader | Pressed state announced |
| Focus management | Focus stays on the chosen segment |

## UploadDropzone

| Field | Value |
|---|---|
| Component | UploadDropzone |
| Description | Hidden file input behind the "+ Upload PDF" button |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| idle | Button | render |
| picking | Native picker open | click |
| uploading | Progress line in chat | file chosen |
| refused | Failure message with next action | invalid file |
| cap-reached | "Document limit reached (4)" | 5th file |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| accept | string | no | application/pdf,.pdf | File filter |
| maxBytes | number | no | 10485760 | 10 MB cap |
| maxDocs | number | no | 4 | Document cap |
| onUpload | function | yes | — | Receives the File |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Button spans the navbar action row |
| desktop (>1024px) | Inline button |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | button + hidden input with aria-label "Upload a PDF document" |
| Keyboard interaction | Enter/Space opens the picker |
| Label / aria-label | Visible "+ Upload PDF" |
| Contrast ratio | White on #2563EB >= 4.5:1 |
| Screen reader | Announces the accepted file types |
| Focus management | Returns to the button after the picker closes |
