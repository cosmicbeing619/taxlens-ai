# Business Overview - TaxLens AI

## Identity

- **Product**: TaxLens AI - a local-only tax-document intelligence workspace.
- **Repo**: `taxlens-ai` (workspace root `/home/kumar/taxlens-ai`).
- **Commit**: not a git repository.
- **Version**: Python distribution `u1-extraction-pipeline` 0.1.0; web package
  `taxlens-web` 0.1.0; API reports `1.0.0` (`FastAPI(title="TaxLens AI API",
  version="1.0.0")`).
- **Domain**: US federal income-tax documentation - IRS revenue procedures and
  their tax-bracket and standard-deduction tables.

## Business Domain and Problem

Yearly tax circulars are dense, multi-table PDFs. Two failure modes of the
"chat with your PDF" pattern motivate the product (`vision.md` section 1):

1. Character-count chunking separates a rate (`22%`) from the income band and
   the filing status it belongs to, destroying the tabular relationship.
2. Asking a generative model to do arithmetic produces small, unacceptable
   numerical errors.

TaxLens AI answers both by treating a tax document as a **structured financial
model first and unstructured text second**: brackets are extracted into a
typed schema with provenance, all money math is done by a pure deterministic
function, and the model is only allowed to explain and cite.

## Key Functionality

### 1. Deterministic PDF pre-parsing

`u1_extraction/parser.py` turns a PDF into Markdown tables with provenance,
without asking a model anything. It:

- reads pages through an injectable `PageReader` (production: pdfplumber, with a
  text-alignment fallback when a page has no ruling lines);
- recognizes a slab candidate by **cell pattern** (a percent value plus a dollar
  range), not by header wording;
- normalizes rows into `min..max` bands (`Over X but not over Y` -> `X..Y`,
  `Not over X` -> `0..X`, a bare `Over X` -> unbounded above);
