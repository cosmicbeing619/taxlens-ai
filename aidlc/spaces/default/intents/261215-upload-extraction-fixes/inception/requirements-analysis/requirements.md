# Requirements — Upload & Extraction Fixes with Ephemeral Two-Year Data Lifecycle

## Intent Analysis

Upstream inputs: the initial request for this intent, the reverse-engineering knowledge base (`business-overview.md`, `architecture.md`, `code-structure.md` in `aidlc/spaces/default/codekb/taxlens-ai/`), and three clarifying answers recorded in `requirements-analysis-questions.md` (Q1–Q3).

The user wants uploads of their own tax PDFs to succeed reliably, and the app to hold nothing it was not just given. Two defect families from the initial request are in scope: the local model failing to return a usable slab reply (truncated or empty replies, HTTP 422 on upload), and the deterministic pre-parser reading standard deductions and tax years from the wrong page, column, or reference. Two defects in the same path are also in scope: rate tables split across page breaks arriving at the model without their filing-status headings, and two accessibility lint errors on the upload control that break `make check-web`.

Added by reshape of this running work, the user then set three exact data-lifecycle rules: the app must not pre-load or seed any data and must start completely empty until the user explicitly uploads PDFs; all uploaded PDFs, extracted slabs, chunks, and embeddings are wiped on server startup and when a browser session ends, so stale data from prior runs never reappears; and at most two uploaded tax years are held at once, with the oldest-uploaded year deleted when a third year is successfully uploaded. These rules supersede the earlier intent's requirements that extracted slabs survive restarts and that the app ship a one-click "Load Sample Docs" action.

## Functional Requirements

### FR1 Reliable local-model extraction

- **FR1.1** Extraction shall run against an instruction-following local model: the default configured model is `qwen2.5:7b-instruct`, configurable through `LOCAL_QWEN_MODEL`. A base (non-instruction) model tag shall not be the shipped default. Acceptance: with the default configuration, both bundled IRS revenue procedures (Rev. Proc. 2024-40 and Rev. Proc. 2025-32, restored manually for testing) upload successfully end to end.
- **FR1.2** The chat output budget and timeout shall be configurable (`LOCAL_LLM_MAX_TOKENS`, default 8192; `LOCAL_LLM_CHAT_TIMEOUT_SECONDS`, default 180) so a multi-status reply is not cut off mid-object and a cold first upload after restart does not time out.
- **FR1.3** An empty model reply, or a reply cut off by the output budget (`finish_reason: length`), shall refuse the extraction with an actionable message naming the empty reply or the output budget — never a bare JSON parse error. Acceptance: unit tests cover both signatures.
- **FR1.4** The existing one-repair-retry behaviour is preserved: an invalid reply or violated invariant is handed back to the model once, then the extraction refuses on a second failure.

### FR2 Deterministic reading of the document's own figures

- **FR2.1** Tax-year detection shall prefer an explicit "taxable years beginning in YYYY" statement over a passing reference to a procedure being amended (for example "Rev. Proc. 2024-40" inside the 2026 document).
- **FR2.2** Standard-deduction detection shall require standard-deduction context (page or table text) and shall recognise the IRS statutory phrasings (for example "Unmarried Individuals (other than Surviving Spouses and Heads of Households)"), so amounts from unrelated tables (for example 665 or 3300) are never read as deductions.
- **FR2.3** Each deduction source shall record the tax year its page governs, and the extractor shall prefer the section matching the document's own year, ignoring superseded prior-year sections. Acceptance: Rev. Proc. 2024-40 yields 2025 deductions of 30000 (married joint), 22500 (head of household), 15000 (single), 15000 (married separate); Rev. Proc. 2025-32 yields 2026 deductions of 32200, 24150, 16100, 16100.
- **FR2.4** Rate tables split across page breaks shall be re-joined under the filing status named by the document's own numbered `TABLE n` headings, and only those status tables are sent to the model as labelled blocks carrying the document's tax year; tables for no filing status (for example estates and trusts) are excluded. The model shall be instructed to copy the document's numbers, not recall brackets from memory.
- **FR2.5** When the model omits an internal bracket's upper bound, that bound shall be taken deterministically from the next bracket's lower bound (contiguous ranges), a warning shall be recorded, and confidence shall be `partial`; only the final bracket stays unbounded. No figure not present in, or implied by contiguity in, the document is invented.

### FR3 Upload control accessibility

