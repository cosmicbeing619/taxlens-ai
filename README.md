# TaxLens AI

A **100% local, privacy-first fintech workspace** for ingesting multi-year IRS tax documents, running deterministic progressive bracket simulations, and asking citation-grounded questions using a local Qwen model—with **zero cloud API calls**, **zero external telemetry**, and **zero LLM arithmetic**.

---

## Key Features

- **Two-Stage Deterministic PDF Ingestion (`u1_extraction/`)**: Parses dense multi-column IRS Revenue Procedure PDFs locally with `pdfplumber` before sending only candidate Markdown tables (up to 6 prioritized pages) to a local Qwen model for schema-constrained JSON extraction (`TaxYearSchema`).
- **Cell-Pattern Table Detection & Normalization**: Matches IRS tax rate schedules by cell patterns (percentages + `"Over $X"` / `"Not over $X"` ranges) rather than fragile header keywords, separately extracts Standard Deduction tables, and normalizes currency/percent strings deterministically.
- **Programmatic Invariant Checks & Confidence Flags**: Validates contiguous brackets starting at `$0`, strictly ascending tax rates, an unbounded top bracket, and non-negative deductions. Automatically performs one repair retry on malformed JSON and flags partial extractions with an amber badge in the UI.
- **Zero-LLM-Arithmetic Neuro-Symbolic Engine**: A standalone, stateless Python `TaxEngine` powers both the interactive simulator (`/simulate`, `/diff`) and the copilot's native tool calls (`calculate_tax()`, `diff_tax_years()`), guaranteeing 100% reproducible tax math.
- **Hybrid Local RAG Copilot with Provenance**: Combines `SQLite FTS5` (BM25 keyword search) and `sqlite-vec` (dense local embeddings) in a single local database file. Every answer returns collapsible tool-call traces and clickable `[Document, Page, Table]` citation pills that scroll to and highlight the source row.
- **Ephemeral, Privacy-First Session Lifecycle**:
  - **No Pre-Loaded Data**: Starts completely empty until you upload PDFs.
  - **Session-Only Wipe**: Automatically purges SQLite rows (`PRAGMA secure_delete = ON`, `VACUUM`, `wal_checkpoint(TRUNCATE)`) on backend startup and when the last browser tab closes (`BroadcastChannel` + `localStorage` tab tracking with `sendBeacon` on `pagehide`).
  - **2-Year FIFO Sliding Window**: Retains at most 2 uploaded tax years at once; uploading a 3rd automatically evicts the oldest year and its slabs, chunks, and embeddings.
- **Responsive Split-Pane Fintech UI**: Built with Next.js (App Router), TypeScript (`strict: true`), Tailwind CSS, and `shadcn/ui`. Features a 60/40 desktop split-pane layout (stacking cleanly below `900px`, compacting nav labels below `1180px`), skeleton loading states, and WCAG 2.1 AA accessibility (`aria-live`, focus management, `prefers-reduced-motion`).

---

## Architecture Overview

TaxLens AI is organized as a single-repository monorepo with three cohesive units:

```text
+-------------------------------------------------------------------+
|                     U3: Next.js Web Workspace                     |
|  Navbar | KPI Cards | Simulator & YoY Diff | Slab Table | Copilot |
|        BroadcastChannel / pagehide session tracking + ARIA        |
+-------------------------------+-----------------------------------+
                                | REST / OpenAPI 3.1 (JSON)
                                v
+-------------------------------------------------------------------+
|                     U2: Python FastAPI Service                    |
|  API Layer  |  TaxEngine (Deterministic Math)  |  Copilot Service |
|  LocalModelClient (.env)  |  SQLite + FTS5 + sqlite-vec Store     |
|        Startup/Session Wipe (in-place) & 2-Year FIFO Eviction     |
+-------------------------------+-----------------------------------+
                                | In-Process Python / Pydantic
                                v
+-------------------------------------------------------------------+
|                   U1: u1_extraction (Library)                     |
|  pdfplumber Pre-Parser -> Markdown Tables -> Qwen JSON Extractor  |
|        Numeric Normalization | Invariant Checks | Provenance      |
+-------------------------------+-----------------------------------+
                                | OpenAI-Compatible Local Endpoint
                                v
+-------------------------------------------------------------------+
|               Local Ollama (Qwen LLM + Local Embeddings)          |
+-------------------------------------------------------------------+
```

### Design Guardrails

