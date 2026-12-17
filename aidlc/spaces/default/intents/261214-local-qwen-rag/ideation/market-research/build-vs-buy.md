# Build-vs-Buy Assessment — TaxLens AI

## Build-vs-Buy Calculus

Confirmed in Q6: [desc][Q6]

**Decision: Build all components locally.**

TaxLens AI runs 100% locally — no cloud APIs for LLM or embeddings. This is a hard requirement from the initial description: local Qwen via Ollama/OpenAI-compatible endpoint (LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL in .env), local embeddings (nomic-embed-text or bge-m3), SQLite/LanceDB persistence, zero external network calls. [desc][Q6]

### Components to Build

| Component | Build/Buy/Partner | Rationale | Source |
|---|---|---|---|
| LLM inference (Qwen) | Build (local via Ollama) | Local-first requirement; no cloud API calls | [desc][Q6] |
| Embedding model | Build (local: nomic-embed-text or bge-m3) | Local-first requirement; offline vector search | [desc][Q6] |
| Vector storage | Build (SQLite + sqlite-vec or LanceDB) | Local persistence; hybrid BM25 + vector retrieval | [desc][Q6] |
| PDF table pre-parser | Build (Docling or pdfplumber) | Deterministic table extraction before Qwen JSON schema | [desc][Q5][Q6] |
| Tax calculator | Build (pure TypeScript/Python functions) | Zero LLM arithmetic; deterministic tool-backed math | [desc][Q6] |
| Frontend | Build (Next.js + shadcn/ui + Tailwind) | Match mockup.html layout, colors, components | [desc][Q3] |

### Buy Options — Excluded

- Cloud LLM APIs (OpenAI, Anthropic, etc.): Excluded per local-first requirement — all inference runs locally. [desc][Q6]
- Cloud embedding APIs: Excluded — local embedding models only. [desc][Q6]
- Cloud vector databases (Pinecone, Weaviate cloud, etc.): Excluded — SQLite/LanceDB local only. [desc][Q6]

### Partner Options — Deferred

- Tax data providers for slab updates: Deferred to post-MVP; v1 uses sample IRS Rev. Proc. documents. [desc][Q5]

## Greenfield Status

TaxLens AI is a greenfield portfolio project, not an internal tool. No existing tools, SaaS products, or internal alternatives need to be integrated. Open-source local components (pdfplumber/Docling, local embeddings, SQLite/LanceDB, local Qwen via Ollama) serve as building blocks, not bought solutions. [desc][Q5]

## Assumptions & Open Questions

None.