- **FR3.1** The "+ Upload PDF" control shall be operable by keyboard and assistive technology with no `jsx-a11y` violations. Acceptance: `make check-web` passes ESLint, including the `click-events-have-key-events` and `noninteractive-element-interactions` rules previously failing in `upload-dropzone.tsx`.

### FR4 Starts empty: no pre-loaded data

- **FR4.1** On every backend startup the store shall contain zero documents, slab sets, brackets, chunks, embeddings, and conversation turns, regardless of what a previous run left behind. Acceptance: starting the backend over a populated database leaves `GET /slabs` empty.
- **FR4.2** Nothing shall seed or load sample documents automatically — not at backend startup and not at page load.
- **FR4.3** The "Load Sample" button shall be removed from the UI (Q2 = B): only files the user explicitly chooses through Upload PDF populate the app.
- **FR4.4** The initial UI state shall be the empty state, with no year badges, notices, or context lines referring to data from a previous run.

### FR5 Ephemeral session storage

- **FR5.1** Wiping shall remove all of: uploaded documents, slab sets and brackets, chunks, FTS index rows, embeddings, and conversation turns/tool calls/citations — not only the visible slab rows.
- **FR5.2** The browser session spans all tabs and windows of the browser, which share the one global store: opening an additional tab shall not wipe or change held data, closing one tab while another remains open shall not wipe, and the server-side wipe shall trigger only when the last tab/window of the session closes. A refresh or navigation within the same tab session shall keep the uploaded years (Q3 = B). The backend-start wipe in FR4.1 is the backstop for any session-end signal that never arrives (for example the server was stopped first).
- **FR5.3** The wipe shall be exposed as an explicit, idempotent reset/end-session operation the client triggers on session end, safe to call when the store is already empty. If the session ends while an upload or chat is in flight, the wipe shall still win: it takes effect once any in-flight work settles (queued if necessary), and work started before the wipe shall not write its document, slabs, chunks, or turns back afterwards — its results are discarded or refused as session-ended — so the store is empty when the session actually ends, regardless of in-flight timing.
- **FR5.4** After a wipe, no read path shall surface the old data: slab listing, simulation, year-over-year diff, and copilot retrieval find nothing until a new upload succeeds, and they fail with the existing clear not-found/validation errors rather than stale figures.

### FR6 Two-year FIFO window

- **FR6.1** At most two distinct uploaded tax years shall be retained at any time.
- **FR6.2** When an upload of a third distinct tax year succeeds, the oldest-uploaded year shall be deleted completely — its document, slab sets, brackets, chunks, FTS rows, and embeddings — so only the two most recently uploaded years remain available for simulation and diffing. Conversation data referencing the evicted year shall be deleted with it: its citations, and any turn or tool call that references that year (a turn referencing both years is deleted whole), so the retained history contains no figures or citations from the evicted year. Acceptance: uploading 2024, 2025, then 2026 leaves exactly 2025 and 2026 queryable; uploading 2025, 2024, then 2026 leaves 2024 and 2026.
- **FR6.3** Uploading a tax year already held shall be refused with a clear message; the existing data and the upload order are unchanged, and nothing is evicted (Q1 = C).
- **FR6.4** A failed or refused upload shall change nothing: no eviction, no partial document, and no change to the retained years.
- **FR6.5** Order is by successful-upload completion time (most recent last). An evicted year shall be unavailable to simulation, diff, and retrieval; a diff naming an evicted year returns the existing clear missing-year error. A diff shall compare the two retained years regardless of any gap between them: the earlier side is the lesser retained tax year, not the uploaded year minus one, so a retained pair such as 2024 + 2026 diffs correctly; with fewer than two years retained, compare is unavailable with a clear message.
- **FR6.6** Eviction and wipe shall be atomic: a year is either fully present or fully gone, never half-deleted.

### FR7 Tax-year visibility in the UI

- **FR7.1** The UI shall show which tax year(s) an upload produced — in the upload notice, the year badge, and the compare context line — so two retained years are always distinguishable, and no year from a wiped or evicted document is shown.

## Non-Functional Requirements

