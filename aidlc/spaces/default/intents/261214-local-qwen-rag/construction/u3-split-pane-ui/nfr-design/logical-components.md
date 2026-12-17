# Logical Components - u3-split-pane-ui

Upstream: `security-design`, `performance-design`, `functional-spec`, `contract-summary`.

## Component Inventory

```
+-----------------------------------------------------------+
|                    Browser (Next.js app)                  |
|                                                           |
|  +----------------+      +---------------------+          |
|  | WorkspaceShell |----->| API client (queue)  |---> U2   |
|  | state + layout |      +---------------------+          |
|  +----------------+               ^                       |
|       |  |  |                     |                       |
|       v  v  v              +------+------+                |
|  +--------+ +--------+     | SingleFlight|                |
|  |SimPanel| |SlabTbl |     |  queue      |                |
|  +--------+ +--------+     +-------------+                |
|       ^   +--------+                                     |
|       +---|CopilotD|-----(cite event)----> SlabTable      |
|           +--------+                                     |
+-----------------------------------------------------------+
```

## Failure Domains and Blast Radius

| Component | Failure domain | Blast radius | Isolation |
|---|---|---|---|
| WorkspaceShell | The whole page | Whole app | Error boundary at the root with a plain fallback |
| SimulatorPanel | The simulator | The left canvas's simulator card | Per-panel error boundary; the rest of the page stays live |
| SlabTable | The table | The table card | Per-panel error boundary |
| CopilotDock | The chat | The right dock | Per-panel error boundary; a failed chat never blocks the canvas |
| SingleFlightQueue | The network layer | The single in-flight slot: a 60 s chat blocks other requests up to 60 s (they queue or 429), but the UI stays interactive | FIFO queue; chat never cancelled; typed errors per caller |

## Shared Resources

| Resource | Shared with | Note |
|---|---|---|
| Backend API | All panels | One origin; one in-flight request at a time |
| Shell state | All panels | Props only; no global store |

## Assumptions & Open Questions

None.
