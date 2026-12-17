<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
- 2026-12-14T19:40:00Z — Requirements derived from intent statement, scope document and team practices plus the Q1-Q8 answers: FastAPI backend, SQLite+sqlite-vec, non-streaming REST chat, 10MB/50pp limits, refuse-or-flag bad input, 2-year YoY compare, 4-turn copilot memory, JSON-schema extraction + native tool calling. 7 FR groups (37 IDs) and 7 NFRs recorded in traceability.json.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