- **NFR1 Performance**: deterministic pre-parsing completes in under 15 s per document and the deterministic tax calculation in under 100 ms (p95). The timeout in FR1.2 bounds each individual model call (180 s default per call), not the whole extraction: one extraction makes at most three sequential logical model calls (initial call, one schema repair, one invariant repair under FR1.4), so acceptance is the per-call timeout plus that call-count bound, verified with fakes, together with the deterministic-stage timings above — not a single end-to-end wall-clock figure, which varies with local model generation time.
- **NFR2 Accuracy**: extracted figures match the source tables (see the golden amounts in FR2.3); figures recovered under FR2.5 are flagged with a warning and `partial` confidence, never presented as directly read.
- **NFR3 Local-only privacy**: all processing stays on the local machine (loopback model endpoint only, no cloud calls, no telemetry); the wipe and eviction cover embeddings and chunks as well as slabs, and after a wipe the deleted documents, chunks, and embeddings shall not be recoverable from the SQLite file itself — the store file (including its WAL content) is recreated or emptied of deleted content, not merely row-deleted with pages left in free space.
- **NFR4 Reliability**: startup wipe, session wipe, and FIFO eviction are idempotent and atomic (single transaction); the existing single-flight request behaviour and typed refusal codes are preserved.
- **NFR5 Quality gates**: `make check` and `make check-web` pass — Ruff/Black/mypy, pytest and Vitest with the affirmed 80% line-and-branch coverage floors, Prettier, ESLint, `tsc`, and the production web build.
- **NFR6 Accessibility**: the upload control meets WCAG 2.1 AA expectations for keyboard operation and screen-reader labelling (FR3.1).

## Constraints

- **C1** 100% local execution: Ollama/OpenAI-compatible endpoint on loopback, local embeddings, SQLite storage; zero cloud calls or telemetry.
- **C2** One SQLite store and one backend process; no new infrastructure, accounts, or multi-user session machinery.
- **C3** Configuration stays in `.env` (`LOCAL_LLM_BASE_URL`, `LOCAL_QWEN_MODEL`, `LOCAL_EMBEDDING_MODEL`, `LOCAL_LLM_MAX_TOKENS`, `LOCAL_LLM_CHAT_TIMEOUT_SECONDS`).
- **C4** The deterministic pdfplumber pre-parser runs strictly before any model call, and the model never performs tax arithmetic.
- **C5** These lifecycle rules supersede the previous intent's "extracted slabs survive restarts" and "one-click Load Sample Docs" requirements wherever they conflict.
- **C6** No data is persisted to disk as uploaded files: documents exist only as extracted rows in the store, so the wipe in FR5.1 is the whole deletion surface.

## Assumptions

- [assumption] A "browser session" spans all tabs and windows of the browser (FR5.2): closing one tab while another remains open does not wipe, only the last tab/window closing does, and a refresh within a tab does not (Q3 = B). The mechanism that identifies the last tab is a design decision for Domain Design.
- [assumption] "Server startup" means every backend process start, including a restart during development; losing the held years at that point is the intended behaviour of FR4.1.
- [assumption] A tax year's identity is the detected document tax year; two uploads detecting the same year are duplicates under FR6.3.
- [assumption] The bundled sample PDFs are currently absent from `u1_extraction/assets/` (the user removed them) and, per Q2 = B, the app no longer needs them; they are restored only manually when a test needs a real document.
- [assumption] Chat turns, tool calls, and citations are session data under FR5.1 and are wiped with the session; at eviction they are deleted per FR6.2 when they reference the evicted year.

## Out of Scope

- Any persistence of uploaded data across restarts or sessions, history/archive of evicted years, or a retention setting above two years.
- Sample-document seeding or a Load Sample action in any form.
- Multi-user accounts, authentication, or per-user sessions.
- Changes to the deterministic tax engine's arithmetic or to retrieval ranking, beyond the deletion paths above.
- Downloading or fetching documents at runtime.

## Open Questions

- Which mechanism identifies the last tab of the browser session, so refresh survives but the final tab close wipes (Domain Design)?
- Is the backend `sample=true` ingestion parameter removed with the button, or retained unused (Domain Design)?

## Sources

- Initial request for this intent (`project-description.json`): Qwen truncation/empty-reply upload failures, missing samples, wrong-page/wrong-column standard deductions, dropzone lint errors.
- User reshape message adopting the three lifecycle rules alongside the original fixes, and answers Q1 = C, Q2 = B, Q3 = B in `requirements-analysis-questions.md`.
- Reverse-engineering artifacts: `business-overview.md`, `architecture.md`, `code-structure.md` (upload write path, store contents, single-flight behaviour, six-endpoint API surface).
- Affirmed team practices (testing posture, local-only deployment, coverage floors) from the active-space memory rules.
