# Components - TaxLens AI Bugfix

## Upstream Inputs

- `requirements` - FR1-FR7, NFR1-NFR6 (as revised to settle the review findings on multi-tab sessions, in-flight wipes, evicted-year conversation data, non-consecutive retained pairs, numeric budgets, and wipe strength)
- `architecture`, `component-inventory` (reverse-engineering knowledge base, existing three-package system)
- `domain-design-questions.md` - Q1 = A (lifecycle in the existing Store), Q2 = A (client-side last-tab detection), Q3 = B (empty-in-place wipe)

## Part A - Machine-Readable Catalogue

```yaml
components:
  - name: PdfPreParser
    summary: Deterministic pdfplumber pre-parser producing labelled, provenance-carrying tables.
    behaviour: >
      Recognises slab candidates by cell pattern, normalises rows to contiguous
      bands, and merges rate-table fragments split across page breaks under the
      filing status named by the document's own numbered TABLE headings
      (FR2.4). Detects the tax year preferring an explicit "taxable years
      beginning in YYYY" statement (FR2.1). Detects standard deductions only
      with standard-deduction context, recognises IRS statutory phrasings, and
      stamps each deduction source — identified by the composite of its table
      and filing status (deduction_source_id), since one table can carry
      several statuses — with its page's tax year (FR2.2, FR2.3).
      Tables naming no filing status (for example estates and trusts) are not
      slab candidates. Refuses with the existing typed codes; never calls a model.
    responsibilities:
      - Page reading, candidate recognition, and row normalisation
      - Filing-status mapping for split rate tables
      - Tax-year and standard-deduction detection with page-year provenance
    depends_on: []
    dependents:
      - component: SlabExtractor
        interaction: supplies the ParseResult the extractor prompts from
      - component: ApiLayer
        interaction: upload route parses before extraction
    external_dependencies:
      - name: pdfplumber
        kind: other
        purpose: PDF page and table extraction
    entities:
      - name: ParsedTable
        identifier: table_id
        attributes: [table_id, page_number, detected_status]
      - name: DeductionSource
        identifier: deduction_source_id
        attributes: [deduction_source_id, filing_status, amount, page_number, tax_year]
        references:
          - entity: ParsedTable
            owned_by: PdfPreParser
            relationship: each deduction source is read from one parsed table

  - name: SlabExtractor
    summary: Schema-constrained slab extraction from the pre-parsed tables via the local model.
    behaviour: >
      Receives the ParseResult as a data hand-off — the ApiLayer parses the
      document exactly once (for the duplicate-year check) and passes the
      result here; SlabExtractor never re-parses. Prompts with one labelled,
      merged rate-table block per filing status
      carrying the document tax year plus the document's own deduction lines,
      instructing the model to copy the document's numbers (FR2.4). An empty
      reply or a reply cut off at the output budget refuses with an actionable
      message, never a bare JSON error (FR1.3); one schema repair and one
      invariant repair are attempted (FR1.4). Internal bracket upper bounds
      the model omits are filled from the next bracket's lower bound with a
      warning and partial confidence; the final bracket stays unbounded
      (FR2.5). Completeness and contiguity invariants are preserved.
    responsibilities:
      - Prompt construction from labelled per-status tables
      - Reply parsing, repair retries, and actionable refusals
      - Completeness/invariant checks and bound normalisation
      - Persisting extraction results through the Store port
    depends_on:
      - component: PdfPreParser
        interaction: receives the ParseResult as data handed off by the ApiLayer (single parse, no re-parse here)
        style: sync
      - component: LocalModelClient
        interaction: chat completion with JSON-schema response format
        style: sync
      - component: Store
        interaction: persists document, slab sets, and brackets via the persistence port
        style: sync
    dependents:
      - component: ApiLayer
        interaction: upload route triggers extraction
    external_dependencies: []
    entities:
      - name: SlabSet
        identifier: slab_set_id
        attributes: [slab_set_id, tax_year, filing_status, standard_deduction, document_id]
        references:
          - entity: TaxDocument
            owned_by: Store
            relationship: each slab set is extracted from one stored document
      - name: TaxBracket
        identifier: bracket_id
        attributes: [bracket_id, rate_pct, min_income, max_income, source_page]
        references:
          - entity: SlabSet
            owned_by: SlabExtractor
            relationship: each bracket belongs to one slab set

  - name: AppConfiguration
    summary: Runtime settings and their defaults, resolved from the environment at startup.
    behaviour: >
      Owns the shipped defaults other components are constructed from: the
      loopback model endpoint, the instruction-model name (qwen2.5:7b-instruct,
      FR1.1), the output-token budget (8192) and per-call chat timeout
      (180 s) (FR1.2), the embedding model, and the store path. Refuses to
      start on a non-loopback endpoint. The ApiLayer loads it once at
      composition and injects the values; no other component reads the
      environment.
    responsibilities:
      - Environment resolution and validation of every runtime setting
      - Owning the default model, output budget, and timeout values
    depends_on: []
    dependents:
      - component: ApiLayer
        interaction: loads settings at startup and injects them into constructed components
      - component: LocalModelClient
        interaction: supplies model name, output budget, and timeouts at construction
    external_dependencies: []
    entities: []

  - name: LocalModelClient
    summary: The only outbound HTTP adapter, to the loopback Ollama OpenAI-compatible endpoint.
    behaviour: >
      Sends chat and embedding calls with the output-token budget and
      per-call timeout it is constructed with by the ApiLayer from
      AppConfiguration (FR1.1, FR1.2; NFR1: 180 s default bounds each
      individual model call). Returns the reply including finish_reason so
      the extractor can distinguish an empty or budget-cut reply (FR1.3).
      Loopback-only; no cloud calls or telemetry (NFR3).
    responsibilities:
      - Chat and embedding transport to the local model endpoint
      - Per-call timeout and output-budget enforcement from settings
    depends_on:
      - component: AppConfiguration
        interaction: receives model name, output budget, and timeouts at construction
        style: sync
    dependents:
      - component: SlabExtractor
        interaction: extraction chat calls
      - component: CopilotService
        interaction: chat and embedding calls for retrieval-grounded answers
      - component: HybridRetriever
        interaction: embedding calls for chunk indexing
    external_dependencies:
      - name: Ollama OpenAI-compatible API
        kind: third-party-api
        purpose: local chat completion and embeddings on loopback
    entities: []

  - name: HybridRetriever
    summary: Chunking, embedding, indexing, and hybrid search over stored documents.
    behaviour: >
      The ApiLayer calls it after a successful extraction to chunk the
      document's rule text, embed the chunks through the LocalModelClient,
      and populate the Store's FTS and vector indexes — this is the caller
      the indexing step was missing (FR4 read paths, FR6.2 deletion cascade
      removes what it wrote). The CopilotService calls it to search; after a
      wipe or eviction its searches simply find nothing (FR5.4).
    responsibilities:
      - Chunking rule text and embedding chunks via the model client
      - Populating FTS and vector indexes through the Store
      - Hybrid FTS/vector search with rank fusion for the copilot
    depends_on:
      - component: LocalModelClient
        interaction: embedding calls for chunk indexing
        style: sync
      - component: Store
        interaction: writes chunks/index rows and reads search candidates
        style: sync
    dependents:
      - component: ApiLayer
        interaction: indexes a document after successful extraction
      - component: CopilotService
        interaction: retrieves chunks for grounded answers
    external_dependencies: []
    entities: []

  - name: Store
    summary: The single SQLite persistence adapter and owner of retention state.
    behaviour: >
      Owns the session/retention lifecycle primitives (Q1 = A): an epoch
      counter incremented by every wipe, the successful-upload completion
      order of retained documents, and transactional cascades. Startup wipe
      and session wipe empty the store in place — secure-delete on, all rows
      deleted, VACUUM, WAL checkpoint truncated — so deleted documents,
      chunks, and embeddings are not recoverable from the file (Q3 = B,
      NFR3). Deleting one tax year cascades to its slab sets, brackets,
      chunks, FTS rows, embeddings, and the conversation rows referencing
      that year (citations, tool calls, and their turns) in one transaction
      (FR6.2, FR6.6). The ApiLayer owns the atomic sequence around these
      primitives (ADR-004) under the single-flight gate, so no reader ever
      observes a half-uploaded or half-evicted year. Persistence writes made
      under a superseded epoch are refused, so work
      started before a wipe cannot write back afterwards (FR5.3).
    responsibilities:
      - All persistence for documents, slabs, chunks, embeddings, and conversation rows
      - Upload completion order and the retained-year set (at most two, FR6.1)
      - Startup/session wipe and per-year cascade deletion
      - Epoch guard for in-flight writes across a wipe
    depends_on: []
    dependents:
      - component: SlabExtractor
        interaction: persists through the persistence port
      - component: ApiLayer
        interaction: route-level reads, upload persistence, wipe and eviction calls
      - component: CopilotService
        interaction: turn/citation persistence and retrieval reads
      - component: HybridRetriever
        interaction: chunk/index writes and search candidate reads
    external_dependencies:
      - name: SQLite
        kind: database
        purpose: single-file local store including FTS5 and sqlite-vec indexes
    entities:
      - name: TaxDocument
        identifier: document_id
        attributes: [document_id, filename, tax_year, page_count, uploaded_at, upload_order]
      - name: DocumentChunk
        identifier: chunk_id
        attributes: [chunk_id, document_id, tax_year, page_number]
        references:
          - entity: TaxDocument
            owned_by: Store
            relationship: each chunk belongs to one stored document
      - name: EmbeddingRecord
        identifier: chunk_id
        attributes: [chunk_id, model, dimensions]
        references:
          - entity: DocumentChunk
            owned_by: Store
            relationship: each embedding indexes exactly one chunk

  - name: TaxEngine
    summary: Pure deterministic Decimal tax calculation and year-over-year diff.
    behaviour: >
      Unchanged arithmetic. yoy_diff already compares any two distinct years
      it is passed; callers supply the retained pair, so a non-consecutive
      retained pair (for example 2024 + 2026) diffs correctly (FR6.5).
    responsibilities:
      - calculate_tax with bucket reconciliation
      - yoy_diff for exactly two distinct years
    depends_on: []
    dependents:
      - component: ApiLayer
        interaction: simulate and diff endpoints
      - component: CopilotService
        interaction: the calculate_tax tool
    external_dependencies: []
    entities: []

  - name: CopilotService
    summary: Grounded copilot over retrieved chunks with the deterministic tool as its only calculator.
    behaviour: >
      Unchanged grounding and tool loop, except conversation retention: when
      the ApiLayer evicts a year, the Store cascade deletes that year's
      citations, tool calls, and any turn referencing the year through
      either (a turn referencing both years is deleted whole), so retained
      history never surfaces evicted-year figures (FR6.2). The service
      captures the store epoch when an answer starts; if a wipe superseded
      it, turn, tool-call, and citation persistence for that answer is
      refused and discarded, exactly as for uploads (FR5.3). After a wipe
      it retrieves nothing (FR5.4).
    responsibilities:
      - Retrieval-grounded answers with citations and abstention
      - Conversation persistence through the Store under the epoch guard
      - Defining which conversation rows reference a year, for eviction cleanup
    depends_on:
      - component: Store
        interaction: turn/tool-call/citation persistence under the epoch guard
        style: sync
      - component: TaxEngine
        interaction: calculate_tax tool calls
        style: sync
      - component: LocalModelClient
        interaction: chat and embedding calls
        style: sync
      - component: HybridRetriever
        interaction: retrieves chunks for grounded answers
        style: sync
    dependents:
      - component: ApiLayer
        interaction: chat endpoint
    external_dependencies: []
    entities:
      - name: ConversationTurn
        identifier: turn_id
        attributes: [turn_id, role, created_at]
      - name: ToolCall
        identifier: tool_call_id
        attributes: [tool_call_id, turn_id, tool_name, tax_year, filing_status]
        references:
          - entity: ConversationTurn
            owned_by: CopilotService
            relationship: each tool call belongs to one assistant turn
          - entity: SlabSet
            owned_by: SlabExtractor
            relationship: each calculate_tax tool call computed from the slab set of its tax year and filing status
      - name: Citation
        identifier: citation_id
        attributes: [citation_id, turn_id, chunk_id, doc_year, page_number]
        references:
          - entity: ConversationTurn
            owned_by: CopilotService
            relationship: each citation belongs to one assistant turn
          - entity: DocumentChunk
            owned_by: Store
            relationship: each citation points at the exact chunk it cites (chunk_id), whose year and page it also carries

  - name: ApiLayer
    summary: FastAPI composition root and HTTP surface, including the lifecycle endpoints.
    behaviour: >
      Loads AppConfiguration at startup, calls the Store wipe before serving,
      and seeds nothing (FR4.1, FR4.2). It is the atomic owner of the upload
      sequence (ADR-004): parse once here and hand the ParseResult to the
      SlabExtractor as data; refuse a tax year already retained before
      extraction runs (FR6.3); extract under the current store epoch; persist
      the bundle and index it through the HybridRetriever; then, only after
      full success, trigger the Store eviction cascade when a third distinct
      year arrives (FR6.2, FR6.4). Failure handling: a failed parse, duplicate
      refusal, failed extraction, or failed indexing changes nothing retained
      (indexing failure deletes the just-persisted bundle as compensation);
      the eviction cascade is one Store transaction including conversation
      cleanup, so its failure leaves the old year intact and the new bundle
      is compensated away rather than leaving three years. The whole sequence
      runs under the single-flight gate, so no reader observes a partial
      upload or eviction. It exposes the idempotent reset/end-session
      operation: a beacon reset is accepted into a pending wipe (10 s grace,
      cancelled by any live tab registration or heartbeat during the grace)
      instead of being rejected while busy, and executes through the
      single-flight gate once in-flight work settles (FR5.2, FR5.3). The
      sample=true ingestion path is removed with the button (ADR-005): only
      explicit file uploads populate the app (FR4.3). /diff takes the explicit
      retained pair from the client (FR6.5).
    responsibilities:
      - Route handling, validation, and the single error envelope
      - Startup wipe invocation with no seeding
      - Upload orchestration: duplicate refusal, epoch capture, FIFO eviction trigger
      - Reset/end-session and tab registration endpoints
      - Composition of all components at startup
    depends_on:
      - component: AppConfiguration
        interaction: loads settings at startup and injects them into constructed components
        style: sync
      - component: PdfPreParser
        interaction: parses the upload exactly once, then hands the ParseResult to the SlabExtractor as data
        style: sync
      - component: SlabExtractor
        interaction: runs extraction on the parsed result
        style: sync
      - component: HybridRetriever
        interaction: indexes the document after successful extraction
        style: sync
      - component: Store
        interaction: retention reads, persistence, wipe, and eviction cascade
        style: sync
      - component: TaxEngine
        interaction: simulate and diff endpoints
        style: sync
      - component: CopilotService
        interaction: chat endpoint
        style: sync
    dependents:
      - component: ApiClient
        interaction: serves the typed HTTP client the workspace uses
    external_dependencies: []
    entities: []

  - name: ApiClient
    summary: Typed web HTTP client with the single-flight queue.
    behaviour: >
      Serialises requests as today and adds the session calls: tab
      registration on load and the end-session reset via a beacon that
      survives page unload. The beacon bypasses this client's queue (a dying
      page cannot queue), so the server accepts it as a pending wipe rather
      than a busy 429 it could never retry; the server epoch guard owns the
      discarded-writes decision (FR5.3).
    responsibilities:
      - Typed HTTP calls and envelope mapping
      - Session registration and end-session beacon transport
    depends_on:
      - component: ApiLayer
        interaction: HTTP calls to the TaxLens API over loopback
        style: sync
    dependents:
      - component: WorkspaceShell
        interaction: all browser-to-API calls
    external_dependencies: []
    entities: []

  - name: WorkspaceShell
    summary: The stateful web container: year state, upload lifecycle, tab session, and layout.
    behaviour: >
      Starts in the empty state with no Load Sample button (FR4.2, FR4.3,
      FR4.4) and shows the tax year of everything retained (FR7.1). Maintains
      the client-side tab registry (Q2 = A): each tab holds an id in
      sessionStorage, registers itself in a shared localStorage registry with
      a last-seen timestamp refreshed by a heartbeat every 5 s while open;
      entries unseen for 30 s are stale and pruned on every load/unload
      update. Pagehide removes its own entry and, when the registry is then
      empty, sends the end-session beacon. The server holds that wipe for a
      10 s grace (longer than a local reload, far shorter than a session);
      any live tab registration or heartbeat during the grace cancels it —
      not only the same tab id, which makes duplicated tab ids harmless.
      localStorage is per browser profile and origin; the app assumes the
      single-profile local setup it already requires (ADR-002). (FR5.2). Compare uses the two retained years (lesser retained year as
      the earlier side), never uploaded-minus-one (FR6.5). The upload
      dropzone inside the shell is keyboard- and assistive-technology-
      operable with no jsx-a11y violations (FR3.1).
    responsibilities:
      - Year/status/income UI state and the retained-year pair
      - Client-side tab registry and last-tab end-session signal
      - Upload notice, year badges, and empty/error states
      - Composition of the split-pane presentation components
    depends_on:
      - component: ApiClient
        interaction: every API call including session registration
        style: sync
    dependents: []
    external_dependencies: []
    entities:
      - name: TabRegistration
        identifier: tab_id
        attributes: [tab_id, last_seen_at]
```

