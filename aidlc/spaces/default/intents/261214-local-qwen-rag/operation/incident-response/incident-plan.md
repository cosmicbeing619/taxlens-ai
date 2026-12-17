# Incident Plan - TaxLens AI

Upstream: `reliability-design` (U2), `security-design` (U2/U3), `infrastructure-specification` (U2/U3).

## Scope

TaxLens AI runs on one machine for one person. An "incident" is a local failure of the app, not a production outage; there is no on-call, no paging and no customer impact beyond the person at the keyboard.

## Severity Model

| Severity | Definition | Response |
|---|---|---|
| P1 | The app cannot start, or the local database is corrupt/lost | Stop, run the matching runbook, restore from backup if needed |
| P2 | A core flow is broken: extraction refuses everything, tax figures wrong, copilot cannot answer | Fix before continuing; the runbook names the check |
| P3 | A screen or state is broken: a table state, a citation highlight, a styling drift | Record, keep working, fix in the next pass |

## Response Flow

1. Detect: the person sees it, or `make check` fails.
2. Triage: match the symptom to a runbook in `runbooks.md`.
3. Mitigate: apply the runbook's fix.
4. Verify: re-run the affected check (`make check`, or a specific suite).
5. Record: note the incident in the runbook entry and, for P1/P2, write a short post-incident note (timeline, root cause, prevention) per the operation phase guardrails.

## Post-Incident Review

For P1/P2: a blameless note in `runbooks.md`'s log section with the timeline, root cause and the prevention step. No distribution list - the developer is the reader.

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
