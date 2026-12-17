# Components - TaxLens AI

## Upstream Inputs

- `requirements` - FR1-FR7, NFR1-NFR7
- `stories` - US1.1-US7.1
- `team-practices` - testing posture, code style, local-only deployment

## Part A - Machine-Readable Catalogue

```yaml
components:
  - name: ApiLayer
    summary: FastAPI HTTP surface for extraction, simulation, YoY diff and copilot routes.
    behaviour: >
      Exposes REST endpoints (POST /documents, GET /slabs, POST /simulate,
      POST /chat, GET /diff), validates request payloads with Pydantic, maps
      domain errors to structured HTTP errors, and enforces the 10 MB/50-page
      upload cap, the 4-document cap and the one-concurrent-request limit.
      Holds no business logic.
    responsibilities:
      - Route handling and request validation
      - Error mapping to plain messages
    depends_on:
      - component: PdfPreParser
        interaction: ingest uploaded documents
        style: sync
      - component: SlabExtractor
        interaction: trigger extraction and serve persisted slab reads
        style: sync
      - component: TaxEngine
        interaction: simulate and YoY endpoints
        style: sync
      - component: CopilotService
        interaction: chat endpoint
        style: sync
    dependents:
      - component: SimulatorPanel
        interaction: POST /simulate
      - component: SlabTable
        interaction: GET /slabs, GET /diff
      - component: CopilotDock
        interaction: POST /chat, POST /documents
      - component: WorkspaceShell
        interaction: GET /slabs, POST /documents
    external_dependencies: []
    entities: []

  - name: PdfPreParser
    summary: Deterministic PDF table extraction into clean Markdown with provenance.
    behaviour: >
      Uses pdfplumber (chosen over Docling for lighter footprint and pure-Python
      local install) to extract tables page by page, converts them to Markdown,
      records document, year, page and table index per row, and refuses corrupt,
      encrypted or table-less PDFs with a specific message.
    responsibilities:
      - PDF validation and table extraction
      - Markdown table normalization with provenance
    depends_on:
      - component: StorageRepository
        interaction: persist documents and parsed tables
        style: sync
    dependents:
      - component: ApiLayer
        interaction: upload ingestion
      - component: SlabExtractor
        interaction: consume clean Markdown tables
    external_dependencies: []
    entities:
      - name: TaxDocument
        identifier: document_id
        attributes: [document_id, filename, tax_year, page_count, table_count, uploaded_at]

  - name: SlabExtractor
    summary: Qwen JSON-schema extraction of tax slabs with invariant validation.
    behaviour: >
      Calls LocalModelClient with a JSON-schema response_format over the
      pre-parsed Markdown, populates TaxYearSchema, and refuses any set that
      fails invariants (non-contiguous brackets, non-ascending rates, bounded
      final bracket, negative deduction) naming the violated rule. When
      extraction succeeds but fields are missing, it still persists the set
      and marks it with a confidence flag (full | partial) that the UI shows.
    responsibilities:
      - Structured extraction prompt and schema validation
      - Invariant checks
      - Partial-result confidence flag
      - Persisting slabs per year and filing status
      - Serving persisted slab reads to the API layer
    depends_on:
      - component: LocalModelClient
        interaction: chat completion with response_format
        style: sync
      - component: StorageRepository
        interaction: persist tax years and brackets
        style: sync
      - component: PdfPreParser
        interaction: read parsed Markdown tables
        style: sync
    dependents:
      - component: ApiLayer
        interaction: extraction and slab reads
    external_dependencies: []
    entities:
      - name: TaxYear
        identifier: slab_set_id
        attributes: [slab_set_id, tax_year, filing_status, currency, document_id]
        references:
          - entity: TaxDocument
            owned_by: PdfPreParser
            relationship: each slab set is extracted from one document
      - name: TaxBracket
        identifier: bracket_id
        attributes: [bracket_id, rate_pct, min_income, max_income, source_page]
        references:
          - entity: TaxYear
            owned_by: SlabExtractor
            relationship: each bracket belongs to one slab set (tax year + filing status)
      - name: StandardDeduction
        identifier: deduction_id
        attributes: [deduction_id, amount, source_page]
        references:
          - entity: TaxYear
            owned_by: SlabExtractor
            relationship: each deduction belongs to one slab set (tax year + filing status)

  - name: TaxEngine
    summary: Pure deterministic tax computation and YoY diff. No persistence, no LLM.
    behaviour: >
      calculate_tax(income, filing_status, year) is a pure function returning
      total tax, effective rate, marginal bracket, taxable income and per-bracket
      buckets. The YoY diff returns per-bracket threshold deltas and the
      deduction delta for exactly two years. It performs all arithmetic in the
      system; the LLM never does.
    responsibilities:
      - Bracket math and KPI derivation
      - YoY threshold and deduction deltas
    depends_on:
      - component: StorageRepository
        interaction: read persisted slabs
        style: sync
    dependents:
      - component: ApiLayer
        interaction: simulate and diff endpoints
      - component: CopilotService
        interaction: calculate_tax tool
    external_dependencies: []
    entities: []

  - name: RagIndexer
    summary: Chunks rule text and maintains the hybrid BM25 + vector index.
    behaviour: >
      Splits rule and footnote text into chunks carrying year, page and section
      metadata, requests embeddings from LocalModelClient, writes vectors to
      sqlite-vec and tokens to FTS5, and serves hybrid retrieval with rank
      fusion. Re-indexes a document atomically on replace.
    responsibilities:
      - Chunking with metadata
      - Embedding persistence and hybrid retrieval queries
    depends_on:
      - component: LocalModelClient
        interaction: embedding requests
        style: sync
      - component: StorageRepository
        interaction: persist chunks, vectors, FTS rows
        style: sync
    dependents:
      - component: CopilotService
        interaction: retrieval for grounded answers
    external_dependencies: []
    entities:
      - name: DocumentChunk
        identifier: chunk_id
        attributes: [chunk_id, tax_year, page_number, section_title, text]
        references:
          - entity: TaxDocument
            owned_by: PdfPreParser
            relationship: each chunk comes from one document
      - name: EmbeddingRecord
        identifier: embedding_id
        attributes: [embedding_id, model_name, dimensions]
        references:
          - entity: DocumentChunk
            owned_by: RagIndexer
            relationship: each embedding vectorizes one chunk

  - name: CopilotService
    summary: Grounded Q&A with tool calling, citations, and explicit abstention.
    behaviour: >
      Retrieves chunks via RagIndexer, builds a bounded prompt (last 4 turns
      max), lets Qwen call calculate_tax as a native tool, assembles answers
      whose every factual claim carries a [Doc Year, Page X] citation, and
      returns an explicit abstention when documents and tools cannot answer.
      Never performs arithmetic itself.
    responsibilities:
      - Prompt assembly and tool-call loop
      - Citation assembly and abstention policy
      - Conversation turn tracking
    depends_on:
      - component: LocalModelClient
        interaction: chat completions with tools
        style: sync
      - component: RagIndexer
        interaction: hybrid retrieval
        style: sync
      - component: TaxEngine
        interaction: calculate_tax tool execution
        style: sync
      - component: StorageRepository
        interaction: persist turns
        style: sync
    dependents:
      - component: ApiLayer
        interaction: chat route
    external_dependencies: []
    entities:
      - name: ConversationTurn
        identifier: turn_id
        attributes: [turn_id, role, content, tool_calls, created_at]
      - name: Citation
        identifier: citation_id
        attributes: [citation_id, doc_year, page_number, target_row]
        references:
          - entity: ConversationTurn
            owned_by: CopilotService
            relationship: each citation belongs to one assistant turn

  - name: StorageRepository
    summary: Single owner of local persistence over SQLite (with sqlite-vec and FTS5).
    behaviour: >
      Opens one local database file, runs schema migrations, and exposes typed
      read/write operations for documents, tax years, brackets, deductions,
      chunks, embeddings and turns. All writes are transactional; nothing
      leaves the machine.
    responsibilities:
      - Connection and migration management
      - Typed CRUD for all persisted entities
    depends_on: []
    dependents:
      - component: PdfPreParser
        interaction: persist documents
      - component: SlabExtractor
        interaction: persist slabs
      - component: TaxEngine
        interaction: read slabs
      - component: RagIndexer
        interaction: persist/query index
      - component: CopilotService
        interaction: persist turns
    external_dependencies:
      - name: SQLite (with sqlite-vec and FTS5 extensions)
        kind: database
        purpose: Local relational + vector + full-text store
    entities: []

  - name: LocalModelClient
    summary: One OpenAI-compatible client for Qwen chat and local embeddings.
    behaviour: >
      Reads LOCAL_LLM_BASE_URL (default http://localhost:11434/v1),
      LOCAL_QWEN_MODEL and LOCAL_EMBEDDING_MODEL from .env, issues chat
      completions (with JSON-schema response_format and tool definitions) and
      embedding requests, applies timeouts and one retry, and maps failures
      (unreachable endpoint, missing model, timeout) to typed errors with
      plain messages. It is the only component that talks to the model server.
    responsibilities:
      - Endpoint configuration and HTTP transport
      - Chat, tool-call and embedding request shapes
      - Timeout, retry and error mapping
    depends_on: []
    dependents:
      - component: SlabExtractor
        interaction: extraction completions
      - component: RagIndexer
        interaction: embeddings
      - component: CopilotService
        interaction: grounded chat with tools
    external_dependencies:
      - name: Ollama OpenAI-compatible endpoint
        kind: third-party-api
        purpose: Local Qwen inference and local embedding models
    entities: []

  - name: WorkspaceShell
    summary: Next.js app shell - navbar, layout, global state, data fetching.
    behaviour: >
      Renders the 56 px navbar (brand, tax-year and filing-status segments,
      load-sample and upload actions) over the 60/40 split, owns selected year
      and status, fetches slabs once per change, and distributes state to the
      panels. Stacks to one column below 900 px.
    responsibilities:
      - Layout and navigation
      - Shared selection state
      - Document upload orchestration
    depends_on:
      - component: SimulatorPanel
        interaction: render simulator with income state
        style: sync
      - component: SlabTable
        interaction: render table with slab data
        style: sync
      - component: CopilotDock
        interaction: render chat dock
        style: sync
      - component: ApiLayer
        interaction: GET /slabs, POST /documents
        style: sync
    dependents: []
    external_dependencies: []
    entities: []

  - name: SimulatorPanel
    summary: Income slider, preset chips, KPI cards, reconciliation strip and stacked bracket bar.
    behaviour: >
      Debounces slider input, calls POST /simulate, renders the three KPI
      cards (tabular figures), the reconciliation strip, the stacked bar with
      legend and the zero-income state, and announces updates via
      aria-live="polite".
    responsibilities:
      - Income input and presets
      - KPI, reconciliation and bar rendering
    depends_on:
      - component: ApiLayer
        interaction: POST /simulate
        style: sync
    dependents:
      - component: WorkspaceShell
        interaction: mounted in the left canvas
    external_dependencies: []
    entities: []

  - name: SlabTable
    summary: Extracted slabs table with marginal row, YoY deltas and provenance.
    behaviour: >
      Renders rate, bracket, in-bucket, owed, YoY delta and provenance rows
      with a total footer, marks the marginal row "YOU ARE HERE", shows the
      prior -> uploaded bracket text in compare mode, renders empty, error,
      partial and loading states, and exposes a scroll-and-flash API the
      citation bridge uses. Becomes stacked cards below 900 px.
    responsibilities:
      - Slab data presentation and states
      - Row highlight target for citations
    depends_on:
      - component: ApiLayer
        interaction: GET /slabs, GET /diff
        style: sync
    dependents:
      - component: WorkspaceShell
        interaction: mounted in the left canvas
      - component: CopilotDock
        interaction: citation highlight requests
    external_dependencies: []
    entities: []

  - name: CopilotDock
    summary: Chat dock - message feed, tool traces, citation pills, composer, reset.
    behaviour: >
      Sends messages to POST /chat, renders user and assistant bubbles, the
      collapsible tool-call trace, and citation pills that ask SlabTable to
      scroll to and flash the matching row. Keeps at most 4 turns of context,
      supports Reset, suggested prompts, and the unanswerable reply (no pills,
      input stays enabled). Input is disabled while no documents are indexed.
    responsibilities:
      - Chat feed and composer
      - Tool trace and citation rendering
      - Citation bridge to the table
    depends_on:
      - component: ApiLayer
        interaction: POST /chat
        style: sync
      - component: SlabTable
        interaction: highlight a cited row
        style: event
    dependents:
      - component: WorkspaceShell
        interaction: mounted in the right dock
    external_dependencies: []
    entities: []
```