- **Strict Local-Only Execution**: Tax PDFs, extracted slabs, chunks, and embeddings never leave the local machine.
- **Single Source of Truth**: Both the UI simulator and the copilot call the exact same Python `TaxEngine` functions.
- **Bounded Context**: Extraction limits input to prioritized table pages, and `/chat` caps history to the last 4 turns with non-streaming JSON responses (`{ answer, tool_trace, citations }`).
- **Standardized Error Handling**: All API failures return `{ code, message, detail? }` with explicit timeouts (`60s` chat/extraction, `30s` embeddings) and 1 retry.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend (U3)** | Next.js (App Router), TypeScript (`strict: true`), Tailwind CSS, `shadcn/ui`, Lucide Icons, Vitest |
| **Backend (U2)** | Python FastAPI, Pydantic, OpenAPI 3.1, `pytest` |
| **Extraction (U1)** | `pdfplumber`, Pydantic `TaxYearSchema`, programmatic invariant validators |
| **Local Storage** | SQLite with `FTS5` (BM25) and `sqlite-vec` (dense vector search) |
| **Local AI Runtime** | OpenAI-compatible Ollama endpoint (`LOCAL_LLM_BASE_URL`, `LOCAL_QWEN_MODEL`) + local embeddings (`nomic-embed-text` or `bge-m3`) |

---

## Prerequisites

1. **Python 3.11+** and **Node.js 18+** (with `npm`).
2. **Ollama** installed and running locally at `http://localhost:11434`.
3. Pull a local Qwen model and an embedding model:

```bash
ollama pull qwen2.5:7b-instruct
ollama pull nomic-embed-text
```

*(You can substitute another local Qwen model tag via `.env`.)*

---

## Quick Start

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd taxlens-ai
```

### 2. Configure environment variables

Create a `.env` file in the repository root:

```env
LOCAL_LLM_BASE_URL=http://localhost:11434/v1
LOCAL_QWEN_MODEL=qwen2.5:7b-instruct
LOCAL_EMBED_MODEL=nomic-embed-text
```

### 3. Start the app (single command)

```bash
make up
```

This launches both the FastAPI backend and the Next.js frontend locally.

### 4. Test with real IRS Revenue Procedure PDFs

Download any two official IRS Annual Inflation Adjustment PDFs (for example, Tax Years 2025 and 2026) and upload them in the UI:

```bash
mkdir -p sample-docs && cd sample-docs
curl -fsSLO "[https://www.irs.gov/pub/irs-drop/rp-24-40.pdf](https://www.irs.gov/pub/irs-drop/rp-24-40.pdf)"   # Tax Year 2025
curl -fsSLO "[https://www.irs.gov/pub/irs-drop/rp-25-32.pdf](https://www.irs.gov/pub/irs-drop/rp-25-32.pdf)"   # Tax Year 2026
```

Other compatible IRS Revenue Procedures (`rp-16-55.pdf` through `rp-26-35.pdf`) are available at `https://www.irs.gov/pub/irs-drop/`. Uploading a 3rd tax year automatically replaces the oldest uploaded year.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/documents` | Upload and extract a PDF (max 10 MB / 50 pages; triggers 2-year FIFO eviction if 2 years are already loaded) |
| `GET` | `/slabs` | Retrieve extracted `TaxYearSchema` brackets and standard deductions |
| `POST` | `/simulate` | Run deterministic progressive tax calculation for income, year, and filing status |
| `GET` | `/diff` | Compare bracket thresholds and standard deductions between the 2 active tax years |
| `POST` | `/chat` | Non-streaming grounded RAG Q&A returning `{ answer, tool_trace, citations }` |
| `POST` | `/reset` | Explicitly wipe active session data (also triggered automatically on startup / last-tab close) |

---

## Verification & Testing

Run the full check suite for the extraction library (linting, formatting, static typing, and tests with an **80% line + branch coverage** floor):

```bash
make check
```

This runs:

```bash
ruff check . && black --check . && mypy u1_extraction && pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80
```

All unit and integration tests run **offline** using fake model clients, in-memory persistence ports, and fixture Markdown tables—no live Ollama server or network access required during tests.

---

## Engineering & AIDLC Artifacts

This project was built using a gated **AIDLC (AI-Driven Lifecycle)** workflow across Inception, Elaboration, and Construction (`U1 -> U2 -> U3`). Specification documents, architecture decisions, wireframes, contracts, and test verification records are preserved under `.aidlc/` and `AGENTS.md` for full auditability.

---

## Out of Scope (v1)

- Multi-user authentication, OAuth, or cloud databases
- Form 1040 generation or W-2 / receipt OCR
- State/local taxes, AMT, capital gains schedules, or tax credits
- SaaS billing or external telemetry