## Part B - Human-Readable View

### Component Diagram

```mermaid
flowchart TD
    WS[WorkspaceShell] --> AC[ApiClient]
    AC -->|HTTP| AL[ApiLayer]
    AL --> CFG[AppConfiguration]
    AL --> PP[PdfPreParser]
    AL --> SE[SlabExtractor]
    AL --> HR[HybridRetriever]
    AL --> ST[Store]
    AL --> TE[TaxEngine]
    AL --> CS[CopilotService]
    SE -->|ParseResult hand-off| PP
    SE --> LC[LocalModelClient]
    SE --> ST
    HR --> LC
    HR --> ST
    CS --> ST
    CS --> TE
    CS --> LC
    CS --> HR
    LC --> CFG
```

Text fallback: the browser shell reaches the API layer only through the typed client over HTTP. Inside the server, the API layer loads configuration, parses once and hands the result to the extractor, indexes through the hybrid retriever, and drives the store, tax engine, and copilot; the extractor uses the model client and store; the copilot uses the retriever, store, engine, and model client; the model client is constructed from configuration. The store and model client are leaves over SQLite and the loopback model endpoint.

### Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| PdfPreParser | Deterministic PDF pre-parse with provenance | — | SlabExtractor, ApiLayer | ParsedTable, DeductionSource |
| SlabExtractor | Schema-constrained extraction and invariants | PdfPreParser, LocalModelClient, Store | ApiLayer | SlabSet, TaxBracket |
| AppConfiguration | Runtime settings and defaults | — | ApiLayer, LocalModelClient | — |
| LocalModelClient | Loopback model transport | AppConfiguration | SlabExtractor, CopilotService, HybridRetriever | — |
| HybridRetriever | Chunking, embedding, indexing, and search | LocalModelClient, Store | ApiLayer, CopilotService | — |
| Store | Persistence and retention lifecycle primitives | — | SlabExtractor, ApiLayer, CopilotService, HybridRetriever | TaxDocument, DocumentChunk, EmbeddingRecord |
| TaxEngine | Pure Decimal tax math and diff | — | ApiLayer, CopilotService | — |
| CopilotService | Grounded chat and conversation retention | Store, TaxEngine, LocalModelClient, HybridRetriever | ApiLayer | ConversationTurn, ToolCall, Citation |
| ApiLayer | HTTP surface, startup wipe, upload/reset orchestration | AppConfiguration, PdfPreParser, SlabExtractor, HybridRetriever, Store, TaxEngine, CopilotService | ApiClient | — |
| ApiClient | Typed HTTP client and session transport | ApiLayer | WorkspaceShell | — |
| WorkspaceShell | Web state container and tab registry | ApiClient | — | TabRegistration |

### Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| ParsedTable | PdfPreParser | table_id | table_id, page_number, detected_status | — |
| DeductionSource | PdfPreParser | deduction_source_id (table + filing status) | deduction_source_id, filing_status, amount, page_number, tax_year | ParsedTable (PdfPreParser) |
| SlabSet | SlabExtractor | slab_set_id | slab_set_id, tax_year, filing_status, standard_deduction, document_id | TaxDocument (Store) |
| TaxBracket | SlabExtractor | bracket_id | bracket_id, rate_pct, min_income, max_income, source_page | SlabSet (SlabExtractor) |
| TaxDocument | Store | document_id | document_id, filename, tax_year, page_count, uploaded_at, upload_order | — |
| DocumentChunk | Store | chunk_id | chunk_id, document_id, tax_year, page_number | TaxDocument (Store) |
| EmbeddingRecord | Store | chunk_id | chunk_id, model, dimensions | DocumentChunk (Store) |
| ConversationTurn | CopilotService | turn_id | turn_id, role, created_at | — |
| ToolCall | CopilotService | tool_call_id | tool_call_id, turn_id, tool_name, tax_year, filing_status | ConversationTurn (CopilotService), SlabSet (SlabExtractor) |
| Citation | CopilotService | citation_id | citation_id, turn_id, chunk_id, doc_year, page_number | ConversationTurn (CopilotService), DocumentChunk (Store) |
| TabRegistration | WorkspaceShell | tab_id | tab_id, last_seen_at | — |

