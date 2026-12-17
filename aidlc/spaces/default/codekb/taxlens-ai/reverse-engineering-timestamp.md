# Reverse Engineering Timestamp

## Run Record

- Date: 2026-12-15
- Commit: not a git repository
- Repo: `taxlens-ai` (workspace root `/home/kumar/taxlens-ai`)
- Intent: `261215-upload-extraction-fixes` (space `default`, scope `bugfix`)
- Scope of this run: full rescan of `./`, depth Minimal
- Agent: aidlc-developer-agent (single pipeline link; collaborators off)
- Method: read-only static scan. No tests, builds, servers or programs were run;
  no linter, type checker or coverage tool was executed.
- Snapshot paths: `["./"]`

## What This Run Covered

- **Deep**: the entire hand-written source surface - `u1_extraction/`,
  `u2_api/`, `tests/`, `tests_u2/`, `web/src/`, the `web` configuration files,
  the OpenAPI snapshot, and the root build and documentation files. See
  `inception/reverse-engineering/developer-scan.md` for the file-by-file list.
- **Shallow**: web test bodies other than the accessibility suite,
  `mockup.html` (head and CSS tokens only), the bundled PDF binaries (presence
  and size only), `requirements.txt` (direct pins only).
- **Not opened**: dependency folders, build output, tool caches, coverage
  output, runtime SQLite files, and AI-DLC's own install and record.

## Artifacts Produced

1. `business-overview.md`
2. `architecture.md`
3. `code-structure.md`
4. `api-documentation.md`
5. `component-inventory.md`
6. `technology-stack.md`
7. `dependencies.md`
8. `code-quality-assessment.md`
9. `reverse-engineering-timestamp.md` (this file)

## Known Limits of This Run

- The repository is not a git repository, so there is no commit, diff baseline
  or blame to record, and the fingerprint below is not computable.
- The bundled sample PDFs were not parsed, so their page counts, table geometry
  and the page on which each revenue procedure prints its standard-deduction
  table are unverified by this scan.
- No gate was executed, so all statements about lint, type and coverage status
  are derived from configuration and source rather than from a run.

## Scope of Analysis

```yaml
scope_version: 1
kind: full
intent: upload-extraction-fixes
fingerprint: unknown
analyzed:
  paths:
    - ./
  components:
    - U1 PDF Pre-Parser (u1_extraction.parser)
    - U1 Slab Extractor (u1_extraction.extractor)
    - U1 Shared Domain Models (u1_extraction.models)
    - U1 Typed Errors (u1_extraction.errors)
    - U1 Ports (u1_extraction.ports)
    - U1 Bundled Sample Assets (u1_extraction/assets)
    - U2 API Application (u2_api.main)
    - U2 Configuration (u2_api.config)
    - U2 Local Model Client (u2_api.model_client)
    - U2 Deterministic Tax Engine (u2_api.engine)
    - U2 Hybrid Retriever (u2_api.retrieval)
    - U2 Grounded Copilot (u2_api.copilot)
    - U2 SQLite Store (u2_api.store)
    - U2 API Models and DTOs (u2_api.models)
    - U2 API Error Vocabulary (u2_api.errors)
    - U3 Workspace Shell (web/src/components/workspace-shell.tsx)
    - U3 Presentation Components (web/src/components)
    - U3 UI Primitives (web/src/components/ui)
    - U3 API Client (web/src/lib/api.ts)
    - U3 Generated API Types (web/src/lib/api-types.ts)
    - U3 Formatting Labels and Constants (web/src/lib)
    - U3 React Hooks (web/src/hooks)
    - U1 Test Suite (tests)
    - U2 Test Suite (tests_u2)
    - U3 Test Harness (web/src/test)
    - Build and Quality Toolchain (Makefile pyproject.toml web configs)
    - Design and Vision Documents (vision.md mockup.html)
shallow:
  paths:
    - mockup.html
    - requirements.txt
    - u1_extraction/assets
    - web/src/lib/api.test.ts
    - web/src/lib/format.test.ts
    - web/src/test/shell.test.tsx
    - web/src/test/copilot.test.tsx
    - web/src/test/simulator.test.tsx
    - web/src/test/slab-table.test.tsx
    - web/src/test/integration.test.tsx
```
