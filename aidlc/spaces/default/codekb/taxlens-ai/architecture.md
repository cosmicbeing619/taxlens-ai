# Architecture - TaxLens AI

## System Overview

TaxLens AI is a three-part local application that runs entirely on one machine:

- **U1 - extraction library** (`u1_extraction`): a deterministic pdfplumber
  pre-parser and a schema-constrained slab extractor that talks to a local model
  only through a port.
- **U2 - API service** (`u2_api`): a FastAPI process that owns the REST surface,
  the deterministic Decimal tax engine, hybrid retrieval, the grounded copilot
  and the SQLite store, and that supplies U1's port implementations.
- **U3 - web workspace** (`web`): a Next.js 15 App Router single-page split-pane
  UI that consumes only the HTTP contract.

Two contracts hold the parts together:

- **Contract 1** (`u1_extraction.models`, `.errors`, `.ports`): the shared
  Pydantic domain models, the typed errors, and the two structural Protocols U2
  implements. U2 imports these and never redefines them.
- **Contract 2** (`u2_api.models` DTOs plus the `{code, message, detail?}`
  envelope): the REST surface U3 consumes, mirrored as a checked-in OpenAPI 3.1
  snapshot at `web/openapi/taxlens-api.json` from which
  `web/src/lib/api-types.ts` is generated.

The only outbound network target in the whole tree is
`LOCAL_LLM_BASE_URL` (default `http://localhost:11434/v1`), and
`Settings.validate()` refuses to start unless that host resolves to loopback.

## Architectural Style

**A modular monolith with a hexagonal core and a ports-and-adapters seam
between the two Python packages.** Evidence:

- One deployable API process. `create_app()` is a composition root that
  constructs `Store`, `LocalModelClient`, `U1ExtractionPipeline`, `Retriever`
  and `Copilot` and hangs them on `app.state`
  (`u2_api/main.py:233-267`). There is no service mesh, queue or second
  process.
- Hexagonal seam: `u1_extraction/ports.py` declares `ModelClientPort` and
  `PersistencePort` as `runtime_checkable` Protocols; `u2_api/model_client.py`
  and `u2_api/store.py` satisfy them **structurally, without inheritance**.
  `SlabExtractor(model_client, persistence)` therefore has no import of either
  adapter, and both suites substitute fakes.
- Dependency inversion at the process boundary too: `ExtractionPipeline` is a
  Protocol (`u2_api/main.py:91-96`) and `create_app` accepts
  `settings`, `store`, `model_client` and `extraction_pipeline` as injectable
  arguments, which is how the whole U2 suite runs without a model or a real
  PDF.
- Layered inside each package: route/controller (`main.py`) -> use case
  (`copilot.py`, `retrieval.py`, `engine.py`, `extractor.py`) -> adapter
  (`store.py`, `model_client.py`) -> domain (`models.py`).
- The web app is a client-side state machine over one typed client; it holds no
  server logic and imports no Python-derived code except generated types.

Not microservices: there is one SQLite file, one process and one semaphore. Not
serverless: `make serve` runs uvicorn on loopback.

## Component Relationships

```mermaid
flowchart TD
    subgraph Browser["Browser on localhost:3000"]
        UI["Next.js App Router UI web/src"]
    end

    subgraph Service["FastAPI process on 127.0.0.1:8000"]
        MAIN["u2_api.main routes and middleware"]
        PIPE["U1ExtractionPipeline adapter"]
        COP["u2_api.copilot"]
        RET["u2_api.retrieval"]
        ENG["u2_api.engine pure Decimal math"]
        MC["u2_api.model_client"]
        STORE["u2_api.store SQLite FTS5 sqlite-vec"]
    end

    subgraph Extraction["U1 extraction library"]
        PARSE["u1_extraction.parser pdfplumber"]
        EXTR["u1_extraction.extractor"]
        MODELS["u1_extraction.models Contract 1"]
        PORTS["u1_extraction.ports"]
    end

    subgraph Machine["This machine only"]
        OLLAMA["Ollama OpenAI-compatible endpoint"]
        DB[("taxlens.db")]
    end

    UI -->|"HTTP JSON and multipart"| MAIN
    MAIN --> PIPE
    PIPE --> PARSE
    PIPE --> EXTR
    PARSE --> MODELS
    EXTR --> MODELS
    EXTR --> PORTS
    PORTS -.->|"satisfied by"| MC
    PORTS -.->|"satisfied by"| STORE
    MAIN --> COP
    MAIN --> RET
    MAIN --> STORE
    MAIN --> ENG
    COP --> RET
    COP --> ENG
    COP --> STORE
    RET --> STORE
    RET --> MC
    MC --> OLLAMA
    STORE --> DB
```

