# Refined Mockups - TaxLens AI

## Upstream Inputs

- `wireframes` - the 8-screen ASCII wireframe set (split-pane, KPIs, simulator, slab table, copilot, empty, error, zero income)
- `user-flow` - the happy path and error/empty states
- `stories` - US1.1-US7.1 with Given/When/Then acceptance criteria
- `requirements` - FR1-FR7, NFR1-NFR7
- `team-practices` - testing posture, code style, local-only deployment

## Fidelity Notes

Mid-to-high fidelity: exact tokens, component structure and all states are specified here; pixel-exact styling follows `mockup.html`, the authoritative visual reference. Diagrams are plain ASCII.

## Screen 1 - Split-Pane Workspace (US6.1)

```
+---------------------------------------------------------------------------+
| [logo] TaxLens AI  [v1.0 Fintech Workspace]  Tax year: [Uploaded|Prior|   |
| Compare]   Filing: [Single|Married Joint|HOH]   [Load Sample] [+ Upload]   |
+---------------------------------------------------------------------------+
| LEFT CANVAS 60%                            | RIGHT COPILOT DOCK 40%       |
| [KPI: Effective Rate] [KPI: Marginal]      | Grounded Tax Copilot        |
| [KPI: Estimated Tax]                      | [dot] Calculator Tool Active |
| [Interactive Simulator card]              | - 2 Docs Indexed            |
|   $120,000  slider [------------o------]  | +-------------------------+ |
|   chips [$65k][$120k][$210k][$350k]        | | chat message feed       | |
|   Gross - Deduction = Taxable             | | (user / ai bubbles,     | |
|   [stacked bar][legend]                   | |  tool traces, citations)| |
| [Slab Table card]                         | +-------------------------+ |
|   Tax Rate | Bracket | In bucket | Owed | | [suggested prompt chips]    |
|   10% ... 22% (YOU ARE HERE) ...           | | [input bar............][>]| |
|   [Verified extraction badge]             | | grounded disclaimer       | |
+---------------------------------------------------------------------------+
```

States:
- **Loading**: KPI cards and slab table show skeletons; chat shows an "Indexing <file>" line; controls disabled. [Q3]
- **Empty**: Screen 6 of the wireframes - "No documents loaded" + Load Sample / Upload buttons; chat input disabled.
- **Error**: Screen 7 - "[ERROR] Slab extraction failed" with Retry / Upload Another; chat says it cannot answer yet.
- **Success**: full dashboard as above.
- **Partial**: amber "Partial extraction" badge in the slab table header plus a per-row dot on rows missing fields. [Q4]

## Screen 2 - KPI Cards (US4.1)

```
+----------------+------------------+----------------------+
| EFFECTIVE RATE | MARGINAL BRACKET | ESTIMATED TOTAL TAX  |
| 14.8%          | 22.0%            | $17,760  (+delta)    |
| of $120,000    | on your next $1  | Standard Deduction   |
|                |                  | $15,000              |
+----------------+------------------+----------------------+
```

- Values use tabular-nums. [FR6.2]
- `aria-live="polite"` announces updates. [Q6]
- Delta chip appears only in Compare YoY mode, emerald when tax drops, red when it rises.

## Screen 3 - Simulator (US4.1)

- Slider $0-$500,000, step $1,000, `aria-valuetext` set to the dollar figure.
- Chips set the slider; the active chip is `aria-pressed`.
- Stacked bar segments: deduction (hatched) then one per filled bracket, each labeled rate%, tooltip with dollars.
- Reconciliation strip: Gross - Deduction = Taxable; take-home after tax at the right.
- Zero-income state: "No taxable income yet - standard deduction covers the first $15,000." [FR6.4]

## Screen 4 - Slab Table (US2.1, US3.1)

```
+----------+-------------------+------------+----------+-----------+-----------+
| RATE     | INCOME BRACKET    | IN BUCKET  | TAX OWED | YOY DELTA | PROVENANCE|
+----------+-------------------+------------+----------+-----------+-----------+
| 10%      | $0 - $12,000      | $12,000    | $1,200   | +$325     | p.4 [badge]
| 12%      | $12,000-$51,000   | $39,000    | $4,680   | -         | p.4 [badge]
| 22% HERE | $51,000-$115,000  | $54,000    | $11,880  | -         | p.4 [badge]
| ...      35% | 37% (unbounded)  |            |          |           |           |
+----------+-------------------+------------+----------+-----------+-----------+
| TOTAL    |                   | $105,000   | $17,760  | -         | 2 docs    |
+----------+-------------------+------------+----------+-----------+-----------+
```

- "YOU ARE HERE" pill on the marginal bracket row; that row has a cobalt tint.
- Compare YoY: bracket column shows prior -> uploaded with the prior struck through.
- Provenance cell: "p. N, Table T" + verified badge.
- Mobile (<900px): each row becomes a stacked card with `data-label` prefixes.

## Screen 5 - Copilot Dock (US5.1)

```
+---------------------------------------------+
| Grounded Tax Copilot   [dot] Calculator      |
|                        Tool Active - 2 Docs |
+---------------------------------------------+
| [user bubble] What's the tax on $120,000?    |
| [ai bubble]                                 |
|   + Tool call: calculate_tax(120000,         |
|   |  single, detected)              [chev]   |
|   |  { json result }  (collapsed by default) |
|   On $120,000 gross ... $17,760 (14.8%)      |
|   [2025, p. 4] [2025, p. 4]                  |
| [suggested: What if I earn $210,000?]        |
| [input..................................][>] |
| Answers grounded in indexed docs ...         |
+---------------------------------------------+
```

- Citation pills are buttons; clicking scrolls the slab table row into view, flashes it, and moves focus to it. [Q2][Q6]
- Tool trace is a disclosure button (`aria-expanded`) with the JSON pre block.
- Reset control in the dock header clears the conversation.

## Screen 6 - Upload / Ingestion States (US1.1)

- Idle: "+ Upload PDF" opens the native file picker (hidden input, `accept="application/pdf,.pdf"`).
- Uploading: inline progress line in chat "Indexing <file> - extracting tables...".
- Refused: chat/table message naming the failure (corrupt, encrypted, no tables, unrecognized year) and the next action. [FR1.5]
- Cap reached (5th document): message "Document limit reached (4). Remove one to add another." [Q4 of requirements: 4-doc cap]

## Screen 7 - Compare YoY Mode (US3.1, US4.1)

- Navbar "Compare YoY" pressed: KPIs show uploaded-year values with prior-year delta chip; table bracket column shows prior -> uploaded; footer shows tax delta.
- One year loaded: "Compare YoY" is disabled with tooltip "Load a second year to compare".

## Screen 8 - Responsive (US6.1)

- >=1180px: full navbar.
- 900-1180px: nav labels hidden.
- <900px: single column - navbar, canvas, copilot; charts and tables stack; table becomes cards.

## Assumptions & Open Questions

- Screens reference the mockup's sample values ($120,000 gross, $15,000 deduction, $105,000 taxable, $17,760 tax, 14.8% effective, 22% marginal) purely as illustrative defaults.
