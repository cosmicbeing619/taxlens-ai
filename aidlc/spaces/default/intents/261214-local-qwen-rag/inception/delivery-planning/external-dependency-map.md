# External Dependency Map - TaxLens AI

Items outside the team that can hold a Bolt up. Owner is the person who makes it happen; lead time is an estimate.

| ID | Dependency | Owner | Lead Time | Blocks | If It Slips |
|---|---|---|---|---|---|
| ED-1 | Ollama installed and serving at `LOCAL_LLM_BASE_URL` (http://localhost:11434/v1) | Developer | Minutes | Bolt 1 (live extraction), Bolt 2 (copilot) | U1's tests run against recorded fixtures; the live demo waits |
| ED-2 | Qwen model pulled (`LOCAL_QWEN_MODEL`) | Developer | Minutes to hours (model size) | Bolt 1 live demo | Use a smaller quantized Qwen for development; switch via .env |
| ED-3 | Local embedding model pulled (`LOCAL_EMBEDDING_MODEL`, nomic-embed-text or bge-m3) | Developer | Minutes | Bolt 2 (retrieval) | Bolt 1 still completes; Bolt 2's RAG tests wait |
| ED-4 | Sample tax PDFs (IRS Rev. Proc. 2024-40 and 2025-32) | Developer | Minutes (download) | Bolt 1 demo, Bolt 2 sample loading, Bolt 3 walkthrough | Use small hand-made Markdown tables as fixtures; the sample-docs bundle fills later |
| ED-5 | Local hardware able to run the quantized model | Developer | Already owned | All Bolts | Smaller model or shorter context (already budgeted) |

Everything else is inside the project: no external team hand-offs, approvals, or data windows.

## Assumptions & Open Questions

- Lead times are estimates for a typical developer workstation and a 7B-32B quantized model.