### External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| PdfPreParser | pdfplumber | other | PDF page and table extraction |
| LocalModelClient | Ollama OpenAI-compatible API | third-party-api | Local chat completion and embeddings on loopback |
| Store | SQLite | database | Single-file store with FTS5 and sqlite-vec indexes |

### Rationale

| Component | Why it is a separate building block |
|---|---|
| PdfPreParser | Distinct lifecycle (stateless per document) and change rate (document formats); owns reading correctness without any model or persistence |
| SlabExtractor | Distinct concern (model interaction and reply validity); owns extraction invariants and confidence |
| AppConfiguration | Single owner of shipped defaults (model, budget, timeouts) so FR1.1/FR1.2 live in one tested place |
| LocalModelClient | The single outbound adaptation point, so endpoint/timeout changes never ripple |
| HybridRetriever | Restored as the named owner of chunking/embedding/indexing and search, called by the ApiLayer after extraction and by the CopilotService for retrieval |
| Store | Single owner of retention state — upload order, epoch, wipe, and cascades must be atomic in one place (ADR-001, ADR-004) |
| TaxEngine | Pure math with no I/O; unchanged by this work except its callers now pass the retained pair |
| CopilotService | Owns conversation semantics, including which rows an eviction must delete (FR6.2) |
| ApiLayer | Composition root and the only place startup, upload, and reset orchestration meet |
| ApiClient | Transport and queue behaviour isolated from UI state |
| WorkspaceShell | Only stateful web component; the tab registry is browser-side state with its own lifecycle (ADR-002) |

Component-boundary options considered for the lifecycle placement are recorded as ADR-001 in `decisions.md` (alternatives rejected there); no other decomposition had more than one viable form at this depth.
