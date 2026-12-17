# Performance Requirements - u3-split-pane-ui

Upstream: `functional-spec`, `requirements`, `contract-summary`. This Unit writes no `rules` document (a ui Unit's functional spec is self-contained), so the rules input contributes nothing here.

Measured locally on the developer/evaluator workstation.

| ID | Requirement | Target | Measurement |
|---|---|---|---|
| NFR1.1 | First contentful paint | < 1.5 s | local Lighthouse / manual timing |
| NFR1.2 | Slider to KPI update | < 100 ms after the API reply | Vitest fake-timer interaction test |
| NFR1.3 | Chat answer render | < 50 ms | render benchmark in the component test |
| NFR1.4 | Bundle weight | no charting library; the bracket bar is CSS-only | dependency check |
| NFR1.5 | Request discipline | one in-flight request (single-flight queue) | unit test on the queue |

## Assumptions & Open Questions

None.
