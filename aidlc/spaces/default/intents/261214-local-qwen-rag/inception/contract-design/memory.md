<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
- 2026-12-14T23:00:00Z — Contract Design pinned two boundaries: U1->U2 as a shared Pydantic schema + port Protocols (owner U1), U2->U3 as OpenAPI 3.1 REST (owner U2, non-streaming). No external API in v1. Error envelope {code,message,detail?}; 60s chat / 30s embedding timeouts with one retry.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
