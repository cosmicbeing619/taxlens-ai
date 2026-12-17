# Constraint Register — TaxLens AI

## Upstream Inputs

- `intent-statement` — scope boundaries, out-of-scope items, local-first requirement [desc]
- `competitive-analysis` — competitor weaknesses inform constraints [desc]
- `market-trends` — local-first privacy and deterministic computation trends [desc]
- `build-vs-buy` — build-all-locally decision excludes cloud options [desc]

## Technical Constraints

| ID | Constraint | Type | Source |
|----|-----------|------|--------|
| TC-1 | 100% local execution — zero cloud API calls for LLM or embeddings | Hard | [desc][Q6] |
| TC-2 | LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL configurable via .env | Hard | [desc] |
| TC-3 | Local embeddings: nomic-embed-text or bge-m3 only | Hard | [desc] |
| TC-4 | Local persistence: SQLite + sqlite-vec or LanceDB only | Hard | [desc] |
| TC-5 | Deterministic PDF table pre-parser (pdfplumber/Docling) before Qwen JSON schema extraction | Hard | [desc] |
| TC-6 | Zero LLM arithmetic — all tax math via pure calculator tool functions | Hard | [desc] |
| TC-7 | Frontend must match mockup.html layout, colors, and component hierarchy | Hard | [desc] |
| TC-8 | font-variant-numeric: tabular-nums on all percentages, currency, table columns | Hard | [desc] |
| TC-9 | No multi-user auth, OAuth, or cloud database (out of scope per vision) | Soft | [desc] |

## Organizational Constraints

| ID | Constraint | Type | Source |
|----|-----------|------|--------|
| OC-1 | Solo project — no organizational blockers, no change freeze | Soft | [Q5] |
| OC-2 | $0 cloud/infrastructure budget | Hard | [Q4] |
| OC-3 | Timeline paced through 29-stage AIDLC gated workflow | Soft | [Q4] |

## Regulatory Constraints

| ID | Constraint | Type | Source |
|----|-----------|------|--------|
| RC-1 | Data residency — all tax PDFs, extracted JSON slabs, vector embeddings stay on local disk | Hard | [Q2] |
| RC-2 | Zero egress privacy — no cloud model calls, no external telemetry | Hard | [Q2] |

## Integration Constraints

| ID | Constraint | Type | Source |
|----|-----------|------|--------|
| IC-1 | Greenfield — no existing systems, ERPs, or external services to integrate | Hard | [Q1] |
| IC-2 | Only external runtime dependency: local Ollama at http://localhost:11434/v1 | Hard | [Q1] |

## Assumptions & Open Questions

None.
