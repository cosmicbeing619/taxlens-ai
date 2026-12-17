# Contract Summary - TaxLens AI

## Upstream Inputs

- `unit-of-work` / `unit-of-work-dependency` - the 3-Unit chain (U3 -> U2 -> U1)
- `components` - component and entity shapes
- `requirements` - NFRs and error expectations

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---|---|---|---|
| 1 | U1 (u1-extraction-pipeline) | U2 (u2-tax-rag-api) | Shared schema: Pydantic models + port Protocols (in-process Python) | U1 |
| 2 | U2 (u2-tax-rag-api) | U3 (u3-split-pane-ui) | Synchronous REST/HTTP, OpenAPI 3.1, non-streaming JSON | U2 |
| 3 | Ollama OpenAI-compatible server (external dependency) | U2 (LocalModelClient) | HTTP, OpenAI-compatible API | U2 |

No public/external API surface exists in v1: the REST API serves the in-system UI only.

## Contract 1 - U1 to U2 (shared schema)

```yaml
# shared-schema: u1-extraction-pipeline public Python surface
stage: contract-design
contract: u1-extraction-pipeline-public
owner: U1
version: 1

models:  # Pydantic v2 models; U2 imports these, never redefines them
  FilingStatus: "enum: single | married_joint | married_separate | head_of_household  # the one shared enum"
  TaxDocument:
    document_id: str
    filename: str
    tax_year: int
    page_count: int
    table_count: int
    uploaded_at: datetime
  TaxBracket:
    bracket_id: str
    rate_pct: float
    min_income: float
    max_income: "float | null  # null = unbounded final bracket"
    source_page: int
  SlabSet:  # the canonical slab type, named identically on both contracts
    slab_set_id: str
    tax_year: int
    filing_status: FilingStatus
    currency: str
    document_id: str
    standard_deduction: float
    deduction_source_page: int
    brackets: [TaxBracket]
  ExtractionResult:  # one entry per filing status extracted from a document
    slab_sets: [SlabSet]
    confidence: "full | partial"
    warnings: [str]

ports:  # Protocols U1 consumes; U2 supplies implementations (each line quoted so it stays a YAML string)
  PersistencePort:
    - "save_document(doc: TaxDocument) -> None"
    - "save_slab_set(slabs: SlabSet) -> None"
    - "get_slabs(tax_year: int, filing_status: FilingStatus) -> SlabSet | None"
    - "list_slab_sets() -> [SlabSet]"
  ModelClientPort:
    - "chat(messages: list, response_format: dict | None, tools: list | None) -> dict  # 60 s timeout"
    - "embed(texts: list[str]) -> list[list[float]]  # 30 s timeout"

timeouts_and_retries:
  model_chat_seconds: 60
  model_embed_seconds: 30
  retries: one retry on timeout or connection error, then a typed error
  persistence: no retry; errors surface immediately

errors:  # typed, raised by U1 and by the ports' implementations
  ExtractionRefused:
    fields: [reason_code: "corrupt_pdf | encrypted_pdf | no_tables | unknown_year | invariant_violation", rule: "str | null", message: str]
  ModelUnavailable:
    fields: [reason_code: "unreachable | missing_model | timeout", message: str]
  PersistenceError:
    fields: [message: str]
```

## Contract 2 - U2 to U3 (REST, OpenAPI 3.1)

