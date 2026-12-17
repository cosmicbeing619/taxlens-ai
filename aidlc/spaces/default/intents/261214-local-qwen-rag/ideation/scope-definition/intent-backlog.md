# Intent Backlog — TaxLens AI

## Upstream Inputs

- `intent-statement` — problem statement, target customer, success metrics [desc]
- `scope-document` — MVP scope, boundary, success metrics, constraints [desc]

## Prioritization Method

MoSCoW prioritization applied per Q2. Backlog items are proto-Units that will be decomposed into Construction Units in the next phase.

## Must-Have (MVP)

| ID | Capability | Value | Dependency | Source |
|----|-----------|-------|------------|--------|
| MB-1 | Deterministic PDF table pre-parser (pdfplumber/Docling) | Enables 100% numeric accuracy on tax tables | None | [desc][Q2] |
| MB-2 | TaxYearSchema JSON extraction with invariant checks | Structured slab data for simulation | MB-1 | [desc][Q2] |
| MB-3 | Deterministic calculate_tax() tool | Zero LLM arithmetic for marginal/effective rates | MB-2 | [desc][Q2] |
| MB-4 | YoY diff engine | Bracket threshold and deduction deltas | MB-2 | [desc][Q2] |
| MB-5 | Local Qwen RAG with citation pills | Grounded Q&A against extracted slabs | MB-2 | [desc][Q2] |
| MB-6 | Local embeddings (nomic-embed-text or bge-m3) | Vector search for tax rule chunks | MB-5 | [desc][Q2] |
| MB-7 | SQLite/LanceDB persistence | Local hybrid BM25 + vector storage | MB-5, MB-6 | [desc][Q2] |
| MB-8 | Split-pane UI matching mockup.html | Evaluator-facing analytical canvas | MB-3, MB-4, MB-5 | [desc][Q2][Q7] |
| MB-9 | Multiple filing statuses (Single, Married Joint, Married Separate, HOH) | Correct brackets per status | MB-2, MB-3 | [desc][Q2] |
| MB-10 | 2025 vs. 2026 YoY diff mode | Threshold shift visibility | MB-4 | [desc][Q2] |
| MB-11 | Pre-bundled sample docs + one-click "Load Sample Docs" | Zero-friction evaluator onboarding | MB-1 | [desc][Q2] |

## Could-Have (Post-MVP)

| ID | Capability | Value | Source |
|----|-----------|-------|--------|
| CH-1 | State/international tax regimes (UK/India) | Broader applicability | [desc][Q2] |
| CH-2 | Capital gains brackets | Investment tax coverage | [desc][Q2] |
| CH-3 | Tax credits (EITC, CTC, etc.) | Reduced liability modeling | [desc][Q2] |
| CH-4 | 3+ year multi-year trend charts | Historical comparison | [desc][Q2] |

## Won't-Have (Explicitly Out of Scope)

| ID | Capability | Reason | Source |
|----|-----------|--------|--------|
| WH-1 | Multi-user authentication, OAuth | Non-goal per vision | [desc][Q2] |
| WH-2 | Cloud database | Non-goal per vision | [desc][Q2] |
| WH-3 | Full Form 1040 generation | Non-goal per vision | [desc][Q2] |
| WH-4 | W-2 OCR, itemized deduction receipts | Non-goal per vision | [desc][Q2] |
| WH-5 | Multi-tenant SaaS billing, enterprise RBAC | Non-goal per vision | [desc][Q2] |
| WH-6 | Cloud LLM/embedding APIs | Local-first requirement | [desc][Q2] |

## Dependency Chain

```
MB-1 (PDF pre-parser)
  → MB-2 (TaxYearSchema JSON)
    → MB-3 (calculate_tax tool)
      → MB-8 (Split-pane UI)
    → MB-4 (YoY diff engine)
      → MB-8 (Split-pane UI)
    → MB-5 (Qwen RAG)
      → MB-6 (embeddings)
      → MB-7 (persistence)
        → MB-8 (Split-pane UI)
```

## Construction Unit Partition

Per the recorded assumption, Construction will be partitioned into 3 cohesive Units:

| Unit | Scope | Dependencies |
|------|-------|--------------|
| Unit 1 | PDF Table Pre-Parser & Qwen Structured Extraction | MB-1, MB-2 |
| Unit 2 | Deterministic Tax Engine & Hybrid RAG Copilot API | MB-3, MB-4, MB-5, MB-6, MB-7 |
| Unit 3 | Split-Pane Fintech UI matching @mockup.html | MB-8, MB-9, MB-10, MB-11 |

## Assumptions & Open Questions

None.
