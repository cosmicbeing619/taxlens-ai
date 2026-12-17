# Functional Specification - u3-split-pane-ui

Stories this Unit implements: US4.1, US6.1, US1.1 (upload button), US3.1 (compare display), US5.1 (citation pills, tool trace), US7.1 (start command).

UI-only Unit: this file is self-contained (no entities.md/rules.md); see `frontend-components.md` for the component-level design. Upstream: `unit-of-work` (U3's definition), `requirements`, `components`.

## Screen and State Model

```
[empty] --load sample / upload--> [loading] --200--> [ready]
   ^                                 |                 |
   |                                 |--refused--> [error] --retry--> [loading]
   |                                 |--model down--> [unavailable] --retry--> [loading]
   |                                 |
   +<------------ reset ------------ [ready] --partial extraction--> [ready+partial badge]
```

- **empty**: no documents; table and dock show the empty panels; chat input disabled.
- **loading**: skeletons in KPIs and table; "Indexing <file>" line in chat; controls disabled.
- **ready**: full dashboard; `partial` adds the amber set-level badge.
- **error**: extraction failed panel with Retry / Upload Another; chat explains it cannot answer.
- **unavailable**: 503/504 message with "Start Ollama and retry".
- **reset**: the dock's Reset returns the chat to its seeded conversation and clears pending state (any state -> ready).

## Workflows

### WF1 - Load documents (US1.1)

1. Click "Load Sample Docs" -> POST /documents {sample: true} -> loading -> on 200, GET /slabs and render; on 422 show the refusal message.
2. Click "+ Upload PDF" -> file picker -> POST /documents multipart -> same states; 413 (too big), 409 ("Document limit reached (4). Remove one to add another.") and 429 mapped to their messages shown beside the upload button.

### WF2 - Simulate (US4.1)

1. Drag the slider or click a chip (shell `income` changes).
2. Debounce 150 ms, then POST /simulate {income, filing_status, tax_year}; the request goes through the single-flight queue (WF5).
3. On 200 store `simResult` in WorkspaceShell state and render KPI values, reconciliation strip, stacked bar and marginal row; on 422 show the message inline under the KPIs.
4. Navbar year/status changes update shell state and re-run /slabs then /simulate in sequence (never concurrently); Compare YoY also calls /diff and supplies `priorResult` for the KPI delta chips.

### WF3 - Chat (US5.1)

1. Type a message or click a suggested prompt -> append user bubble -> POST /chat {message, history: last 4}.
2. Render a typing indicator; on 200 append the answer with the collapsed tool trace and citation pills; on 503/504 show the unavailable hint in the feed; on 429 show "busy, retrying" and retry once after Retry-After.
3. Click a citation pill -> highlight the matching slab row.
4. Reset (dock header) clears the feed back to the seeded conversation.

### WF4 - Display states (US6.1)

- Zero taxable income: simulator shows its message and KPIs read 0.
- Responsive: >=1180 px full navbar; 900-1180 px nav labels hidden; <900 px stacked layout with the table as cards.
- Partial extraction: amber set-level badge and the warnings list in a tooltip (per-row dots are not possible - the contract exposes set-level confidence only).

### WF5 - Single-flight request queue

All API calls pass through one FIFO queue with at most one request in flight (matching the API's concurrency limit). A selection change cancels queued (not in-flight) requests. A 429 reply waits Retry-After (default 1 s) and retries once, then surfaces the error. /diff and /chat errors render their envelope message in their own panels.

## Assumptions & Open Questions

- The four design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
- Per-row partial dots were dropped because Contract 2 exposes only set-level confidence; the badge plus warnings tooltip is the faithful UI.
