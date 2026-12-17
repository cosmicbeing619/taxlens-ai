# Intent Statement — TaxLens AI

## Problem Statement

Yearly tax slab circulars and revenue procedures (e.g., IRS Revenue Procedures) are dense, multi-table PDF documents filled with bracket thresholds, filing statuses, deductions, and conditional footnotes. Standard "chat with your PDF" prototypes fail on tax documents because naive text chunking destroys tabular relationships — separating tax percentages from their corresponding filing statuses and income boundaries — and because LLMs hallucinate arithmetic when computing marginal vs. effective tax rates. [desc][Q1]

TaxLens AI treats tax documents as structured financial models first and unstructured text second, extracting tax slabs into deterministic JSON schemas for real-time interactive simulation and multi-year comparison, paired with a tool-assisted, citation-grounded RAG copilot. [desc][Q1]

## Target Customer

The primary customer is a technical evaluator — a hiring manager or senior engineering lead reviewing a portfolio fintech application — who needs credible extraction accuracy, zero-hallucination tax math, and disciplined AIDLC artifacts. [desc][Q2] The simulated end-user persona analyzes yearly tax slabs and compares tax years through an interactive workspace. [Q2]

## Success Metrics

- 100% numeric accuracy on extracted tax slabs via deterministic PDF table pre-parser + Qwen JSON schema extraction [Q3]
- 0% LLM arithmetic — all tax math computed by deterministic calculator tools, never by the LLM [Q3]
- Frontend layout, colors, and components faithfully matching mockup.html [Q3]
- 100% local stack — local Qwen via Ollama/OpenAI-compatible endpoint, local embeddings (nomic-embed-text or bge-m3), SQLite/LanceDB persistence, zero cloud calls [Q3][desc]

## Initiative Trigger

Local-first privacy with zero cloud API dependencies drives this work — the architecture must run 100% locally using a local Qwen model via an OpenAI-compatible local endpoint (Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env). [desc][Q4] Deterministic numeric reliability on multi-column tax tables is required so quantized local models achieve accuracy. [Q4] A verifiable AIDLC workflow with explicit human approval gates is being initialized through AGENTS.md and .aidlc/01-inception-plan.md. [Q4][desc]

## Initial Scope Signal

**Workflow-selected scope:** `feature` (workflow-selected) [scope] **User-confirmed product boundary:** v1 leaves out multi-user auth/OAuth/cloud database, full Form 1040 generation/W-2 OCR/itemized deduction receipts, and multi-tenant SaaS billing/enterprise RBAC [Q8]

## Assumptions & Open Questions

- Assumption 1 (Local Runtime): Inference runs locally via an OpenAI-compatible endpoint at http://localhost:11434/v1 configured via LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL, and LOCAL_EMBEDDING_MODEL in .env.
- Assumption 2 (Test Corpus): Primary sample documents are IRS Rev. Proc. 2024-40 (Tax Year 2025) and Rev. Proc. 2025-32 (Tax Year 2026) in sample-docs/, covering Single, Married Filing Jointly, Married Filing Separately, and Head of Household.
- Assumption 3 (Offline Persistence): All structured slabs, document chunks, and vector embeddings persist locally on disk (SQLite + sqlite-vec or LanceDB) with zero external network calls.
- Open Question for Elaboration: Confirm backend architecture choice — a lightweight Python FastAPI service (native pdfplumber/Docling + Pydantic structured outputs + deterministic tax calculator) paired with the Next.js frontend matching @mockup.html.
