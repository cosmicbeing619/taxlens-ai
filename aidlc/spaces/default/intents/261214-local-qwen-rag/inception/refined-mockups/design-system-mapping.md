# Design System Mapping - TaxLens AI

The design system is the `mockup.html` visual language, ported onto shadcn/ui primitives restyled to its tokens (Q1). This mapping is the single source for token names used in code.

## Design Tokens

### Color

| Token | Value | Role |
|---|---|---|
| --bg | #F8FAFC | App background |
| --card | #FFFFFF | Elevated cards, dock |
| --border | #E2E8F0 | 1px card/table borders |
| --ink | #0F172A | Primary text, logo block |
| --muted | #64748B | Secondary text |
| --muted-2 | #94A3B8 | Labels, placeholders, captions |
| --blue | #2563EB | Active segment, citations, primary button, marginal row |
| --blue-hover | #1D4ED8 | Primary hover |
| --blue-soft | #EFF6FF | Citation pill bg, active chip bg |
| --blue-border | #BFDBFE | Citation pill border |
| --emerald | #059669 | Verified, positive deltas |
| --emerald-soft | #ECFDF5 | Verified badge bg |
| --emerald-border | #A7F3D0 | Verified badge border |
| --amber | #D97706 | Tool-call lightning, partial-extraction warning |
| --amber-soft | #FFFBEB | Partial-extraction badge bg |
| --red | #DC2626 | Negative delta chip |

### Typography

| Token | Value | Role |
|---|---|---|
| --font-sans | Inter, ui-sans-serif, system-ui | Everything except figures |
| --font-mono | JetBrains Mono, ui-monospace | Numeric/table figures, tool JSON |
| --num | font-variant-numeric: tabular-nums lining-nums | Every percentage, currency amount, table column |

Scale: 10px uppercase labels (letter-spacing .05em), 11-12.5px captions/tables, 13.5px body/chat, 14.5px card titles, 20px page title, 30-32px KPI values.

### Shape, Spacing, Elevation

| Token | Value | Role |
|---|---|---|
| --radius-sm | 6px | Buttons, chips inside segments |
| --radius-md | 9-10px | Buttons, inputs, toasts |
| --radius-lg | 12px | Cards, dock inputs |
| --radius-pill | 999px | Pills, badges, chips |
| --shadow-card | 0 1px 2px rgba(15,23,42,.04) | Cards |
| --shadow-raise | 0 1px 3px rgba(15,23,42,.12) | Active segment |
| Spacing | 4px base grid; card padding 16-20px; pane padding 20-22px | Layout rhythm |

## Component Mapping (shadcn/ui primitives -> mockup-styled components)

| Mockup element | shadcn/ui primitive | Restyle notes |
|---|---|---|
| Navbar segmented toggles | Toggle Group | White active pill, shadow-raise, aria-pressed |
| Primary / secondary buttons | Button | Cobalt primary; white bordered secondary |
| Slab table | Table | Sticky header row #F8FAFC, uppercase 10px th |
| Citation pill | Badge as button | --blue-soft bg, --blue-border, 999px radius |
| Tool-call trace | Collapsible | Header button + code block (#0F172A bg, #A5F3FC text) |
| Chat bubbles | (plain divs) | User: cobalt, white text, radius 14/4; AI: #F8FAFC bordered |
| Chat input | Input + Button | 12px radius row, focus ring rgba(37,99,235,.14) |
| Income slider | Slider | Custom track/thumb matching mockup gradients |
| Toast | Toast (Sonner-style) | Ink bg, white text, emerald check icon |
| Verified / partial badges | Badge | Emerald or amber soft variants |
| Suggested prompts | Button (chip) | #F8FAFC bg, hover soft blue |

## Iconography (Lucide)

scan-search (logo), folder-open (sample), badge-check (verified), shield-check (table verified), percent / layers / receipt-text (KPIs), sliders-horizontal (simulator), table-2 (table), sparkles (copilot), file-text (citation), chevron-down (disclosure), arrow-up (send), rotate-ccw (reset), zap (tool call), check-circle-2 (toast).

## Layout Grid

- Navbar: 56px fixed height, flex row with gaps, actions pinned right.
- Split: height calc(100dvh - 56px); left 60% scrollable; right 40% flex column with the messages area scrolling and the composer fixed at the bottom.
- Cards: 12px radius, 1px --border, --shadow-card; simulator and table stacked with 14px gaps; KPI row is a 3-column grid.

## Assumptions & Open Questions

None.
