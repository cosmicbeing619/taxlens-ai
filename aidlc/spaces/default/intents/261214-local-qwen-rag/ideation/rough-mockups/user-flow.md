# User Flow — TaxLens AI

## Upstream Inputs

- `intent-statement` — problem statement, target customer, success metrics [desc]
- `scope-document` — MVP scope, boundary, success metrics [desc]
- `intent-backlog` — MoSCoW-prioritized capabilities, dependency chain [desc]

## Core User Flow (Happy Path)

Confirmed in Q2: Upload/load → extract slabs → simulate tax → Q&A with citations → YoY compare. [desc][Q2]

```
START
  |
  v
+-----------+      +---------------+      +-------------+      +------------+      +-------+
| Load Sample |---->| Extract       |---->| Simulate    |---->| Copilot Q&A |---->|   End   |
|   Docs    |      |   Slabs       |      |   Tax       |      | + Citations |      |       |
| or Upload |      |               |      |             |      |             |      |       |
|   PDF     |      +-------------+ |      +-------------+      +-------------+      +-------+
+-----------+      |             |                                        ^
                   |  PDF Pre-   |                                        |
                   +-- Parser -> +----------------------------------------+
                   |  Qwen JSON  |
                   +-------------+
```

## Detailed Flow Steps

### Step 1: Entry (Load Sample or Upload PDF)

The user lands on the TaxLens AI workspace. They can either:
- Click **"Load Sample Docs"** to immediately explore with pre-bundled IRS Rev. Proc. 2024-40 and 2025-32 documents [desc][Q2]
- Click **+ Upload PDF** to upload their own tax document [desc]

### Step 2: Slab Extraction

The deterministic PDF table pre-parser (pdfplumber/Docling) extracts clean Markdown tables from the uploaded PDF. Qwen then performs JSON schema extraction on the structured Markdown, producing TaxYearSchema JSON with page/table provenance. [desc][MB-1][MB-2]

**Invariant check:** Numeric accuracy is validated on all extracted thresholds and rates. [desc][MB-2]

### Step 3: Tax Simulation

The user adjusts the gross income slider (or clicks a quick preset chip: $65k, $120k, $210k, $350k). The `calculate_tax()` deterministic tool computes:
- Total estimated tax liability
- Effective tax rate (%)
- Marginal tax bracket (%)
- Bracket-by-bracket fill amounts [desc][MB-3]

The stacked bar chart updates live to show how income fills each bracket. [desc]

### Step 4: Grounded Q&A with Citations

The user asks the copilot a question (e.g., "How much tax do I pay on $142,500?"). The copilot:
- Invokes `calculate_tax()` for all math — zero LLM arithmetic [desc][MB-3]
- Retrieves relevant document chunks via local vector search [desc][MB-6]
- Returns an answer with clickable citation pills ([Doc Year, Page X]) [desc][MB-5]

Clicking a citation pill scrolls to and highlights the corresponding slab row in the left pane. [assumption]

### Step 5: Year-over-Year Comparison

When two tax years are loaded, the user can toggle to **Compare YoY** mode to see bracket threshold shifts and deduction deltas between years. [desc][MB-10]

## State Transitions

| From | To | Trigger |
|------|-----|---------|
| Start | Load Sample / Upload PDF | User clicks action button |
| Load Sample / Upload PDF | Extract Slabs | Document ingestion completes |
| Extract Slabs | Simulate Tax | Slabs displayed, slider active |
| Simulate Tax | Copilot Q&A | User submits chat question |
| Copilot Q&A | YoY Compare | User toggles Compare mode |

## Error & Empty States

- **No documents loaded:** Copilot dock shows "No documents indexed — load sample docs or upload a PDF"
- **Extraction failure:** Error message shown in slab table area with retry option
- **Zero taxable income:** Simulator shows "No taxable income yet — standard deduction covers the first $15,000"
- **Query not answerable:** Copilot explicitly states the information is not present in the provided records [desc]

## Accessibility Notes (per screen)

| Screen | Heading Level | Landmark Regions | Keyboard Entry Point |
|--------|--------------|------------------|---------------------|
| Split-pane workspace | h1 | header, main, nav | Tax year selector |
| KPI Cards | h2 | main | First KPI value |
| Simulator | h2 | main | Income slider |
| Slab Table | h2 | main | First data row |
| Copilot Chat | h2 | complementary | Input field |

All screens are WCAG 2.1 AA compliant: keyboard navigable, ARIA labels, focus-visible indicators, reduced motion support. [desc][Q6]

## Assumptions & Open Questions

None.
