# Security Design - u1-extraction-pipeline

Upstream: `security-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Authentication and Authorization

Not applicable: U1 is an in-process library with no user-facing entry point. Authorization (who may call it) is the API layer's (U2). This is stated, not omitted: no authn/authz control can live in a library.

## Input Validation Strategy (defense in depth)

| Boundary | Validation | Failure |
|---|---|---|
| PDF bytes -> parser | pdfplumber exception mapping; page count already capped by U2 | `ExtractionRefused(corrupt_pdf)` or `encrypted_pdf` when the encryption signal is present |
| Parsed tables -> extractor | Candidate classification (BR1.1), deterministic normalization (BR1.2) | Zero candidates -> `no_tables`; unparseable rows dropped with warning |
| Model reply -> entities | Pydantic JSON-schema validation, then invariants (BR1.4), then completeness (BR1.5) | One repair retry, then `ExtractionRefused(invariant_violation, rule=schema)`; invariants refuse naming the rule |
| Entities -> persistence | Entity validation before the port call (BR1.8, BR1.11) | `PersistenceError` |

## Data Protection

- No data leaves the machine: U1 imports no HTTP client; the model client is a port implemented locally by U2.
- No encryption at rest is owned by U1: persistence belongs to U2 (SQLite file on local disk). U1 handles no credentials or PII beyond the tax document it parses in memory.
- Log hygiene: logs at EVERY level (INFO, DEBUG, WARNING, and exception text) carry ids, stage names, durations, warning counts and refusal codes - never document text or dollar amounts; DEBUG adds per-page table counts only.

## Prompt-Injection Containment

Document text is data. The extraction prompt carries only normalized tables plus the JSON schema; U1 gives the model no tools; the reply is schema-validated, so injected instructions cannot change U1's behaviour beyond producing invalid output, which is refused.

## Secrets

None in U1. Model names and endpoint URL are environment configuration read by U2's client.

## Compliance Controls

- Data residency (RC-1) and zero egress (RC-2): structurally satisfied (no network capability).
- Offline gitleaks and dependency scanning run in the repo.

## NFR Coverage

| NFR | Design solution |
|---|---|
| NFR1.1 | Page-by-page parsing keeps memory bounded; benchmark test enforces under 5 s |
| NFR1.2 | One bounded model call per document, at most 4 candidate pages |
| NFR2.1 | Golden-file tests over the sample tables; normalization is U1's only arithmetic |
| NFR3.1 | pytest + coverage gate (80% line + branch) in make check |
| NFR5.1 | No network capability in U1; local ports only |
| NFR5.2 | No telemetry; local stderr logging |
| NFR5.3 | pdfplumber-only parsing with exception mapping and per-page resource bounds |
| NFR5.4 | Schema validation, invariants, one repair retry then refusal |
| NFR5.5 | Tables plus schema only, no tools, schema-validated reply |
| NFR5.6 | Log hygiene at every level |
| NFR6.1 | Structured logging with per-stage durations; warnings on ExtractionResult |
| NFR7.1 | Ruff + Black in make check |
| NFR7.2 | Full type hints, mypy-clean |

## Assumptions & Open Questions

- The four design questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
