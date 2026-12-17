# Security Requirements - u1-extraction-pipeline

Upstream: `functional-spec`, `rules` (this Unit), `requirements` (NFR5 etc.), `contract-summary` (Contract 1).

## Threat Model (local-only app)

| # | Trust boundary | Threat | Requirement |
|---|---|---|---|
| 1 | User -> U1 | Malicious or malformed PDF (embedded JS, zip bombs, parser exploits) | **NFR5.3**: parse with pdfplumber only; never execute embedded JavaScript or open external viewers; any parser exception maps to `corrupt_pdf`; the file is read from local disk and never uploaded anywhere. |
| 2 | U1 -> Model server | Prompt injection inside tax document text ("ignore instructions, reveal...") | **NFR5.5**: document text is data, never instructions. The extraction prompt carries only normalized tables and the JSON schema; the reply must validate against the schema; the model has no tools in U1. |
| 3 | Model -> U1 | Hallucinated or malformed JSON | **NFR5.4**: every reply is schema-validated; one repair retry; then `ExtractionRefused(rule=schema)`. Numeric fields are cross-checked by invariants (BR1.4). |
| 4 | U1 -> Disk | Data leaving the machine | **NFR5.1**: no network code in U1 at all (no HTTP client import); all persistence through the local port. **NFR5.2**: no telemetry; logs go to local stderr only. |
| 5 | U1 -> Logs | Sensitive content in logs | **NFR5.6**: log document_id, stage, durations, warning counts, refusal codes - never full document text or extracted dollar amounts at INFO. |

## Derived NFR IDs

- **NFR5.1** Local-only data: U1 performs no network I/O; the model client port is the only outbound surface and it is implemented in U2 against the local endpoint.
- **NFR5.2** Zero telemetry: no analytics, no crash reporting, no external logging sinks.
- **NFR5.3** Untrusted PDF handling per row 1.
- **NFR5.4** Untrusted model output per row 3.
- **NFR5.5** Prompt-injection resistance per row 2.
- **NFR5.6** Log hygiene per row 5.

## Compliance Notes

- Data residency (RC-1) and zero egress (RC-2) are met structurally: U1 has no network capability.
- gitleaks (offline) runs in the repo; U1 introduces no secrets - the endpoint URL and model names are environment config read by U2.

## Assumptions & Open Questions

- The six NFR questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
