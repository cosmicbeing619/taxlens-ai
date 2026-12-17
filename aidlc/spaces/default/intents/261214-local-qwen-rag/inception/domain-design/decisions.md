# Architecture Decisions - TaxLens AI (Domain Design)

Each ADR follows the Inception phase guardrail structure: Context, Decision, Consequences, Alternatives Rejected.

## ADR-001: Six bounded backend components plus a repository

- **Context**: The backend is one FastAPI process, but it carries several concerns with different change rates and failure modes: deterministic PDF parsing, LLM-facing extraction, pure tax math, retrieval indexing, grounded conversation, and the HTTP surface. A single module would couple the deterministic core to model behaviour.
- **Decision**: Decompose into ApiLayer, PdfPreParser, SlabExtractor, TaxEngine, RagIndexer, CopilotService, plus StorageRepository and LocalModelClient.
- **Consequences**: The deterministic core (TaxEngine, PdfPreParser) is testable without the model; each LLM-facing component can be stubbed at LocalModelClient; there are more files and interfaces to maintain, and one process keeps deployment trivial.
- **Alternatives Rejected**: Three coarse components (ingestion/intelligence/API) - rejected because the tax engine and parser would be buried inside an "intelligence" bucket they do not belong to; a single backend component - rejected because it would concentrate LLM, math and persistence in one untestable unit.

## ADR-002: Four frontend components with the citation bridge inside the dock

- **Context**: The UI has a shell plus three distinct panes; citation pills live in the dock but act on the table.
- **Decision**: WorkspaceShell (layout, navbar, shared state), SimulatorPanel, SlabTable, CopilotDock - with the bridge as a responsibility of CopilotDock (it asks SlabTable to highlight a row).
- **Consequences**: Panels render independently and the highlight flow has one owner; the dock carries two concerns (chat and bridging).
- **Alternatives Rejected**: A single frontend component - rejected as untestable; a separate CitationBridge component - rejected as a five-line concern that would fragment the four-surface answer the person chose.

## ADR-003: Entity ownership by producing component

- **Context**: Each entity needs exactly one owner; ambiguous ownership is a design smell.
- **Decision**: TaxDocument is owned by PdfPreParser (it creates it); TaxYear, TaxBracket and StandardDeduction by SlabExtractor; DocumentChunk and EmbeddingRecord by RagIndexer; ConversationTurn and Citation by CopilotService. StorageRepository persists but owns no domain entity.
- **Consequences**: Ownership follows creation, so lifecycle rules live with the logic that makes the entity; the repository stays a mechanism.
- **Alternatives Rejected**: One storage component owning everything - rejected because it would make the repository the de facto domain model; ingestion owning tax data - rejected because the extractor writes those records.

## ADR-004: REST boundary with in-process synchronous calls

- **Context**: Frontend and backend are separate processes; backend components share one process.
- **Decision**: The frontend talks to ApiLayer only over REST (non-streaming chat in v1); backend components call each other synchronously in-process through typed interfaces, with StorageRepository mediating persistence.
- **Consequences**: One network boundary to secure and test; no message bus to operate; synchronous LLM calls need timeouts (LocalModelClient owns them).
- **Alternatives Rejected**: Event-driven backend - rejected as operational overhead with no consumer for events; embedded Python runtime in the frontend - rejected as fragile and non-idiomatic.

## ADR-005: A single LocalModelClient component

- **Context**: Three components call the same OpenAI-compatible endpoint for chat, tools and embeddings.
- **Decision**: One component owns endpoint configuration, request shapes, timeouts, one retry, and error mapping; SlabExtractor, RagIndexer and CopilotService depend on it.
- **Consequences**: Configuration and failure messaging are defined once; swapping model or endpoint touches one file; it is a shared dependency of three components (accepted, it is a leaf).
- **Alternatives Rejected**: Each caller talking to the endpoint - rejected as triplicated config and inconsistent errors.

## ADR-006: TaxEngine standalone, shared by the API and the copilot

- **Context**: The UI needs tax math directly; the copilot needs it as a tool; the model must never do arithmetic.
- **Decision**: A pure TaxEngine component with no persistence (reads slabs through the repository), called by ApiLayer and CopilotService.
- **Consequences**: One arithmetic authority, trivially unit-testable; the copilot's tool call and the slider share identical results.
- **Alternatives Rejected**: Engine inside CopilotService - rejected because the UI would then depend on the LLM path; engine in the frontend - rejected because it would duplicate math and break the single-authority rule.

## Assumptions & Open Questions

- Slab-set identity is a surrogate `slab_set_id` keyed to (document, tax year, filing status); the exact uniqueness constraint is finalized in Functional Design.
- ApiLayer does not read the database directly; a health check, when added, goes through StorageRepository and adds it to ApiLayer's `depends_on` at that time.
- Open question: offline vulnerability-database refresh cadence (carried from requirements).