- recognizes standard-deduction sections separately (a dollar amount paired with
  a filing-status name, including the statutory phrasings such as "Unmarried
  Individuals (other than Surviving Spouses and Heads of Households)");
- detects the tax year, preferring an explicit "taxable years beginning in YYYY"
  statement over a passing reference to the procedure being amended;
- caps candidate pages at six, prioritizing pages that carry filing-status
  headings and deductions;
- refuses with a typed code (`corrupt_pdf`, `encrypted_pdf`, `no_tables`,
  `unknown_year`, `invariant_violation`) instead of crashing.

### 2. Schema-constrained slab extraction

`u1_extraction/extractor.py` sends **only** the normalized tables plus the
`SlabSet` JSON schema to the local model, validates the reply, repairs once,
then enforces business invariants: one set per filing status, contiguous
brackets starting at 0, strictly ascending rates, and an unbounded final
bracket. Each bracket and each standard deduction carries `source_page` and
`source_table_id` provenance. A result is `full` or `partial` confidence, with
`partial` whenever anything was warned about, dropped or missing.

### 3. Deterministic tax computation

`u2_api/engine.py` is pure Python with no I/O. All money is `Decimal`; a float
is unwrapped exactly once at the boundary via `Decimal(str(value))`. Brackets
are min-inclusive and max-exclusive. Every computation reconciles its buckets
against the taxable income and the total tax before a figure is shown, and
rounding to cents happens only at display.

### 4. Year-over-year comparison

`yoy_diff` pairs two years' brackets **by rate** and reports each rate's
threshold movement plus the standard-deduction delta, for exactly two distinct
years.

### 5. Hybrid retrieval

`u2_api/retrieval.py` chunks document text to 1200 characters, embeds it
locally, and searches twice - FTS5/BM25 and sqlite-vec cosine - then fuses the
two rankings with Reciprocal Rank Fusion (`1 / (60 + rank)`). A chunk counts as
relevant when its cosine similarity is at least 0.5 or it matched an FTS term.

### 6. Grounded copilot

`u2_api/copilot.py` exposes exactly one tool, `calculate_tax`, and forbids the
model from doing arithmetic. Retrieved text is framed as data inside
`<document source="year page">` tags. The loop allows at most two tool
iterations. Before an answer is persisted it passes a grounding check: every
number in the answer must either appear in a tool result or be found in a
retrieved chunk. A failing answer, or one with no grounding at all, is replaced
by the single abstention sentence "The information is not present in the
provided records."

### 7. Local persistence and the split-pane UI

One SQLite file (WAL) holds documents, slab sets, brackets, chunks, an FTS5
index, a sqlite-vec index, conversation turns, tool calls and citations. The
Next.js workspace presents the extracted slab matrix, an income simulator with
a per-bracket fill bar, a year-over-year diff, and the copilot dock, with
citation pills that highlight the cited slab row.

## Business Rules (as named in the source)

| Rule family | Meaning | Where |
|---|---|---|
| BR1.1-BR1.3 | Candidate recognition, normalization, deterministic pre-parse | `u1_extraction/parser.py` |
| BR1.4 | Bracket-set invariants (contiguous, ascending, unbounded last) | `u1_extraction/extractor.py` |
| BR1.5 | Completeness: a missing status, deduction or rate refuses | `u1_extraction/extractor.py` |
| BR1.6 | `full` vs `partial` confidence | `u1_extraction/extractor.py` |
| BR1.7 | Five refusal codes | `u1_extraction/errors.py`, `parser.py` |
| BR1.8 | Page/table provenance per bracket | `u1_extraction/extractor.py` |
| BR1.9 | Bundled sample documents | `u1_extraction/assets`, `parser.resolve_sample_asset` |
| BR1.10 | Prompt carries tables plus schema only | `u1_extraction/extractor.py` |
| BR1.11 | Each set's replacement is one transaction | `u1_extraction/ports.py`, `u2_api/store.py` |
| BR2.1-BR2.5 | Decimal money, buckets, reconciliation, YoY by rate | `u2_api/engine.py` |
| BR2.6, BR2.6b | RRF fusion, cosine floor 0.5 | `u2_api/retrieval.py` |
| BR2.7-BR2.10 | Bounded tool loop, grounding check, abstention, 4-turn history | `u2_api/copilot.py` |
| BR2.11 | One error envelope, single in-flight request (429 beyond) | `u2_api/main.py`, `u2_api/errors.py` |
| BR2.12 | Local endpoint only, no telemetry | `u2_api/config.py`, `u2_api/model_client.py` |
| NFR1.1 / NFR1.5 | Tax math under 100 ms p95; engine imports no I/O | `u2_api/engine.py`, `tests_u2/test_engine.py` |
| NFR5.1 | Loopback-only model endpoint; private data directory | `u2_api/config.py`, `u2_api/store.py` |
| NFR5.3 / NFR5.9 | No `dangerouslySetInnerHTML`; one allowed browser origin | `web/.eslintrc.json`, `u2_api/main.py` |
| NFR6.1 / NFR6.3 / NFR6.6 / NFR6.7 | WAL + transactions, idempotent schema, whitelisted log fields, tool trace | `u2_api/store.py`, `u2_api/main.py` |

## Users and Value

The primary evaluator named in `vision.md` is a technical hiring manager or
senior engineering lead, so the product is positioned as an institutional-grade
fintech workspace rather than a generic chatbot wrapper. Three demonstration
goals drive the design: structured-extraction reliability with provenance, a
deterministic-plus-generative hybrid where the model never computes, and
traceable engineering with an automated golden evaluation suite.

## Explicit Non-Goals

From `vision.md` section 4, and corroborated by the absence of any such code:

- No multi-user authentication, OAuth, cloud database or multi-tenancy.
- No tax-return filing, W-2 OCR or itemised-deduction receipts.
- No billing or RBAC.
- No cloud model calls, external telemetry or analytics anywhere in the tree.

## Data Governance Posture

Every value that could leave the machine is constrained by code, not policy
alone: `Settings.validate()` refuses to start unless `LOCAL_LLM_BASE_URL`
resolves to loopback; the only HTTP target is that base URL; the API allows one
browser origin; the store creates its directory with mode `0700`; and the log
formatter emits a fixed whitelist of fields that never includes document text.

## Related Artifacts

- Architecture and interaction diagrams: `architecture.md`
- Module and file classification: `code-structure.md`
- HTTP and port contracts: `api-documentation.md`
- Component list: `component-inventory.md`
- Versions: `technology-stack.md`
- Dependency graph: `dependencies.md`
- Quality, tests and debt: `code-quality-assessment.md`
- Project-level documentation that predates this scan: `vision.md` and
  `mockup.html` at the repository root.
