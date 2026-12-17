# Feedback Loop - TaxLens AI

Upstream: drift report, SLO report, incident plan.

## What flows back into the next Ideation cycle

1. **Data**: bundle the real sample PDFs (D-1) - everything downstream (extraction accuracy, the eval, the demo) depends on them.
2. **Quality**: author the 15-query golden eval (D-2) and a Playwright smoke test (D-3).
3. **Hygiene**: `.env` in `.gitignore` (D-4); Node on PATH (D-5).
4. **Design**: confirm Married Filing Separately in the UI status set (D-7); triage the Units' open review Minors (D-6).
5. **Product**: possible next scope - state tax, credits, more years (the backlog's Could-haves).

## How feedback is carried

- Operational findings live in this record's drift report and in each stage's review files.
- The next workflow starts from them: `/aidlc` with a description like "add the sample docs and golden eval", or a bugfix scope for a specific defect.
- The self-learning loop has already kept two project corrections in `aidlc/spaces/default/memory/project.md` (plain ASCII diagrams; empty and error states for all screens).

## Metrics to watch next cycle

The same test-asserted SLIs (latency, coverage, axe) plus the two Unverified targets as they become measurable.

## Assumptions & Open Questions

None.
