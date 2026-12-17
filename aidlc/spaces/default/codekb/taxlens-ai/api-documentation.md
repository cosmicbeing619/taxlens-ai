# API Documentation - TaxLens AI

Two API surfaces exist: the **external HTTP contract** (Contract 2) that the web
workspace consumes, and the **internal Python contracts** (Contract 1) between
the extraction library and the service.

- Base URL: `http://localhost:8000` (uvicorn on `127.0.0.1`, port 8000).
- Content type: `application/json` for every JSON route; `multipart/form-data`
  for `POST /documents`.
- Authentication: **none**. The service binds loopback and allows exactly one
  browser origin, `http://localhost:3000` (`u2_api/main.py:72,312-317`).
- Concurrency: one request at a time. A second in-flight request receives
  **429** with `Retry-After: 1` before any work starts
  (`u2_api/main.py:271-288`).
- Every response carries `X-Request-ID` (`u2_api/main.py:309`).
- OpenAPI: `web/openapi/taxlens-api.json` (OpenAPI 3.1.0, "TaxLens AI API"
  1.0.0). It declares the six paths below and, per path, only `200` and `422`
  responses plus the shared `HTTPValidationError`/`ValidationError` schemas; the
  runtime also produces 404, 409, 413, 429, 500, 503 and 504, which the snapshot
  does not model.

## Error Envelope

Every failure, from any route or middleware, returns exactly:

```json
{ "code": "VALIDATION_ERROR", "message": "Request validation failed.", "detail": "income: Input should be greater than or equal to 0" }
```

`code` is one of nine `ApiErrorCode` values (`u2_api/errors.py`); `message` is a
complete human sentence naming the next action; `detail` is optional, is never
rendered by the UI and is truncated to 500 characters for validation errors.

| Code | HTTP status | Raised when |
|---|---|---|
| `VALIDATION_ERROR` | 422 (400-499 for Starlette) | Body/query validation, exactly-one-of failure, no slabs, negative income, equal diff years |
| `EXTRACTION_REFUSED` | 422 | `ExtractionRefused` from U1; `detail` carries the violated rule or refusal code |
| `NOT_FOUND` | 404 | `/diff` with a year that has no persisted slabs; unknown route |
| `CONFLICT` | 409 | The 4-document workspace limit is reached |
| `PAYLOAD_TOO_LARGE` | 413 | Upload above 10 MB or above 50 pages |
| `TOO_MANY_REQUESTS` | 429 | Another request is in flight |
| `MODEL_UNAVAILABLE` | 503 | Ollama unreachable, model missing, or a 4xx from the model server |
| `MODEL_TIMEOUT` | 504 | The model call exceeded its budget |
| `PERSISTENCE_ERROR` | 500 | Any `PersistenceError`, a `ReconciliationError`, or an unhandled exception |

## Endpoints

### `GET /health`

Cheap liveness check for the single-command startup.

- Request: no parameters.
- Response `200`: `{"status": "ok"}`.
- Errors: none expected.

### `POST /documents`

Upload one PDF **or** ingest a bundled sample, and extract its slab sets
**synchronously** (the UI warns that this can take up to a minute).

- Request: `multipart/form-data` with **exactly one** of:
  - `file`: the PDF (`UploadFile`);
  - `sample`: the string `true` (a `Form` boolean). The route picks
    `sorted(SAMPLE_DOCUMENTS)[-1]`, i.e. key `2025-32` ->
    `assets/rev-proc-2025-32.pdf`, and names the document
    `sample-2025-32.pdf`.
- Caps, checked before U1 parses any page: 10 MB (`MAX_UPLOAD_BYTES`) and 50
  pages (`MAX_UPLOAD_PAGES`), plus at most 4 stored documents
  (`MAX_DOCUMENTS`).
- Response `200` (`ExtractionAccepted`):

