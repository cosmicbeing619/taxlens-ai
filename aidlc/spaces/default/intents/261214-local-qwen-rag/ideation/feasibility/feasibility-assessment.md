# Feasibility Assessment — TaxLens AI

## Upstream Inputs

- `intent-statement` — problem statement, target customer, success metrics, initiative trigger, initial scope signal, assumptions [desc]
- `competitive-analysis` — competitor categories, strengths/weaknesses, differentiation [desc]
- `market-trends` — IRS Rev. Proc. cycle, local-first AI privacy, deterministic computation [desc]
- `build-vs-buy` — build-all-locally decision, component matrix [desc]

## Technical Viability

TaxLens AI running 100% locally is **technically feasible**. All required components have mature local implementations:

| Component | Local Option | Maturity | Fit |
|-----------|-------------|----------|-----|
| LLM inference | Qwen via Ollama (OpenAI-compatible endpoint at http://localhost:11434/v1) | High | Meets LOCAL_LLM_BASE_URL / LOCAL_QWEN_MODEL config [desc] |
| Embedding model | nomic-embed-text or bge-m3 | High | Local vector search [desc] |
| Vector storage | SQLite + sqlite-vec or LanceDB | High | Hybrid BM25 + vector, zero network [desc] |
| PDF table pre-parser | pdfplumber or Docling | High | Deterministic Markdown table extraction [desc] |
| Tax calculator | Pure TypeScript/Python functions | High | Zero LLM arithmetic; tool-backed math [desc] |
| Frontend | Next.js + shadcn/ui + Tailwind | High | Matches mockup.html layout/colors/components [desc] |

## Risk Analysis

**High risk — Quantized local model accuracy:** Local quantized Qwen models (7B–32B) may struggle with structured JSON schema extraction from complex multi-column tax tables. Mitigation: deterministic PDF table pre-parser (pdfplumber/Docling) converts tables to clean Markdown *before* Qwen sees them, so Qwen only extracts schema from structured text. [desc][Q1]

**Medium risk — Context window limits:** Passing full tax documents to a local model may exceed context limits. Mitigation: pre-filter to 2–4 relevant Markdown table pages plus top-k retrieved RAG chunks. [assumption]

**Low risk — Local hardware constraints:** Consumer/developer workstation running quantized models is sufficient for portfolio evaluation; no production serving required. [assumption]

**Low risk — Zero cloud budget:** Local stack has zero infrastructure cost; all components run on developer hardware. [desc]

## Conclusion

Feasible. The 100% local architecture with deterministic PDF pre-parser + Qwen JSON schema extraction, local embeddings + SQLite/LanceDB, and pure calculator tools for tax math meets all success metrics: 100% numeric accuracy, 0% LLM arithmetic, UI matching mockup.html, and zero cloud calls. [desc][Q3]

## Assumptions & Open Questions

- Hardware & Latency Constraint: Assume consumer/developer workstation hardware running a quantized local Qwen model (7B–32B); keep LLM context compact by passing only pre-filtered Markdown tax table pages (2–4 pages) for extraction and top-k retrieved chunks for RAG. [assumption]
- Zero-Setup Evaluator Experience: Bundle sample-docs/ (IRS Rev. Proc. 2024-40 and 2025-32) and a one-click "Load Sample Docs" workflow so an evaluator can run the app locally without manual database setup. [assumption]
