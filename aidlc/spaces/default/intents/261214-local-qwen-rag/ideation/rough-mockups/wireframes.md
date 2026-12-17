# Wireframes - TaxLens AI

## Upstream Inputs

- `intent-statement` - problem statement, target customer, success metrics [desc]
- `scope-document` - MVP scope, boundary, success metrics, constraints [desc]
- `intent-backlog` - MoSCoW-prioritized capabilities, dependency chain [desc]

## Visual System (from @mockup.html)

The design system is defined by @mockup.html and confirmed in Q4:

- Background: #F8FAFC (app bg), #FFFFFF (elevated cards)
- Borders: #E2E8F0 (1px)
- Ink: #0F172A (primary slate), #64748B (muted)
- Accents: #059669 (emerald, verified/positive), #2563EB (cobalt, active/citations)
- Typography: Inter (body), JetBrains Mono (mono/numeric), font-variant-numeric: tabular-nums on all percentages and currency
- Icons: Lucide
- Framework: Tailwind CSS

## Screen 1: Split-Pane Workspace (Root)

```
+-------------------------------------------------------------------------------------+
| TaxLens AI  [v1.0 Fintech Workspace]  [Tax Year: Uploaded|Prior|Compare]           |
|                  [Single|Married Joint|HOH]    [Load Sample] [+ Upload PDF]         |
+-------------------------------------------------------------------------------------+
|                                                                                     |
|  LEFT CANVAS (60%)                          |  RIGHT COPILOT DOCK (40%)             |
|  +---------------------------------------+  |  +---------------------------------+  |
|  |  Extracted Tax Slabs                  |  |  |  Grounded Tax Copilot           |  |
|  |                                       |  |  |  Calculator Tool Active         |  |
|  |  [KPI Cards: Effective Rate, Marginal |  |  |  - 2 Docs Indexed               |  |
|  |   Estimated Tax]                      |  |  |                                 |  |
|  |                                       |  |  |  [Chat Messages]                |  |
|  |  [Interactive Simulator]              |  |  |                                 |  |
|  |  [Slider $0-$500k | Quick Chips]      |  |  |  [Input Bar]                    |  |
|  |                                       |  |  |                                 |  |
|  |  [Stacked Bar: Bracket Fill]          |  |  |                                 |  |
|  |                                       |  |  |                                 |  |
|  |  [Slab Table: Rate | Bracket | Tax    |  |  |                                 |  |
|  |   Owed | YoY Delta | Provenance]     |  |  |                                 |  |
|  |                                       |  |  |                                 |  |
|  +---------------------------------------+  |  +---------------------------------+  |
|                                                                                     |
+-------------------------------------------------------------------------------------+
```

Accessibility note: Heading level h1 (TaxLens AI), landmark regions: header (navbar), main (canvas + dock), nav (tax year/filing status segments), keyboard entry point: navbar tax year selector.

## Screen 2: KPI Cards Row

```
+--------------+----------------+------------------+
|Effective Rate|Marginal Bracket|Estimated Tax     |
|14.8%         |22.0%           |$17,760           |
|of $120,000   |on next $1      |Std Deduct: $15k  |
+--------------+----------------+------------------+
```

Accessibility note: Heading level h2 (section label), landmark region: main, keyboard entry point: first KPI card value.

## Screen 3: Interactive Tax Simulator

```
+-------------------------------------------+
| Interactive Tax Simulator                 |
| Drag the slider - KPIs recalculate live   |
|                                           |
| Gross Annual Income: $120,000 [========]  |
|                                           |
| [ $65k ] [ $120k* ] [ $210k ] [ $350k ]   |
|                                           |
| Gross $120,000 - Ded $15,000 = Taxable    |
|                                $105,000   |
|                                           |
| Take-home after tax: $102,240             |
|                                           |
| [Stacked Bar: Deduction | 10% | 12% |     |
|  22% | 24% | 32% | 35% | 37%]            |
+-------------------------------------------+
```

Accessibility note: Heading level h2, landmark region: main, keyboard entry point: income slider (tab-stop, aria-valuetext).

## Screen 4: Extracted Tax Slabs Table

```
+---------+-----------------+---------------+----------+-------------+------------+
|Tax Rate |Income Bracket   |Taxable in     |Tax Owed  |YoY Delta    |Provenance  |
|         |                 |Bucket         |          |             |            |
+---------+-----------------+---------------+----------+-------------+------------+
|10%      |$0 - $12,000     |$12,000        |$1,200    |+$325        |p.4 [V]     |
|12%      |$12,000-$51,000  |$39,000        |$4,680    |-            |p.4 [V]     |
|22%   |$51,000-$115,000 |$54,000        |$11,880   |-            |p.4 [V]     |
+---------+-----------------+---------------+----------+-------------+------------+
                                     Total: $105,000  $17,760  -         2 docs
```

