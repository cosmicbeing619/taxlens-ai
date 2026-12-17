# Tech Stack Decisions - u1-extraction-pipeline

Upstream: `functional-spec`, `rules`, `requirements`, `contract-summary`.

## Decisions

| Area | Choice | Rationale | Alternative rejected |
|---|---|---|---|
| Language | Python 3.11+ | Contract 1 is a Python library; the team is comfortable; pdfplumber is Python | Node.js (weaker PDF table tooling) |
| PDF tables | pdfplumber | Pure Python, offline, deterministic table extraction with coordinates | Docling (heavier model-based pipeline, larger dependency), PyPDF2 (no table model) |
| Schema models | Pydantic v2 | Contract 1's models are Pydantic; validation is the schema check itself | dataclasses (no validation) |
| Tests | pytest + coverage | Team-affirmed runner; test-after methodology | unittest |
| Lint/format | Ruff + Black | Team-affirmed | flake8 + isort |
| Persistence | SQLite + sqlite-vec via the port | Contract 4 (C4) local persistence; the port keeps U1 independent of the implementation | LanceDB (kept as the alternative for U2 if needed) |
| Typing | `mypy`-clean type hints, `from __future__ import annotations` | NFR7 maintainability; strict TS applies to U3 only | untyped Python |

## Derived NFR IDs

- **NFR1.1** Pre-parse + normalize a 50-page PDF in under 5 s on the developer workstation (measured by a benchmark test over the sample documents).
- **NFR1.2** Model extraction of up to 4 candidate pages in under 10 s (excluding model-server latency beyond the 60 s timeout budget; measured end to end with the local model).
- **NFR2.1** Numeric accuracy: every bracket boundary and rate from the sample documents matches the source tables exactly (golden-file tests); no arithmetic outside the pure functions.
- **NFR3.1** 80% line + branch coverage of U1 with pytest, enforced locally.
- **NFR6.1** Structured local logs (INFO: document_id, stage, duration, warning count, refusal code) plus the warnings carried on ExtractionResult; no external telemetry.
- **NFR7.1** Ruff + Black clean.
- **NFR7.2** Full type hints; no `Any` in public signatures.

## Dependency Notes

- Runtime: pdfplumber, pydantic.
- Dev: pytest, pytest-cov, ruff, black, mypy.
- The model client and the persistence implementation are NOT dependencies of U1 - it depends on the Protocols only.

## Assumptions & Open Questions

- The six NFR questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
