# Unit of Work — Upload & Extraction Fixes

Upstream inputs: the `components` catalogue (`components.md`) and its
`decisions.md` from Domain Design, and `requirements.md` from Requirements
Analysis. Component names below are the catalogue's; unit boundaries follow
the decision records.

## Units

| Unit ID | Directory | Kind | Folder | Complexity | Deployment model |
|---|---|---|---|---|---|
| U1 | `u1-extraction-fixes` | library | `u1_extraction/` | M | embedded |
| U2 | `u2-session-store-api` | service | `u2_api/` | L | embedded |
| U3 | `u3-workspace-lifecycle-ui` | ui | `web/` | M | embedded |

All units are embedded in the existing monolithic local deployment: one FastAPI process and one Next.js workspace started by the single `make up` command on the developer's machine. No unit deploys independently (answered Q2 = A).

## U1 — `u1-extraction-fixes` (library)

**Responsibilities**

- Reliable extraction replies: actionable refusals for empty or budget-cut model replies, preserving the one-repair-retry behaviour (FR1.3, FR1.4).
- Correct document reading: explicit tax-year statement preferred over passing references (FR2.1); standard deductions only with standard-deduction context, statutory phrasings recognised, each source stamped with its page year and the document-year section preferred (FR2.2, FR2.3); rate tables split across pages re-joined under their `TABLE n` filing-status headings and sent as labelled per-status blocks, non-status tables excluded (FR2.4); omitted internal bracket bounds filled from the next bracket's lower bound with a warning and `partial` confidence (FR2.5).

**Implementation notes and constraints**

- Deterministic pre-parsing stays strictly before any model call, and the model never computes tax math.
- The extractor receives the `ParseResult` as a data hand-off from U2's route (single parse); it does not re-read the PDF.
- U1 is unchanged for the epoch guard (FR5.3): the persistence port and the extractor's calls through it keep their current signatures. Enforcement is Store-side state owned by U2 (see U2 notes); a session-ended refusal surfaces to U1 as the existing `PersistenceError`, which the U2 pipeline adapter handles.
- FR1.3's reply shape is unchanged at the port: the model reply already reaches the extractor as a mapping that can carry `finish_reason`; surfacing it reliably is U2's transport responsibility (see U2).
- Prompt content is tables plus schema only, extended with the document's tax year, per-status labels, and the document's own deduction lines — no page prose beyond what the parser already extracts.
- Tests run with the existing fake model client and transcribed page grids; no live model in the U1 suite.

## U2 — `u2-session-store-api` (service)

**Responsibilities**

- Configuration ownership: shipped defaults for the instruction model, output-token budget, and per-call timeout (FR1.1, FR1.2), loaded once and injected at composition.
- Empty start and ephemeral storage: startup wipe with no seeding (FR4.1, FR4.2); the idempotent reset/end-session operation with pending-wipe grace and single-flight queueing (FR5.2 server side, FR5.3); in-place wipe leaving deleted rows unrecoverable from the store file (NFR3).
- Two-year retention: duplicate-year refusal before extraction (FR6.3), successful-upload completion order, eviction cascade including conversation rows (FR6.1, FR6.2, FR6.5 order side, FR6.6), and no changes on failed uploads (FR6.4).
- Sample ingestion path removed end to end on the backend (FR4.3 server side, ADR-005).
- All read paths find nothing after a wipe or for an evicted year (FR5.4).

**Implementation notes and constraints**

- The ApiLayer is the atomic owner of the upload sequence; the Store's eviction cascade is one transaction including conversation cleanup; indexing failure compensates by deleting the just-persisted bundle (ADR-004).
- Epoch guard covers upload writes and copilot turn/tool-call/citation writes alike (FR5.3). Mechanism: the Store holds the current epoch internally, incremented on every wipe. At the start of an upload or chat the ApiLayer captures the current epoch and activates it in the Store for that in-flight operation (single-flight guarantees one active context); Store persistence writes made under a superseded epoch are refused and the context deactivated on completion. No port or extractor signature changes — U1 is unchanged for FR5.3 — and a session-ended `PersistenceError` is caught by the U2 pipeline adapter or chat route, the result discarded, and the client shown a session-ended refusal.
- The LocalModelClient (U2) owns surfacing `finish_reason` in every chat reply mapping (FR1.3 transport side), with no change to the reply shape the port already delivers to the extractor.
- The endpoint surface keeps the existing error envelope and typed refusal codes; new session endpoints follow the same patterns and the checked-in OpenAPI snapshot is regenerated from the running app if the surface changes.
- Tests use the existing temp-file store and fake pipeline fakes; wipe tests assert on the raw store file where the not-recoverable property matters.

## U3 — `u3-workspace-lifecycle-ui` (ui)

**Responsibilities**

- Accessible upload control with no `jsx-a11y` violations (FR3.1).
- No Load Sample button anywhere in the workspace (FR4.3 UI side); the initial view is the empty state with nothing referring to prior runs (FR4.4).
- Client-side tab registry: sessionStorage tab id, localStorage registry with 5 s heartbeat and 30 s stale pruning, pagehide removal, and the end-session beacon when the registry empties (FR5.2 client side, ADR-002).
- Compare uses the two retained years (lesser retained year as the earlier side), never uploaded-minus-one (FR6.5 UI side).
- Tax-year visibility in the upload notice, year badge, and compare context, showing only retained years (FR7.1).

**Implementation notes and constraints**

- The registry is browser-side only; the server grace (10 s) and any-tab cancellation are U2 behaviour the client relies on but does not reimplement.
- All API calls keep going through the typed client and its single-flight queue; the end-session beacon is the one deliberate bypass, because a dying page cannot queue.
- Empty, error, and zero-taxable states keep their existing clear next actions; the upload control stays keyboard-operable.

## Shared constraints

- 100% local execution (loopback model endpoint, local embeddings, one SQLite store); no cloud calls or telemetry in any unit.
- Existing package boundaries and dependency direction are preserved: `web` → HTTP → `u2_api` → `u1_extraction`; `u1_extraction` imports nothing from `u2_api`.
- The affirmed quality gates apply per unit and at the end: Ruff/Black/mypy and pytest coverage floors for Python, Prettier/ESLint/`tsc`/Vitest for TypeScript.
- No walking skeleton: the team's affirmed practice is unit-by-unit in the recorded dependency order, with no separate skeleton unit or checkpoint.
