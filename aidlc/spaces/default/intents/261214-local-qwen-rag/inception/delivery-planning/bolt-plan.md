# Bolt Plan - TaxLens AI

Upstream inputs: `requirements`, `components`, `unit-of-work`, `unit-of-work-dependency` (plus the stories, mockups, contracts and team practices this plan references).

A **Bolt** is one build pass over a piece of the work, ending in something that runs. The Unit DAG is a strict chain (U1 -> U2 -> U3), so the Bolt sequence follows topology: risk-first, one Unit per Bolt.

## Bolt Sequence

### Bolt 1 - u1-extraction-pipeline (the riskiest slice)

- **Included Units of Work**: U1 (PDF pre-parser, Qwen slab extraction, invariants, confidence flag) - kind `library`.
- **Walking skeleton**: not applicable (the team affirmed no walking skeleton).
- **Definition of Done**: pdfplumber extracts tables to Markdown with provenance; Qwen JSON-schema extraction populates SlabSet via the ModelClientPort fake; invariant violations are refused with the violated rule named; partial extraction carries the confidence flag; pytest suite passes with 80% line + branch coverage on U1.
- **Confidence hypothesis**: deterministic table pre-parsing plus JSON-schema extraction yields 100% numeric accuracy on the bundled tax tables, and invariants catch a malformed extraction. Shipping this proves the riskiest unknown (quantized-model extraction accuracy) before anything builds on it.
- **Expected demo**: run extraction on a sample Rev. Proc. page and show validated SlabSet JSON with page provenance, then show one refused invariant.

### Bolt 2 - u2-tax-rag-api

- **Included Units of Work**: U2 (TaxEngine, RagIndexer, CopilotService, ApiLayer, StorageRepository, LocalModelClient) - kind `service`.
- **Definition of Done**: FastAPI serves POST /documents, GET /slabs, POST /simulate, POST /chat, GET /diff per the OpenAPI contract; calculate_tax golden cases pass; hybrid retrieval returns cited chunks; the copilot calls calculate_tax as a tool and abstains when unanswerable; pytest suite passes with 80% line + branch coverage.
- **Confidence hypothesis**: the pinned REST contract holds end to end, all tax figures come from the deterministic engine, and the grounded copilot cites or abstains correctly. Proves the system's correctness core and its trust surface.
- **Expected demo**: curl a sample upload, simulate $120,000, ask "what's the tax on $210,000?" and show the tool call plus citation pills, then a YoY diff.

### Bolt 3 - u3-split-pane-ui

- **Included Units of Work**: U3 (WorkspaceShell, SimulatorPanel, SlabTable, CopilotDock with the citation bridge) - kind `ui`.
- **Definition of Done**: all 8 refined-mockup screens and states render against the real API; the split-pane layout, palette and tabular figures match mockup.html; citation pills scroll to and flash the matching row; axe reports no serious/critical violations; Vitest suite passes with 80% line + branch coverage.
- **Confidence hypothesis**: the UI can reach every state the design defines (loading, empty, error, partial, success) and the citation bridge works with real backend data. Proves the product is actually usable end to end.
- **Expected demo**: full walkthrough - load sample docs, drag the slider, toggle Compare YoY, chat with citations, trigger the empty and error states.

## Execution Settings

- **Construction Iteration**: unit-major (each Unit's stages then its checkpoint).
- **Construction Execution**: serial.
- **Construction Checkpoints**: enabled.
- **Verification command**: selected with the person at the end of this stage (see the protected question).

## Assumptions & Open Questions

None.