**Text fallback** - the browser calls the FastAPI process over HTTP only. Inside
that process, `u2_api.main` is the composition root and the only holder of
`app.state`; it drives the `U1ExtractionPipeline` adapter, the copilot, the
retriever, the tax engine and the store. The pipeline adapter drives U1's
`PdfPreParser` then `SlabExtractor`; the extractor depends on
`u1_extraction.ports`, which `u2_api.model_client` and `u2_api.store` satisfy
structurally. Both the retriever and the copilot reach the model client; the
copilot and the store both reach the engine (the copilot calls `calculate_tax`
directly). Only `u2_api.model_client` reaches Ollama, and only `u2_api.store`
reaches `taxlens.db`.

## Data Flow

Two data paths meet in the store.

**Write path (ingestion).** PDF bytes -> pdfplumber pages -> text grids ->
Markdown tables with provenance -> normalized rows and deduction candidates ->
prompt (tables plus JSON schema) -> model reply -> validated and invariant-checked
slab sets -> `documents` + `slab_sets` + `brackets` rows -> chunked rule text ->
local embeddings -> `chunks` + `chunks_fts` + `embeddings`.

**Read path (interaction).** A slider change -> `POST /simulate` -> `get_slabs`
-> `calculate_tax` -> reconciled `SimulationResponse`. A question ->
`POST /chat` -> question embedding plus FTS match -> RRF fusion -> top-5 chunks
-> prompt with `<document>` tags -> bounded `calculate_tax` tool loop -> grounding
check -> `turns` + `tool_calls` + `citations` -> `ChatResponse`.

Provenance travels with the data the whole way: a bracket carries
`source_page` and `source_table_id` from the parser, a chunk carries
`document_id`, `tax_year` and `page`, and a citation carries `doc_year`, `page`
and `target_row` so the UI can flash the cited slab row.

## Key Design Decisions

1. **Deterministic parsing before any model call.** Candidate recognition is by
   cell pattern, so header wording and prompt engineering cannot change which
   table is treated as a bracket table. Consequence: a page whose tables do not
   yield a percent-plus-dollar-range pattern is refused rather than guessed at.
2. **The model never computes.** `engine.calculate_tax` is pure, I/O-free
   (`tests_u2/test_engine.py` asserts the module imports neither `httpx` nor
   `sqlite3`), and the copilot's only tool is that function. Every number in a
   chat answer is checked against a tool result or a retrieved chunk.
3. **Decimal everywhere inside the domain, float only at the edges.** U1's
   contract models use floats; `from_boundary(value) = Decimal(str(value))`
   unwraps them exactly once. `Money` refuses a float outright; `InputMoney`
   converts a JSON number once; `DisplayMoney` serialises back to a number.
4. **One shared SQLite file, one connection, WAL.** A single `threading.RLock`
   plus `with self._conn` makes each multi-row write one transaction, which is
   how `save_slab_set`'s replace and `save_chunks`' index swap stay atomic.
5. **Single-flight concurrency with an explicit 429.** The API allows one
   request at a time (`asyncio.Semaphore(1)`) and returns 429 with
   `Retry-After: 1` beyond it; the web client serialises every call through one
   FIFO queue and retries once on 429. This keeps a local single-GPU model from
   being asked to do two generations at once.
6. **Structural typing instead of a shared base class.** U2 needs no import of
   U1's adapters, and U1 needs no knowledge of SQLite or httpx, which is what
   makes both suites run without a model or a network.
7. **Refusal as a first-class outcome.** Five refusal codes plus typed
   `ModelUnavailable` and `PersistenceError`, all rendered through one envelope,
   with a catch-all that never leaks a stack trace.
8. **Local-only by construction.** Loopback validation at startup, a single
   allowed CORS origin, a `0700` data directory, a CSP that permits exactly the
   configured API origin, and a log formatter that whitelists fields and never
   includes document text.

## Improvement Opportunities

