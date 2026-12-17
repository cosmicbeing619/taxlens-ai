# NFR Requirements Questions - u1-extraction-pipeline

## Q1. [architect] How is the 15 s ingestion budget split for U1?
Context: NFR1 says PDF ingestion under 15 s per document. The model call itself has a 60 s timeout, so the budget needs a split.
A. Pre-parse and normalize in under 5 s; model extraction in under 10 s for up to 4 candidate pages
B. Pre-parse under 6 s; model extraction up to 9 s
C. No split - the whole pipeline just must average under 15 s
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [security engineer] How are untrusted PDFs handled?
Context: Uploaded PDFs are untrusted input; pdfplumber parses them locally.
A. Never execute embedded JavaScript or launch external viewers; parse with pdfplumber only; any parser exception becomes corrupt_pdf; file stays on local disk
B. Same, plus size limits enforced before reading the bytes
C. Different (please specify)
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [architect] What is the memory footprint ceiling for U1?
Context: Runs on a developer workstation beside a local Qwen model.
A. U1's process uses under 512 MB RSS for a 50-page document
B. Under 1 GB
C. No ceiling - measure only
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [quality engineer] What observability does U1 provide?
Context: Zero telemetry is a hard rule; observability must be local.
A. Structured local logs (stderr/JSON lines: document_id, stage, duration, warnings, refusal code) at INFO; DEBUG adds per-page table counts; no external telemetry
B. Logs only on errors
C. Full tracing exporter (would violate the zero-egress rule unless local)
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q5. [architect] Is this the U1 tech stack?
Context: Contract 1 fixes the Python library shape; team practices fix test-after with pytest and Ruff/Black.
A. Python 3.11+, pdfplumber, Pydantic v2, pytest + coverage, Ruff + Black, SQLite with sqlite-vec reached through the port
B. Python 3.11+, Docling instead of pdfplumber
C. Different (please specify)
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q6. [quality engineer] What counts as a hard failure vs. a warning in U1?
Context: Reliability of the extraction result feeds the confidence flag.
A. Hard failure (raises): unreadable/encrypted PDF, zero tables or zero candidates, unknown year, invariant violation, persistence error. Warning (keeps going, confidence partial): page-cap drops, unparseable rows dropped, a status heading with no extracted set
B. Anything unexpected is a hard failure
C. Everything is a warning
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