Accessibility note: Heading level h2, landmark region: main, keyboard entry point: first data row, provenance pills are clickable citation links.

## Screen 5: Grounded Tax Copilot (Chat)

```
+-------------------------------------------+
| Grounded Tax Copilot  [- 2 Docs Indexed]  |
+-------------------------------------------+
|                                           |
|  [User] What's the tax on $120,000?       |
|                                           |
|  [AI] * calculate_tax(120000,            |
|      single, detected)                    |
|                                           |
|  On $120,000 gross, after $15,000         |
|  standard deduction, taxable is           |
|  $105,000. Total tax $17,760 (14.8%)      |
|  [2025, p. 4] [2025, p. 4]                |
|                                           |
|  [Try: "what if I earn $210,000?"]        |
|                                           |
|  +-------------------------------------+  |
|  | Ask about brackets, deductions...   |  |
|  +-------------------------------------+  |
+-------------------------------------------+
```

Accessibility note: Heading level h2, landmark region: complementary (dock), keyboard entry point: input field, citation pills are focusable buttons.

## Screen 6: Empty State - No Documents Loaded

```
+-------------------------------------------+
| Left Canvas - Slab Table                  |
+-------------------------------------------+
|                                           |
|  No documents loaded.                     |
|                                           |
|  Click "Load Sample Docs" to explore      |
|  with pre-bundled IRS Rev. Proc.          |
|  2024-40 and 2025-32, or upload your      |
|  own tax PDF.                             |
|                                           |
|  [Load Sample Docs] [+ Upload PDF]        |
|                                           |
+-------------------------------------------+

+-------------------------------------------+
| Right Dock - Copilot                      |
+-------------------------------------------+
|                                           |
|  No documents indexed.                    |
|                                           |
|  Load sample docs or upload a PDF to      |
|  start asking questions.                  |
|                                           |
|  [Input Bar (disabled)]                   |
|                                           |
+-------------------------------------------+
```

Accessibility note: Heading level h2, landmark region: main/complementary, keyboard entry point: Load Sample Docs button.

## Screen 7: Error State - Extraction Failure

```
+-------------------------------------------+
| Left Canvas - Slab Table                  |
+-------------------------------------------+
|                                           |
|  [ERROR] Slab extraction failed.          |
|                                           |
|  The PDF table pre-parser could not       |
|  extract structured tables from this      |
|  document.                                |
|                                           |
|  [Retry Extraction] [Upload Another PDF]  |
|                                           |
+-------------------------------------------+

+-------------------------------------------+
| Right Dock - Copilot                      |
+-------------------------------------------+
|                                           |
|  I can't answer tax questions until       |
|  slabs are successfully extracted.        |
|                                           |
|  Please fix the extraction error above.   |
|                                           |
|  [Input Bar (disabled)]                   |
|                                           |
+-------------------------------------------+
```

Accessibility note: Heading level h2, landmark region: main/complementary, keyboard entry point: Retry Extraction button.

## Screen 8: Zero Taxable Income State

```
+-------------------------------------------+
| Interactive Tax Simulator                 |
+-------------------------------------------+
|                                           |
|  Gross Annual Income: $10,000 [==]        |
|                                           |
|  No taxable income yet - standard         |
|  deduction covers the first $15,000.      |
|                                           |
|  [Stacked Bar: Deduction (full width)]    |
|                                           |
+-------------------------------------------+

+-------------------------------------------+
| KPI Cards                                 |
+-------------------------------------------+
|                                           |
|  Effective Rate: 0.0%                     |
|  Marginal Bracket: 0%                     |
|  Estimated Tax: $0                        |
|                                           |
+-------------------------------------------+
```

Accessibility note: Heading level h2, landmark region: main, keyboard entry point: income slider.

## Responsive Behavior (Below 900px)

The split-pane collapses to a stacked single-column layout: navbar → left canvas content (KPIs, simulator, slab table) → right copilot dock content. All interactive elements remain keyboard accessible. [desc][Q5]

## Assumptions & Open Questions

- Interactive Citation Highlighting: Clicking an inline citation pill in the Copilot dock must smoothly scroll to and briefly highlight the corresponding slab row or footnote source in the left pane, just as demonstrated in @mockup.html.
