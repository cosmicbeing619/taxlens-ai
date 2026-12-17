# Units of Work - TaxLens AI

## Upstream Inputs

- `components` - 12 components in the Domain Design catalogue
- `decisions` - ADR-001 to ADR-006
- `requirements` - FR1-FR7, NFR1-NFR7
- `stories` - US1.1-US7.1
- `mockups` / `interaction-spec` - screens, controls and commands the stories are reached through

## Unit Overview

| Unit ID | Directory | Kind | Complexity |
|---|---|---|---|
| U1 | u1-extraction-pipeline | library | L |
| U2 | u2-tax-rag-api | service | L |
| U3 | u3-split-pane-ui | ui | L |

## U1 - Extraction Pipeline (`u1-extraction-pipeline`, kind: `library`)

**Responsibilities**: PdfPreParser and SlabExtractor components - deterministic PDF table extraction to Markdown with provenance, Qwen JSON-schema slab extraction, invariant checks, and the full|partial confidence flag. Owns TaxDocument, TaxYear, TaxBracket and StandardDeduction. Declares the port interfaces it consumes (persistence and model-client as Python `Protocol`s); U2 supplies the SQLite- and Ollama-backed implementations, and U1's tests use in-memory fakes, so U1 never imports U2 code.

**Delivers**: a Python library that turns a tax PDF into validated TaxYearSchema JSON ready for persistence.

**Deployment model**: shared library embedded in U2's process.

**Implementation notes**:
- pdfplumber for table extraction (pure Python, local).
- LocalModelClient is stubbed in U1 tests through the declared port with recorded Qwen replies; no live model in unit tests.
- Invariants: contiguous brackets, ascending rates, unbounded last bracket, non-negative deduction; every failure names the violated rule.
- Test-after: implement each layer (parser, extractor, invariants), then its pytest suite; 80% line+branch floor.

**Complexity rationale**: L - the riskiest slice (quantized-model accuracy is mitigated here by the deterministic parser).

## U2 - Tax Engine and RAG Copilot API (`u2-tax-rag-api`, kind: `service`)

**Responsibilities**: TaxEngine, RagIndexer, CopilotService, ApiLayer, StorageRepository, LocalModelClient. Deterministic calculate_tax and YoY diff, hybrid BM25+vector retrieval, grounded copilot with tool calling and citations, the FastAPI surface, SQLite persistence, and the one model-server client.

**Delivers**: the runnable FastAPI service exposing POST /documents, GET /slabs, POST /simulate, POST /chat, GET /diff.

**Deployment model**: FastAPI process launched by the single start command, embedded in the monolithic local deploy.

**Implementation notes**:
- TaxEngine is pure Python with no LLM import; 100% branch coverage target for its bracket math.
- sqlite-vec + FTS5 in one SQLite file; migrations on startup.
- The copilot exposes calculate_tax as a native tool; a test asserts no arithmetic in the model path (all numbers come from tool results).
- Health and error mapping live in ApiLayer; endpoint config is read once from .env.

**Complexity rationale**: L - five components plus two external dependencies in one process, with the tool-calling loop.

## U3 - Split-Pane UI (`u3-split-pane-ui`, kind: `ui`)

**Responsibilities**: WorkspaceShell, SimulatorPanel, SlabTable, CopilotDock - the mockup-faithful layout, navbar segments, simulator, slab table with citation highlight, chat dock with tool traces and citation pills.

**Delivers**: the Next.js app that renders every screen and state in the refined mockups against U2's REST contract.

**Deployment model**: embedded - served alongside the API by the single start command (dev server in development).

**Implementation notes**:
- Tailwind with the design tokens from the design-system mapping; shadcn/ui primitives restyled.
- All diagrams and components ASCII-safe; tabular-nums on every figure.
- Vitest + Testing Library; the API is mocked with the OpenAPI contract fixtures.
- WCAG 2.1 AA checks (axe) in the test suite.

**Complexity rationale**: L - four surfaces, eight screens and all their states.

## Dependency Summary

U3 -> U2 -> U1 (arrow = depends on: the UI needs the API, the API needs the extraction library). Topology only; build order is Delivery Planning's call.