```json
{
  "document_id": "9f1c...",
  "confidence": "full",
  "warnings": [],
  "slab_sets": [
    {
      "slab_set_id": "9f1c...:2025:single",
      "tax_year": 2025,
      "filing_status": "single",
      "currency": "USD",
      "document_id": "9f1c...",
      "standard_deduction": 15750.0,
      "deduction_source_page": 4,
      "brackets": [
        { "bracket_id": "9f1c...:2025:single:b0", "rate_pct": 10.0, "min_income": 0.0,
          "max_income": 11925.0, "source_page": 4, "source_table_id": "9f1c...:p4:t0" }
      ]
    }
  ]
}
```

- Side effects: writes `documents`, `slab_sets`, `brackets`, then chunks,
  FTS rows and embeddings for the document's rule text. The route saves each
  slab set a second time after `SlabExtractor` already persisted it (see
  `architecture.md`, Improvement Opportunities).
- Errors: `422 VALIDATION_ERROR` (neither or both of file/sample),
  `422 EXTRACTION_REFUSED` (any `RefusalCode`, with `detail` = rule or code),
  `409 CONFLICT` (4-document limit), `413 PAYLOAD_TOO_LARGE`, `429`,
  `503`/`504` (model), `500` (persistence).

### `GET /slabs`

The persisted slab set for one year and one filing status.

- Query: `tax_year` (int, optional; defaults to the latest persisted year) and
  `filing_status` (`single` | `married_joint` | `married_separate` |
  `head_of_household`, optional; defaults to `single`).
- Response `200`: a **list** of `SlabSet` - zero or one element. It is empty
  when no year is known or no set matches.
- Errors: `422 VALIDATION_ERROR` for an unknown `filing_status` value or a
  non-integer `tax_year`; `429`.

### `POST /simulate`

Deterministic tax for one income, status and optional year.

- Request body (`SimulateRequest`):

```json
{ "income": 120000, "filing_status": "single", "tax_year": 2025 }
```

  `income` accepts a JSON number or numeric string (`InputMoney`, converted once
  with `Decimal(str(value))`), bounds `0 <= income <= 500000`. `tax_year` is
  optional (default: latest persisted year).
- Response `200` (`SimulateResponse`), every figure a JSON number rounded
  half-up to cents:

```json
{
  "tax": 17760.0,
  "effective_rate": 14.8,
  "marginal_rate": 22.0,
  "taxable_income": 105000.0,
  "deduction": 15000.0,
  "buckets": [ { "rate_pct": 10.0, "in_bucket": 12000.0, "owed": 1200.0 } ]
}
```

