# Unit of Work Story Map — Upload & Extraction Fixes

No user stories were produced for this scope (User Stories was skipped), so rows are keyed by functional sub-requirement, per the stage rules.

| Requirement | Unit ID | Directory |
|---|---|---|
| FR1.1 | U2 | `u2-session-store-api` |
| FR1.2 | U2 | `u2-session-store-api` |
| FR1.3 | U1; U2 | `u1-extraction-fixes`; `u2-session-store-api` |
| FR1.4 | U1 | `u1-extraction-fixes` |
| FR2.1 | U1 | `u1-extraction-fixes` |
| FR2.2 | U1 | `u1-extraction-fixes` |
| FR2.3 | U1 | `u1-extraction-fixes` |
| FR2.4 | U1 | `u1-extraction-fixes` |
| FR2.5 | U1 | `u1-extraction-fixes` |
| FR3.1 | U3 | `u3-workspace-lifecycle-ui` |
| FR4.1 | U2 | `u2-session-store-api` |
| FR4.2 | U2; U3 | `u2-session-store-api`; `u3-workspace-lifecycle-ui` |
| FR4.3 | U2; U3 | `u2-session-store-api`; `u3-workspace-lifecycle-ui` |
| FR4.4 | U3 | `u3-workspace-lifecycle-ui` |
| FR5.1 | U2 | `u2-session-store-api` |
| FR5.2 | U2; U3 | `u2-session-store-api`; `u3-workspace-lifecycle-ui` |
| FR5.3 | U2; U3 | `u2-session-store-api`; `u3-workspace-lifecycle-ui` |
| FR5.4 | U2 | `u2-session-store-api` |
| FR6.1 | U2 | `u2-session-store-api` |
| FR6.2 | U2 | `u2-session-store-api` |
| FR6.3 | U2 | `u2-session-store-api` |
| FR6.4 | U2 | `u2-session-store-api` |
| FR6.5 | U2; U3 | `u2-session-store-api`; `u3-workspace-lifecycle-ui` |
| FR6.6 | U2 | `u2-session-store-api` |
| FR7.1 | U3 | `u3-workspace-lifecycle-ui` |

## Cross-Unit Rows

- **FR4.2 / FR4.3** span U2 and U3: the backend stops seeding and stops accepting sample ingestion while the workspace stops offering the button and auto-loading anything.
- **FR5.2 / FR5.3** span U2 and U3: the workspace detects the last tab and beacons; the API owns the grace, pending wipe, queueing, and epoch guard.
- **FR6.5** spans U2 and U3: the Store owns upload order and retained years; the workspace selects the retained pair for compare instead of deriving uploaded-minus-one.
- **FR1.3** spans U1 and U2: the extractor distinguishes empty from budget-cut replies; the U2 model client owns surfacing `finish_reason` in the reply mapping (no port shape change).
- **FR5.3** spans U2 and U3 with U1 deliberately unchanged: the epoch guard is Store-side state activated by the ApiLayer, so the extractor and persistence port signatures do not change; session-ended refusals are handled in U2.

## Implementation Order Within Each Unit

- **U1:** parser fixes first (year preference, deduction context and page years, status mapping for split tables), then extractor prompt/reply handling (labelled blocks, empty-reply refusal, bound filling), since the extractor consumes the parser's new fields.
- **U2:** configuration defaults and startup wipe first (empty start is the prerequisite every other lifecycle test asserts), then epoch-guarded persistence and cascade deletion, then upload sequencing (duplicate refusal, FIFO eviction, compensation), then reset/registration endpoints and sample-path removal.
- **U3:** tab registry and beacon first (it defines the client contract the session tests drive), then Load Sample removal and empty-state cleanup, retained-pair compare, and the upload-control accessibility fix last since it changes no behaviour the other U3 work depends on.

## Coverage Verification

Every enumerated functional sub-requirement (FR1.1–FR7.1, 25 rows) is assigned to at least one unit, and every unit (U1, U2, U3) has rows. Requirements FR1–FR7 with sub-requirements are traced through their sub-requirement IDs.
