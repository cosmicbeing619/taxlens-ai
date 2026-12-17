# Domain Design Questions

## Q1. [architect] How granular should the backend components be?
Context: The backend is one FastAPI service, but its internals can be one module or several bounded components with distinct ownership.

A. Six backend components: PDF pre-parser, slab extractor, tax engine, RAG indexer, copilot service, API layer (plus a storage repository)
B. Three coarse components: ingestion (parser + extractor), intelligence (tax engine + RAG + copilot), API layer
C. One backend component for everything
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q2. [architect] How should the frontend decompose into components?
Context: The UI has distinct panes with different lifecycles; it could be one app shell or several components.

A. Four UI components: workspace shell (navbar + layout), simulator panel, slab table, copilot dock (with a citation bridge coordinating table highlight)
B. One frontend component
C. Two: shell + everything else
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q3. [architect] Who owns each core entity?
Context: Each entity needs exactly one owning component. Entities in play: TaxDocument (uploaded PDF), TaxYear (slabs per year/status), DocumentChunk (rule text), EmbeddingRecord, ConversationTurn, Citation.

A. Documents by the pre-parser; TaxYear + brackets by the slab extractor; chunks + embeddings by the RAG indexer; conversation turns + citations by the copilot service
B. Everything owned by one storage repository
C. Documents and chunks by ingestion; tax data by the tax engine
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q4. [architect] What interaction style between components?
Context: All components run in one local process pair (FastAPI + Next.js).

A. Frontend calls backend only via REST; backend components interact by synchronous in-process calls through the storage repository
B. Event-driven within the backend (message bus)
C. Frontend calls Python modules directly (embedded runtime)
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q5. [architect] Is the local model client its own component?
Context: Qwen and the embedding model are reached through one OpenAI-compatible endpoint; several components call them.

A. Yes: one LocalModelClient component owns endpoint config, chat/completions, embeddings, timeouts and error mapping; extractor and RAG/copilot depend on it
B. No: each caller talks to the endpoint itself
C. Not yet defined
X. Other (please specify)

[Answer]:A

## Q6. [architect] Where does the deterministic tax engine sit relative to the copilot?
Context: The copilot must call calculate_tax as a tool; the UI also calls it directly.

A. TaxEngine is a standalone component that both the API layer and the copilot service call; it owns no persistence and reads slabs through the repository
B. TaxEngine lives inside the copilot service
C. TaxEngine lives inside the frontend (TypeScript)
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
