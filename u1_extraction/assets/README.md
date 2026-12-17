# Bundled sample documents

BR1.9: the IRS sample documents ship with U1 and are ingested through the
same parse-and-extract pipeline as an upload. The API resolves the path
through `u1_extraction.parser.resolve_sample_asset` and the UI offers the
one-click trigger.

Expected files:

| Key | File |
|---|---|
| `2024-40` | `rev-proc-2024-40.pdf` |
| `2025-32` | `rev-proc-2025-32.pdf` |

The PDFs are public IRS revenue procedures. A missing file is a
`corrupt_pdf` refusal whose message names the expected path - never a crash.