- Errors: `422 VALIDATION_ERROR` for no persisted slabs at all ("No tax slabs
  are persisted yet; upload a document first."), no slabs for that year and
  status, a negative income (`NegativeIncomeError`), or an out-of-range body;
  `500 PERSISTENCE_ERROR` if the buckets fail to reconcile; `429`.

### `POST /chat`

One grounded copilot question. Non-streaming.

- Request body (`ChatRequest`): `message` (non-empty string) and `history`
  (at most 4 `{role, content}` items, `role` in `user|assistant`).
- Response `200` (`ChatResponse`):

```json
{
  "answer": "At $120,000 your taxable income is $105,000.00 and your tax is $17,760.00 [2025, 4].",
  "citations": [ { "doc_year": 2025, "page": 4, "target_row": "single" } ],
  "tool_calls": [
    { "name": "calculate_tax", "args": { "income": 120000, "filing_status": "single" },
      "result": { "tax": "17760.00", "marginal_rate": "22.00" } }
  ]
}
```

- Behavioural contract: at most two tool iterations, the single tool
  `calculate_tax`, every number in `answer` grounded in a tool result or a
  retrieved chunk, and the exact abstention sentence "The information is not
  present in the provided records." when grounding fails or nothing was
  retrieved and no tool ran. `citations` is empty whenever the answer was
  replaced by the abstention.
- Side effects: persists the user turn, the assistant turn with its tool calls,
  and the citations.
- Errors: `422 VALIDATION_ERROR` (empty message, more than 4 history items),
  `503 MODEL_UNAVAILABLE`, `504 MODEL_TIMEOUT`, `500 PERSISTENCE_ERROR`, `429`.

### `GET /diff`

Year-over-year threshold and deduction deltas for one filing status.

- Query (all required): `prior_year`, `uploaded_year` (integers, must differ),
  `filing_status`.
- Response `200` (`DiffResponse`):

```json
{
  "deduction_delta": 750.0,
  "brackets": [ { "rate_pct": 10.0, "threshold_delta": 325.0 } ]
}
```

- Errors: `422 VALIDATION_ERROR` when the two years are equal or a parameter is
  invalid; `404 NOT_FOUND` naming every year that has no persisted slabs;
  `429`.

## Internal Contract 1 (U1's public surface)

Exported from `u1_extraction/__init__.py` with an explicit `__all__`.

### Domain models (`u1_extraction/models.py`)

| Model | Key fields and invariants |
|---|---|
| `FilingStatus` | `single`, `married_joint`, `married_separate`, `head_of_household` |
| `Confidence` | `full`, `partial` |
| `TaxDocument` | `document_id`, `filename`, `tax_year` (1900-2100), `page_count` (1-50), `table_count`, `uploaded_at` |
| `TaxBracket` | `bracket_id`, `rate_pct` (0-100), `min_income` (>= 0), `max_income` (nullable; validator: strictly greater than `min_income` when present), `source_page` (>= 1), `source_table_id` |
| `SlabSet` | `slab_set_id`, `tax_year`, `filing_status`, `currency` (3 chars, default USD), `document_id`, `standard_deduction` (>= 0), `deduction_source_page`, `brackets`. Unique on `(tax_year, filing_status)` |
| `ExtractionResult` | `result_id`, `document_id`, `slab_sets`, `confidence`, `warnings` |
| `ParsedTable` | `table_id`, `document_id`, `page_number`, `table_index`, `markdown_text`, `row_count`, `is_slab_candidate`, `detected_status_headings` |

All models set `extra="ignore"`.

### Errors (`u1_extraction/errors.py`)

- `RefusalCode`: `corrupt_pdf`, `encrypted_pdf`, `no_tables`, `unknown_year`,
  `invariant_violation`.
- `ModelUnavailableReason`: `unreachable`, `missing_model`, `timeout`.
- `ExtractionRefused(reason_code, message, rule=None)` - nothing was persisted.
- `ModelUnavailable(reason_code, message)`.
- `PersistenceError(message)` - the previous state is unchanged.

### Ports (`u1_extraction/ports.py`)

`@runtime_checkable` Protocols, satisfied structurally by U2 with no
inheritance.

```python
class PersistencePort(Protocol):
    def save_document(self, doc: TaxDocument) -> None: ...
    def save_slab_set(self, slabs: SlabSet) -> None: ...   # atomic replace per (year, status)
    def get_slabs(self, tax_year: int, filing_status: FilingStatus) -> SlabSet | None: ...
    def list_slab_sets(self) -> list[SlabSet]: ...

class ModelClientPort(Protocol):
    def chat(self, messages: list[dict[str, Any]],
             response_format: dict[str, Any] | None = None,
             tools: list[dict[str, Any]] | None = None) -> dict[str, Any]: ...
    def embed(self, texts: list[str]) -> list[list[float]]: ...
```

Timeout and error semantics are part of the contract: `CHAT_TIMEOUT_SECONDS =
60.0`, `EMBED_TIMEOUT_SECONDS = 30.0`; the client raises `ModelUnavailable` with
one of the three reasons; the persistence port raises `PersistenceError` and
never retries.

### Pipeline stages

```python
PdfPreParser(page_reader=read_pdf_pages, max_candidate_pages=6)
  .parse(pdf, document_id, uploaded_at=None) -> ParseResult

SlabExtractor(model_client, persistence)
  .extract(parsed: ParseResult, result_id: str | None = None) -> ExtractionResult

resolve_sample_asset(name: str) -> Path        # raises ExtractionRefused(corrupt_pdf)
```

`ParseResult` fields: `document`, `candidate_tables`, `normalized_tables`,
`normalized_markdown`, `deductions`, `detected_statuses`, `dropped_rows`,
`warnings`.

### The service's own pipeline seam

`u2_api/main.py` defines the hand-off it depends on, so tests can replace U1
entirely:

```python
class ExtractionPipeline(Protocol):
    def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome: ...

@dataclass
class ExtractionOutcome:
    document_id: str
    confidence: Confidence
    warnings: list[str]
    slab_sets: list[SlabSet]
    sections: list[IndexSection]
```

## Outbound Calls to the Local Model

`u2_api/model_client.py`, OpenAI-compatible, against `LOCAL_LLM_BASE_URL`
(default `http://localhost:11434/v1`, loopback enforced at startup).

### `POST {base}/chat/completions`

```json
{
  "model": "qwen2.5:7b-instruct",
  "messages": [ { "role": "system", "content": "..." } ],
  "temperature": 0,
  "max_tokens": 8192,
  "response_format": { "type": "json_schema", "json_schema": { "name": "slab_sets", "schema": { }, "strict": true } },
  "tools": [ { "type": "function", "function": { "name": "calculate_tax" } } ],
  "tool_choice": "auto"
}
```

- `temperature` is always `0`; `max_tokens` is `LOCAL_LLM_MAX_TOKENS`
  (default 8192, `u2_api/config.py:29`); `response_format` is sent only by the
  extractor; `tools`/`tool_choice` only by the copilot.
- Timeout 60 s. Retries once on `timeout` or `unreachable`.
- Status mapping: 404 -> `missing_model`; >= 500 -> `unreachable`; other >= 400
  -> `unreachable` with the status in the message; unparseable JSON or a
  non-object body -> `unreachable`.

### `POST {base}/embeddings`

```json
{ "model": "nomic-embed-text", "input": ["chunk text", "..."] }
```

- Timeout 30 s, one retry on `timeout`/`unreachable`.
- The reply must carry a `data` list with exactly one entry per input and an
  `embedding` list per entry; otherwise `ModelUnavailable(unreachable)`.
- Vector width is fixed at `LOCAL_EMBEDDING_DIMENSIONS` (default 768) and is
  enforced again by the store before insert.

## Web Client Surface

`web/src/lib/api.ts` exposes one `ApiClient` and one process-wide instance.

| Method | HTTP | Queue kind | Cancellable by a selection change |
|---|---|---|---|
| `loadSample()` | `POST /documents` with `sample=true` | `documents` | no |
| `uploadDocument(file)` | `POST /documents` multipart | `documents` | no |
| `fetchSlabs({taxYear, filingStatus})` | `GET /slabs` | `slabs` | **yes** |
| `simulate(body)` | `POST /simulate` | `simulate` | **yes** |
| `chat(body)` | `POST /chat` | `chat` | no |
| `diff({priorYear, uploadedYear, filingStatus})` | `GET /diff` | `diff` | no |
| `cancelSelectionRequests()` | - | - | rejects queued `slabs`/`simulate` |

Client behaviour that is part of the contract:

- `API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000"`.
- Every call passes through `SingleFlightQueue`; a 429 is retried exactly once
  after `Retry-After` (or 1000 ms).
- A non-2xx reply becomes an `ApiError` carrying `status`, `code`, `message`,
  `detail` and `retryAfterMs`; `describeError` renders one line and appends
  "Start Ollama and retry." for 503/504.
- `RequestCancelledError` is a distinct type that callers ignore
  (`isCancelled`).
- A 204 reply resolves to `undefined`.

## Webhook and Event Surfaces

None. There are no webhooks, no streaming endpoints, no server-sent events and
no push channels anywhere in the tree; `POST /chat` is explicitly non-streaming.