## Part B - Human-Readable View

### Component Diagram

```mermaid
graph TD
  subgraph Frontend[Next.js Frontend]
    WS[WorkspaceShell]
    SP[SimulatorPanel]
    ST[SlabTable]
    CD[CopilotDock]
  end
  subgraph Backend[FastAPI Backend]
    API[ApiLayer]
    PP[PdfPreParser]
    SE[SlabExtractor]
    TE[TaxEngine]
    RI[RagIndexer]
    CS[CopilotService]
    SR[StorageRepository]
    LMC[LocalModelClient]
  end
  WS --> SP
  WS --> ST
  WS --> CD
  WS -->|GET /slabs, POST /documents| API
  SP -->|POST /simulate| API
  ST -->|GET /slabs, GET /diff| API
  CD -->|POST /chat| API
  CD -.->|highlight event| ST
  API --> PP
  API --> SE
  API --> TE
  API --> CS
  PP --> SR
  SE --> PP
  SE --> LMC
  SE --> SR
  TE --> SR
  RI --> LMC
  RI --> SR
  CS --> LMC
  CS --> RI
  CS --> TE
  CS --> SR
  SR --> DB[(SQLite + sqlite-vec + FTS5)]
  LMC --> OLL[(Ollama OpenAI-compatible)]
```

### Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| ApiLayer | REST surface | PdfPreParser, SlabExtractor, TaxEngine, CopilotService | SimulatorPanel, SlabTable, CopilotDock, WorkspaceShell | none |
| PdfPreParser | Deterministic table extraction | StorageRepository | ApiLayer, SlabExtractor | TaxDocument |
| SlabExtractor | Qwen schema extraction + invariants | LocalModelClient, StorageRepository, PdfPreParser | ApiLayer | TaxYear, TaxBracket, StandardDeduction |
| TaxEngine | Pure tax math + YoY diff | StorageRepository | ApiLayer, CopilotService | none |
| RagIndexer | Chunking + hybrid index | LocalModelClient, StorageRepository | CopilotService | DocumentChunk, EmbeddingRecord |
| CopilotService | Grounded Q&A, tools, citations | LocalModelClient, RagIndexer, TaxEngine, StorageRepository | ApiLayer | ConversationTurn, Citation |
| StorageRepository | Local persistence owner | none | PdfPreParser, SlabExtractor, TaxEngine, RagIndexer, CopilotService | none |
| LocalModelClient | Qwen + embeddings transport | none | SlabExtractor, RagIndexer, CopilotService | none |
| WorkspaceShell | App shell, navbar, shared state | SimulatorPanel, SlabTable, CopilotDock, ApiLayer | none | none |
| SimulatorPanel | Slider, KPIs, bar | ApiLayer | WorkspaceShell | none |
| SlabTable | Slabs table + states | ApiLayer | WorkspaceShell, CopilotDock | none |
| CopilotDock | Chat, citations, bridge | ApiLayer, SlabTable | WorkspaceShell | none |

### Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| TaxDocument | PdfPreParser | document_id | document_id, filename, tax_year, page_count, table_count, uploaded_at | none |
| TaxYear | SlabExtractor | slab_set_id | slab_set_id, tax_year, filing_status, currency, document_id | TaxDocument (PdfPreParser): each slab set is extracted from one document |
| TaxBracket | SlabExtractor | bracket_id | bracket_id, rate_pct, min_income, max_income, source_page | TaxYear (SlabExtractor): each bracket belongs to one slab set (year + status) |
| StandardDeduction | SlabExtractor | deduction_id | deduction_id, amount, source_page | TaxYear (SlabExtractor): each deduction belongs to one slab set (year + status) |
| DocumentChunk | RagIndexer | chunk_id | chunk_id, tax_year, page_number, section_title, text | TaxDocument (PdfPreParser): each chunk comes from one document |
| EmbeddingRecord | RagIndexer | embedding_id | embedding_id, model_name, dimensions | DocumentChunk (RagIndexer): each embedding vectorizes one chunk |
| ConversationTurn | CopilotService | turn_id | turn_id, role, content, tool_calls, created_at | none |
| Citation | CopilotService | citation_id | citation_id, doc_year, page_number, target_row | ConversationTurn (CopilotService): each citation belongs to one assistant turn |

### External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| StorageRepository | SQLite (with sqlite-vec and FTS5 extensions) | database | Local relational, vector and full-text store |
| LocalModelClient | Ollama OpenAI-compatible endpoint | third-party-api | Local Qwen inference and local embedding models |

### Rationale

| Component | Why It Is a Separate Building Block |
|---|---|
| ApiLayer | Distinct concern (HTTP contract) and change rate (routes evolve independently of logic) |
| PdfPreParser | Deterministic extraction has its own lifecycle and failure modes, independent of the model |
| SlabExtractor | Owns the riskiest LLM-facing logic and the tax data entities |
| TaxEngine | Pure, stateless, and the only arithmetic authority - must be testable in isolation |
| RagIndexer | Owns the retrieval index and its entities; changes with embedding strategy |
| CopilotService | Owns the grounded conversation, tool loop and citations |
| StorageRepository | Single persistence owner keeps data ownership unambiguous |
| LocalModelClient | Single integration point for the model server; isolates endpoint config and error mapping |
| WorkspaceShell | Owns layout and shared selection state |
| SimulatorPanel | Distinct interactive surface with its own render lifecycle |
| SlabTable | Distinct display surface and the citation target |
| CopilotDock | Distinct conversational surface owning the citation bridge |

Only one decomposition was viable after the design interview selected the detailed option (six backend components, four frontend), so no boundary-option block applies; the alternatives are recorded in `decisions.md`.

## Assumptions & Open Questions

None.
