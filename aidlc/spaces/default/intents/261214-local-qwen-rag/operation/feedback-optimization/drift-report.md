# Drift Report - TaxLens AI

Upstream: `test-results`, `incident-plan`, the construction reviews.

## Known Gaps (recorded, not silent)

| # | Gap | Impact | Suggested fix |
|---|---|---|---|
| D-1 | The bundled sample PDFs are absent from `u1_extraction/assets/` | `sample=true` returns a 422; AC1.1.3 cannot run live | Place rp-24-40.pdf and rp-25-32.pdf in assets |
| D-2 | The 15-query golden eval dataset does not exist | NFR3's eval obligation is unverified (T-08) | Author 15 queries + expected answers with the sample docs |
| D-3 | The UI was checked in jsdom, not a real browser | T-10 unverified | Add a Playwright smoke test |
| D-4 | `.env` is not in `.gitignore` | An env file could be committed | Add `.env` to `.gitignore` |
| D-5 | Node is not on PATH by default | `make check` needs the exported VS Code-server path | Keep the ~/.bashrc line or install Node properly |
| D-6 | Open review Minors across Units (recorded in each unit's reviews) | Small inconsistencies (see review files) | Triage them in a later pass |
| D-7 | Married Filing Separately is in the sample scope but the status list in the UI spec omitted it | One filing status may be missing in the UI | Confirm and add it if in v1 |

## Post-Incident Drift

No incidents occurred, so no post-incident drift to report.

## Assumptions & Open Questions

None.