```yaml
openapi: 3.1.0
info:
  title: TaxLens AI API
  version: 1.0.0
  description: Local-only tax slab extraction, simulation and grounded copilot.
servers:
  - url: http://localhost:8000   # CORS allows http://localhost:3000 (Next.js dev origin)
paths:
  /documents:
    post:
      summary: Upload a tax PDF (or trigger sample docs) and extract slabs synchronously
      requestBody:
        content:
          multipart/form-data:
            schema:
              type: object
              description: "exactly one of file or sample is required"
              properties:
                file: { type: string, format: binary }
                sample: { type: boolean, description: "true = load bundled sample docs" }
      responses:
        200:
          description: Extraction finished
          content: { application/json: { schema: { $ref: "#/components/schemas/ExtractionAccepted" } } }
        413: { description: "File over 10 MB / 50 pages", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        409: { description: "4-document cap reached", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        422: { description: "Extraction refused (corrupt, encrypted, no tables, unknown year, invariant violation). FastAPI request-validation errors are mapped to the same Error envelope (code VALIDATION_ERROR).", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        429: { description: "Another request is in flight (one concurrent request)", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        500: { description: "Persistence failure", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        503: { description: "Model server unavailable", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        504: { description: "Model call timed out after the 60 s budget", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
  /slabs:
    get:
      summary: Persisted slabs per year and filing status
      parameters:
        - { name: tax_year, in: query, schema: { type: integer }, description: "optional; defaults to the most recent persisted year" }
        - { name: filing_status, in: query, schema: { $ref: "#/components/schemas/FilingStatus" }, description: "optional; defaults to single" }
      responses:
        200:
          description: Slab sets
          content: { application/json: { schema: { type: array, items: { $ref: "#/components/schemas/SlabSet" } } } }
        422: { description: "Invalid query parameter (Error envelope)", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        429: { description: "Another request is in flight", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        500: { description: "Persistence failure", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
  /simulate:
    post:
      summary: Deterministic tax computation for an income
      requestBody:
        content:
          application/json:
            schema: { $ref: "#/components/schemas/SimulateRequest" }
      responses:
        200:
          description: Computed result
          content: { application/json: { schema: { $ref: "#/components/schemas/SimulateResponse" } } }
        422: { description: "Unknown tax year or filing status has no slabs, or request validation failed (Error envelope)", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        429: { description: "Another request is in flight", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        500: { description: "Persistence failure", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
  /chat:
    post:
      summary: Grounded copilot question (non-streaming)
      requestBody:
        content:
          application/json:
            schema: { $ref: "#/components/schemas/ChatRequest" }
      responses:
        200:
          description: Grounded answer with citations
          content: { application/json: { schema: { $ref: "#/components/schemas/ChatResponse" } } }
        422: { description: "Request validation failed (Error envelope)", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        429: { description: "Another request is in flight", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        500: { description: "Persistence failure", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        503: { description: "Model unavailable", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        504: { description: "Model call timed out after the 60 s budget", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
  /diff:
    get:
      summary: Year-over-year threshold and deduction deltas
      parameters:
        - { name: prior_year, in: query, schema: { type: integer } }
        - { name: uploaded_year, in: query, schema: { type: integer } }
        - { name: filing_status, in: query, schema: { $ref: "#/components/schemas/FilingStatus" } }
      responses:
        200:
          description: Per-bracket deltas plus deduction delta
          content: { application/json: { schema: { $ref: "#/components/schemas/DiffResponse" } } }
        404: { description: "One of the years has no persisted slabs", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        422: { description: "Invalid query parameter (Error envelope)", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        429: { description: "Another request is in flight", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
        500: { description: "Persistence failure", content: { application/json: { schema: { $ref: "#/components/schemas/Error" } } } }
components:
  schemas:
    FilingStatus:
      type: string
      enum: [single, married_joint, married_separate, head_of_household]
    Error:
      type: object
      required: [code, message]
      properties:
        code: { type: string, example: INVARIANT_VIOLATION }
        message: { type: string }
        detail: { type: string }
    ExtractionAccepted:
      type: object
      required: [document_id, confidence, slab_sets]
      properties:
        document_id: { type: string }
        confidence: { type: string, enum: [full, partial] }
        warnings: { type: array, items: { type: string } }
        slab_sets:
          type: array
          items: { $ref: "#/components/schemas/SlabSet" }
    SlabSet:  # same shape as U1's SlabSet (single source: U1's Pydantic model)
      type: object
      required: [slab_set_id, tax_year, filing_status, currency, document_id, standard_deduction, deduction_source_page, brackets]
      properties:
        slab_set_id: { type: string }
        tax_year: { type: integer }
        filing_status: { $ref: "#/components/schemas/FilingStatus" }
        currency: { type: string }
        document_id: { type: string }
        standard_deduction: { type: number }
        deduction_source_page: { type: integer }
        brackets:
          type: array
          items:
            type: object
            required: [bracket_id, rate_pct, min_income, max_income, source_page]
            properties:
              bracket_id: { type: string }
              rate_pct: { type: number }
              min_income: { type: number }
              max_income: { type: [number, "null"] }
              source_page: { type: integer }
    SimulateRequest:
      type: object
      required: [income, filing_status]
      properties:
        income: { type: number, minimum: 0, maximum: 500000 }
        filing_status: { $ref: "#/components/schemas/FilingStatus" }
        tax_year: { type: integer, description: "optional; defaults to the most recent persisted year" }
    SimulateResponse:
      type: object
      required: [tax, effective_rate, marginal_rate, taxable_income, deduction, buckets]
      properties:
        tax: { type: number }
        effective_rate: { type: number }
        marginal_rate: { type: number }
        taxable_income: { type: number }
        deduction: { type: number }
        buckets:
          type: array
          items:
            type: object
            required: [rate_pct, in_bucket, owed]
            properties:
              rate_pct: { type: number }
              in_bucket: { type: number }
              owed: { type: number }
    ChatRequest:
      type: object
      required: [message]
      properties:
        message: { type: string }
        history:
          type: array
          maxItems: 4
          items:
            type: object
            properties:
              role: { type: string, enum: [user, assistant] }
              content: { type: string }
    ChatResponse:
      type: object
      required: [answer, citations]
      properties:
        answer: { type: string }
        citations:
          type: array
          items:
            type: object
            required: [doc_year, page, target_row]
            properties:
              doc_year: { type: integer }
              page: { type: integer }
              target_row: { type: string }
        tool_calls:
          type: array
          items:
            type: object
            required: [name, args, result]
            properties:
              name: { type: string }
              args: { type: object }
              result: { type: object }
    DiffResponse:
      type: object
      required: [deduction_delta, brackets]
      properties:
        deduction_delta: { type: number }
        brackets:
          type: array
          items:
            type: object
            properties:
              rate_pct: { type: number }
              threshold_delta: { type: number }
```

