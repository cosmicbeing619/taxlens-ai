# Unit of Work Story Map - TaxLens AI

## Story to Unit Mapping

| Story | Units | Directory | Screens/Commands Covered |
|---|---|---|---|
| US1.1 | U1; U2; U3 | u1-extraction-pipeline; u2-tax-rag-api; u3-split-pane-ui | Upload/sample buttons (U3), POST /documents caps + refusal mapping (U2), PDF pre-parse + provenance + partial state (U1); sample documents bundled under U1's assets |
| US2.1 | U1; U2 | u1-extraction-pipeline; u2-tax-rag-api | Qwen schema extraction + invariants + persistence (U1); extraction endpoint + slabs reads (U2) |
| US3.1 | U2; U3 | u2-tax-rag-api; u3-split-pane-ui | calculate_tax, YoY diff, tool exposure (U2); compare-mode bracket/deduction delta display (U3) |
| US4.1 | U3; U2 | u3-split-pane-ui; u2-tax-rag-api | Simulator panel (U3) over POST /simulate (U2) |
| US5.1 | U2; U3 | u2-tax-rag-api; u3-split-pane-ui | Retrieval, copilot, citations (U2); chat dock, citation pills, highlight (U3) |
| US6.1 | U3 | u3-split-pane-ui | All screens and states from the refined mockups |
| US7.1 | U2; U3 | u2-tax-rag-api; u3-split-pane-ui | .env config, local model client, no-egress (U2); start command and frontend config (U3) |

## Cross-Cutting Rows

| Concern | Units |
|---|---|
| Design tokens and mockup fidelity | U3 |
| Zero-LLM-arithmetic guarantee | U2 (TaxEngine + tool loop), U1 (extraction numbers) |
| Local-only runtime | U2 (endpoint client, SQLite), U3 (no external calls) |

## Implementation Order Within Each Unit

- **U1**: PDF pre-parser -> slab extractor -> invariant checks -> confidence flag -> tests.
- **U2**: StorageRepository -> LocalModelClient -> TaxEngine -> YoY diff -> RagIndexer -> CopilotService -> ApiLayer -> tests.
- **U3**: WorkspaceShell -> SlabTable -> SimulatorPanel -> CopilotDock (incl. citation bridge) -> states -> tests.

## Coverage Verification

- Every enumerated story (US1.1-US7.1) is assigned.
- Every Unit has rows: U1 (US1.1, US2.1), U2 (US1.1, US2.1, US3.1, US4.1, US5.1, US7.1), U3 (US1.1, US3.1, US4.1, US5.1, US6.1, US7.1).
- Every screen, control and command in the refined mockups belongs to a Unit: the UI surfaces (U3), the API commands (U2), and extraction states (U1).
