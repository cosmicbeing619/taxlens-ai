# RAID Log — TaxLens AI

## Upstream Inputs

- `intent-statement` — problem statement, target customer, success metrics, assumptions [desc]
- `competitive-analysis` — competitor weaknesses inform risks [desc]
- `market-trends` — IRS Rev. Proc. cycle, local-first privacy trends inform risks [desc]
- `build-vs-buy` — build-all-locally decision informs dependencies [desc]

## Risks

| ID | Risk | Likelihood | Impact | Mitigation | Source |
|----|------|-----------|--------|------------|--------|
| R-01 | Quantized local Qwen (7B–32B) may hallucinate on complex multi-column tax table extraction | Medium | High | Deterministic PDF pre-parser (pdfplumber/Docling) converts tables to clean Markdown before Qwen JSON schema extraction | [desc][Q1] |
| R-02 | Local model context window too small for full tax documents | Medium | Medium | Pre-filter to 2–4 relevant Markdown table pages + top-k retrieved RAG chunks | [assumption] |
| R-03 | Local Qwen JSON schema extraction may not achieve 100% numeric accuracy on quantized models | Medium | High | Deterministic pre-parser guarantees clean table structure; calculator tool verifies all math | [desc][Q3] |
| R-04 | Sample documents (IRS Rev. Proc. 2024-40, 2025-32) not readily available for evaluator | Low | Medium | Bundle sample-docs/ with one-click "Load Sample Docs" workflow | [assumption] |

## Assumptions

| ID | Assumption | Source |
|----|-----------|--------|
| A-1 | Consumer/developer workstation hardware can run quantized local Qwen (7B–32B) acceptably | [assumption] |
| A-2 | Local embeddings (nomic-embed-text or bge-m3) provide sufficient semantic search quality for tax rule queries | [desc] |
| A-3 | SQLite + sqlite-vec or LanceDB can handle hybrid BM25 + vector search for the document corpus | [desc] |

## Issues

| ID | Issue | Status | Owner | Source |
|----|-------|--------|-------|--------|
| I-01 | Backend architecture choice (Python FastAPI vs TypeScript) not yet confirmed | Open | Architect | [desc] |

## Dependencies

| ID | Dependency | Type | Status | Source |
|----|-----------|------|--------|--------|
| D-1 | Ollama running locally at http://localhost:11434/v1 with Qwen model | External | Not yet installed | [desc] |
| D-2 | pdfplumber or Docling library for PDF table pre-parsing | Library | Not yet installed | [desc] |
| D-3 | nomic-embed-text or bge-m3 embedding model available locally | Model | Not yet downloaded | [desc] |
| D-4 | SQLite + sqlite-vec or LanceDB for local vector storage | Library | Not yet installed | [desc] |
| D-5 | Next.js + shadcn/ui + Tailwind frontend scaffolded | Framework | Not yet scaffolded | [desc] |

## Assumptions & Open Questions

None.