## Contract 3 - Ollama OpenAI-compatible server (external dependency)

```yaml
# external-dependency contract: the model server LocalModelClient talks to
stage: contract-design
contract: ollama-openai-compatible
owner: U2 (LocalModelClient)
base_url: "${LOCAL_LLM_BASE_URL:-http://localhost:11434/v1}"

endpoints:
  /chat/completions:
    request: '{ model: "${LOCAL_QWEN_MODEL}", messages: [...], response_format?: { type: json_schema, json_schema: {...} }, tools?: [...], tool_choice?: auto, temperature: 0 }'
    response: '{ choices: [{ message: { content: str, tool_calls?: [{ function: { name, arguments } }] } }] }'
  /embeddings:
    request: '{ model: "${LOCAL_EMBEDDING_MODEL}", input: [str] }'
    response: '{ data: [{ embedding: [float] }] }'

error_semantics:  # mapped by LocalModelClient to ModelUnavailable
  connection_refused: { reason_code: unreachable }
  http_404_on_model: { reason_code: missing_model }
  read_timeout_after_budget: { reason_code: timeout }
  other_5xx: { reason_code: unreachable }
timeouts:
  chat_seconds: 60
  embed_seconds: 30
retry: one retry on timeout or connection error, then raise ModelUnavailable
```

## Contract Ownership Rules

- U1 owns the shared schema (Pydantic models and port Protocols); U2 implements the ports and never redefines the models.
- U2 owns the OpenAPI spec, REST DTOs, and the Ollama boundary contract; U3 generates its TypeScript types from the published schema and never edits contracts.
- Additive-only within v1: new optional fields are safe; consumers ignore unknown fields.
- A breaking change updates provider and consumer in the same commit (single monorepo, single developer).
- Error responses always use the `Error` envelope; the UI renders `message` plainly and never parses `detail`.
- Timeouts: chat 60 s, embeddings 30 s, one retry, then the typed error (504 at the REST boundary for a model timeout, 503 for unavailable).

## Assumptions & Open Questions

None.

| Contract | Question | Blocks |
|---|---|---|
| (none) | All previously open questions are resolved: POST /documents is synchronous 200 with the extraction result; the API serves http://localhost:8000 and allows the http://localhost:3000 dev origin. | - |