- **The extraction port is bypassed by the route.** `SlabExtractor.extract`
  already persists through `PersistencePort`, and `upload_document` then saves
  each set again (`u2_api/main.py:429-430`). A single owner of the write would
  remove the duplicate pass.
- **Two independent retry policies.** The extractor retries once on
  `timeout`/`unreachable` and `LocalModelClient` retries once on the same
  reasons, so one logical model call can hit the server up to four times. The
  budget for the whole request is 60 s per attempt with no overall deadline.
- **The route layer does I/O inline.** `_check_upload_caps` opens the PDF with
  pdfplumber, and U1 re-opens it, so a capped upload is parsed twice. It also
  reads `file.file.read()` fully into memory before the 10 MB check is applied.
- **`app.state` as a service locator.** Dependencies are resolved by string key
  inside every route rather than by FastAPI's `Depends`, which is simple and
  testable but invisible to the type checker and to OpenAPI.
- **Contract drift is possible.** The OpenAPI snapshot is checked in and
  nothing regenerates it from the running app, so `web/src/lib/api-types.ts`
  can fall behind `u2_api/main.py` without any signal.
- **No CI.** Lint, type, coverage and accessibility gates exist only as local
  `make` targets.

## Interaction Diagrams

### 1. Business transaction: ingest a tax document and produce slab sets

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant UI as web UI
    participant API as u2_api.main
    participant P as PdfPreParser
    participant X as SlabExtractor
    participant M as LocalModelClient
    participant O as Ollama
    participant S as Store

    U->>UI: choose a PDF or click Load Sample Docs
    UI->>API: POST /documents with a file or sample=true
    API->>API: single-flight semaphore then size page and document caps
    API->>P: parse the stream with a fresh document_id
    P->>P: read pages, recognize candidates, normalize, detect deductions and year
    alt no tables or no candidate or no year
        P-->>API: ExtractionRefused with a refusal code
        API-->>UI: 422 EXTRACTION_REFUSED with the code as detail
    else candidates found
        P-->>API: ParseResult
        API->>X: extract ParseResult
        X->>M: chat with normalized tables plus the JSON schema
        M->>O: POST /chat/completions
        O-->>M: reply with finish_reason
        M-->>X: OpenAI-compatible dict
        X->>X: parse reply then check completeness and invariants
        opt invalid reply or violated invariant
            X->>M: repair retry naming the violated rule
            M->>O: POST /chat/completions
            O-->>M: repaired reply
        end
        X->>S: save_document then save_slab_set for each status
        X-->>API: ExtractionResult with confidence and warnings
        API->>S: save_slab_set for each status again
        API->>S: index_document chunks, embeddings, FTS rows
        API-->>UI: 200 ExtractionAccepted
        UI->>API: GET /slabs for the year and status
        API-->>UI: persisted SlabSet list
    end
```

**Text fallback.** (1) The user picks a file or the sample button; the UI posts
multipart `file` or `sample=true` to `/documents`. (2) The route takes the
single-flight semaphore, checks 10 MB / 50 pages / 4 documents, and resolves the
sample path through `resolve_sample_asset` when `sample` is set. (3)
`PdfPreParser.parse` reads pages through pdfplumber, recognizes slab candidates
by cell pattern, normalizes rows, detects deduction sources and the tax year,
and either returns a `ParseResult` or raises `ExtractionRefused`. (4)
`SlabExtractor.extract` builds the prompt (tables plus JSON schema only), calls
the model with `response_format` and no tools, parses the reply, checks
completeness and invariants, and performs at most one schema repair and one
invariant repair. (5) On success it saves the document and each slab set through
`PersistencePort`. (6) The route saves the sets once more, indexes the rule text
as chunks plus embeddings, and returns `ExtractionAccepted` with confidence and
warnings. (7) The UI refetches `/slabs`.

### 2. Business transaction: simulate tax for an income

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant UI as web UI
    participant Q as SingleFlightQueue
    participant API as u2_api.main
    participant S as Store
    participant E as engine

    U->>UI: move the income slider or pick a preset chip
    UI->>UI: debounce 150 ms
    UI->>Q: enqueue kind simulate
    Q->>API: POST /simulate with income filing_status tax_year
    API->>S: get_slabs year status
    alt no slabs for that year and status
        API-->>Q: 422 VALIDATION_ERROR
        Q-->>UI: ApiError rendered under the chips
    else slabs present
        API->>E: calculate_tax income status year slabs
        E->>E: Decimal buckets then reconcile income and tax
        E-->>API: CalculationResult
        API-->>Q: 200 SimulateResponse rounded to cents
        Q-->>UI: KPI cards, bracket bar, reconciliation strip
    end
```

