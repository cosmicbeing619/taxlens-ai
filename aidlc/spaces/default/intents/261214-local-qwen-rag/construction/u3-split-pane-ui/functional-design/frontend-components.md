# Frontend Components - u3-split-pane-ui

Upstream: `mockups`, `interaction-spec`, `requirements`, `stories`, `contract-summary`.

## Component Hierarchy

```
WorkspaceShell
├── Navbar
│   ├── BrandMark
│   ├── YearStatusControl      (tax year + filing status, segmented)
│   ├── UploadDropzone         ("+ Upload PDF")
│   └── LoadSampleButton
├── LeftCanvas
│   ├── KpiCards               (3 x KpiCard)
│   ├── SimulatorPanel
│   │   ├── IncomeSlider
│   │   ├── PresetChips
│   │   ├── ReconciliationStrip
│   │   └── BracketBar
│   └── SlabTable
└── CopilotDock
    ├── DocStatusBadge
    ├── ResetButton
    ├── MessageFeed
    │   └── MessageBubble
    │       ├── ToolCallTrace
    │       └── CitationPill[]
    ├── SuggestedPrompts
    └── ChatComposer
```

## Component Contracts

| Component | Props | Local state | API calls |
|---|---|---|---|
| WorkspaceShell | none | year, filingStatus, slabs[], documents, extractionState, income, simResult, priorResult, highlightTarget | GET /slabs |
| Navbar | year, status, onChange, onUpload, onLoadSample, compareEnabled | picker open | POST /documents (delegated) |
| YearStatusControl (one instance per group) | groupLabel, options, value, onChange | none | none |
| UploadDropzone | accept, maxBytes, maxDocs, onUpload, disabled | picking | POST /documents |
| LoadSampleButton | onClick, disabled | none | POST /documents {sample} |
| KpiCards | simResult, priorResult | none | none |
| SimulatorPanel | income, onChange, simResult | debounce timer | POST /simulate |
| IncomeSlider | value, onChange, disabled | none | none |
| PresetChips | value, presets, onPick | none | none |
| ReconciliationStrip | simResult | none | none |
| BracketBar | buckets | none | none |
| SlabTable | slabs, simResult, compare, confidence, warnings, highlightTarget, onFlashDone | flashed row | GET /slabs, GET /diff |
| CopilotDock | disabled, onCite, onReset | messages, pending | POST /chat |
| MessageFeed | messages | none | none |
| MessageBubble | message | none | none |
| ToolCallTrace | name, args, result | expanded | none |
| CitationPill | docYear, page, targetRow, onCite | none | none |
| SuggestedPrompts | prompts, onPick | none | none |
| ChatComposer | disabled, onSubmit | text | none |
| ResetButton | onReset | none | none |

## Interaction Flows

1. Citation: `CitationPill.onCite(targetRow)` -> `CopilotDock` prop `onCite` -> `WorkspaceShell` sets `highlightTarget` -> `SlabTable` effect scrolls the row into view, adds `flash` for 2.2 s, focuses it (`tabindex=-1`), then calls `onFlashDone`; `prefers-reduced-motion` skips the flash.
2. Slider: `IncomeSlider.onChange` updates `income`; 150 ms debounce enqueues `/simulate` on the single-flight queue; the 200 response sets `simResult`, which feeds KpiCards, ReconciliationStrip, BracketBar and SlabTable's marginal row.
3. Year/status: each `YearStatusControl` group updates its own shell field; the queue runs `/slabs` then `/simulate` in sequence; Compare YoY additionally fetches `/diff` into `priorResult` (KPI delta chips read it).
4. Reset: `ResetButton.onReset` -> `CopilotDock` clears messages to the seeded conversation and cancels pending chat state.

## Form Validation

- Chat: non-empty trimmed message; max 4000 chars; Enter submits.
- Upload: `accept="application/pdf,.pdf"`, client-side 10 MB check with a clear message; the server remains authoritative (413/409/429).
- Slider: clamped 0-500000 by the input attributes.

## API Integration Points

- Base URL from `NEXT_PUBLIC_API_BASE` (default http://localhost:8000).
- Typed client generated from Contract 2 (`openapi-typescript`).
- Error handling: every non-2xx renders the envelope's `message` inline near the control that caused it; 503/504 render the "start Ollama" hint.

## Assumptions & Open Questions

- The four design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
