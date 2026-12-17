# Performance Design - u3-split-pane-ui

Upstream: `performance-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`. The `scalability-requirements`, `reliability-requirements` and `observability-requirements` artifacts do not apply to this ui Unit (they are service-only), so they contribute nothing here.

| NFR | Design solution |
|---|---|
| NFR1.1 | Single route, no route-level data fetching before paint; fonts preconnected; Tailwind purged; FCP measured under 1.5 s locally. |
| NFR1.2 | Slider input is debounced 150 ms; panels are memoized on their props; the API reply drives one state update. |
| NFR1.3 | Chat messages append without re-rendering earlier bubbles (keyed list, memoized bubble). |
| NFR1.4 | No charting dependency: the bracket bar and sparkline-free KPIs are divs with widths; a dependency test asserts no chart lib is installed. |
| NFR1.5 | One single-flight FIFO queue for every fetch; a selection change cancels only queued slab/simulate requests (chat is never cancelled); a 429 waits the Retry-After header when present, else a fixed 1 s, retries once, then surfaces the error |

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