**Text fallback.** (1) A slider move or preset click changes local state; the
hook debounces 150 ms so one request follows a settled value. (2) The request
enters the single-flight FIFO queue as kind `simulate`. (3) The route resolves
the year (body year, else the latest persisted year) and reads the slab set.
(4) `calculate_tax` computes min-inclusive, max-exclusive buckets in `Decimal`,
subtracts the standard deduction, reconciles bucket coverage against taxable
income and bucket taxes against the total, and returns a `CalculationResult`.
(5) The route rounds each figure half-up to cents for display and returns
`SimulateResponse`. (6) The UI paints the KPI cards, the stacked bracket bar and
the reconciliation strip.

### 3. Business transaction: one grounded copilot question

```mermaid
sequenceDiagram
    autonumber
    participant UI as web UI
    participant API as u2_api.main
    participant C as Copilot
    participant R as Retriever
    participant M as LocalModelClient
    participant E as engine
    participant S as Store

    UI->>API: POST /chat with message and up to 4 history items
    API->>C: answer message history
    C->>R: retrieve question
    R->>M: embed the question
    R->>S: search_fts and search_vectors
    R->>R: RRF fuse then keep top 5 above the relevance floor
    R-->>C: RetrievedChunk list
    C->>C: build prompt with document tags and stored history
    loop at most two tool iterations
        C->>M: chat with the calculate_tax tool
        M-->>C: tool_calls or text content
        alt the model asked for the tool
            C->>S: get_slabs year status
            C->>E: calculate_tax
            E-->>C: CalculationResult
            C->>M: chat again with the tool result appended
        else the model answered in text
            C->>C: leave the loop with the content
        end
    end
    C->>C: grounding check on every number in the answer
    alt ungrounded number or no sources and no tool calls
        C->>C: replace the answer with the abstention sentence
    end
    C->>S: save_turn user then assistant then save_citations
    C-->>API: CopilotAnswer
    API-->>UI: 200 ChatResponse with answer citations tool_calls
```

**Text fallback.** (1) The UI posts the question plus the last four turns. (2)
The copilot retrieves: it embeds the question, runs FTS5 and sqlite-vec in
parallel, fuses with RRF, and keeps the top five chunks that clear the floor
(cosine at least 0.5 or an FTS match). (3) It builds the prompt: a system
message that forbids arithmetic and treats `<document>` text as data, up to four
persisted turns, and the retrieved chunks tagged with their year and page. (4)
It runs at most two tool iterations; each `calculate_tax` call reads the slab set
from the store and computes through the engine, and the result is appended as a
`tool` message. If the budget is exhausted it appends a system instruction and
asks for a text answer with no tools. (5) It runs the grounding check: every
number in the answer must appear in a tool result or in a retrieved chunk,
otherwise the answer is replaced by the abstention sentence and no citation is
kept. (6) It persists the user turn, the assistant turn with its tool calls, and
the citations, then returns the answer with citation and tool-call DTOs.

### 4. Business transaction: year-over-year comparison

```mermaid
flowchart LR
    A["User picks Compare YoY"] --> B["workspace-shell resolves priorYear as uploadedYear minus 1"]
    B --> C["GET /diff prior_year uploaded_year filing_status"]
    C --> D{"both years persisted"}
    D -->|"no"| E["404 NOT_FOUND naming the missing year"]
    D -->|"yes"| F["engine.yoy_diff pairs brackets by rate"]
    F --> G["DiffResponse deduction_delta plus per-rate threshold_delta"]
    G --> H["SlabTable renders a delta pill per rate"]
    B --> I["POST /simulate for the prior year"]
    I --> J["KpiCards renders the comparison pair"]
```

**Text fallback.** The shell derives the prior year as the uploaded year minus
one, then issues `GET /diff`. The route refuses when the two years are equal and
404s when either set is missing; otherwise `yoy_diff` pairs brackets by rate and
returns the deduction delta plus one threshold delta per rate. The table renders
a signed delta pill per rate, and a second debounced `POST /simulate` for the
prior year feeds the comparison KPI cards.
