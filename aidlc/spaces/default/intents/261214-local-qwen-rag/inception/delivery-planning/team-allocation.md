# Team Allocation - TaxLens AI

A **mob** is the group working one Bolt; here it is one AI developer agent directed by the human. Team Formation did not run (solo project), so the plan assigns the framework's developer agent to every Bolt.

## Allocation

| Bolt | Unit | Planned Mob | Rationale |
|---|---|---|---|
| Bolt 1 | u1-extraction-pipeline | aidlc-developer-agent (AI) + human director | Extraction is code-heavy: parser, schema, invariants |
| Bolt 2 | u2-tax-rag-api | aidlc-developer-agent (AI) + human director | Engine, retrieval, copilot and API in one service |
| Bolt 3 | u3-split-pane-ui | aidlc-developer-agent (AI) + human director | UI port from the mockup plus the citation bridge |

## Capacity Notes

- One developer (the person), one AI agent, serial Bolts - no contention for people or environments.
- Every Bolt ends in a human approval checkpoint; autonomy follows whatever the person chose at the Construction entry question.
- No external team hand-offs exist (see `external-dependency-map.md` for the only outside items: local model installs and sample documents).

## Assumptions & Open Questions

None.
