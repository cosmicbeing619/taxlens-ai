# Code Summary - u1-extraction-pipeline

Stories: US1.1, US2.1. All 13 plan steps are complete; `make check` passes.

## Files created

Application source (workspace root):

| Path | Purpose |
|---|---|
| `u1_extraction/__init__.py` | Public Contract 1 surface (models, errors, ports, parser, extractor) |
| `u1_extraction/models.py` | `FilingStatus`, `Confidence`, `TaxDocument`, `TaxBracket`, `SlabSet`, `ExtractionResult`, `ParsedTable` |
| `u1_extraction/errors.py` | `ExtractionRefused`, `ModelUnavailable`, `PersistenceError` plus their code enums |
| `u1_extraction/ports.py` | `PersistencePort` and `ModelClientPort` Protocols with the timeout contract |
| `u1_extraction/parser.py` | Workflow W1: pdfplumber loop, Markdown conversion, candidate recognition, normalization, deduction and status detection, page cap, tax-year detection, refusal mapping, sample-asset resolution |
| `u1_extraction/extractor.py` | Workflow W2: prompt builder, model call with retry, schema validation and repair, completeness, invariants, confidence, transactional persistence |
| `u1_extraction/assets/README.md` | Documents the bundled sample PDFs BR1.9 resolves |

Project configuration: `pyproject.toml` (ruff, black, mypy strict, pytest, coverage),
`requirements.txt` (uv-compiled, pinned with hashes), `Makefile` (`make check`).

Tests:

| Path | Purpose |
|---|---|
| `tests/__init__.py` | Makes the suite a package |
| `tests/conftest.py` | Fixtures: sample Markdown tables, fake model client, in-memory persistence, page-reader and reply factories, tiny PDF |
| `tests/helpers.py` | Shared test doubles and transcribed sample content |
| `tests/test_models.py` | Model bounds, nullable `max_income`, `max > min`, error payloads |
| `tests/test_ports.py` | Protocol conformance, timeout constants, no-network/no-telemetry import scan |
| `tests/test_parser.py` | Real PDF through pdfplumber, refusals, candidates, normalization, page cap, headings, deductions, sample assets |
| `tests/test_extractor.py` | Prompt contents, invariants, completeness, repair retry, model retry, confidence, persistence errors, replacement |
| `tests/test_integration.py` | US1.1/US2.1 end-to-end flows, refusal side effects, replacement, real-PDF pipeline |

## Key implementation decisions

- **Test-after, layer by layer**: models and their tests, then ports and their
  tests, then parser and its tests, then extractor and its tests, then
  integration tests, with the exact unit-scoped command from
  `unit-test-instructions.md`.
- **Page cap 6, prioritized**: the approved plan and the answered design
  question Q3 set six candidate pages, keeping pages that carry filing-status
  headings and standard-deduction sections first. BR1.3 still says four; this
  build follows the approved plan and records the difference here.
- **Recognition by cell patterns**: a table is a slab candidate when a row
  holds a percent value plus a dollar range; header wording is not required
  (answered Q1). Deduction sections are detected separately (dollar amount
  plus filing-status name).
- **Normalization**: `$` and `,` stripped, `N%` to `N`, `over X but not over Y`
  to `X..Y`, `Not over X` to `0..X`, empty upper bound unbounded. Unparseable
  candidate rows are dropped and counted in one warning.
- **Two model schemas**: the prompt and `response_format` carry the strict
  `SlabSet` JSON schema; parsing uses lenient models so a missing field is
  BR1.5's completeness refusal (field named) while a wrong type is a schema
  error that earns one repair retry.
- **Deterministic deduction wins**: when the parser detected a deduction for
  the status, its amount and source page are persisted; a differing model value
  adds a warning instead of silently overriding the document.
- **Stable ids**: `slab_set_id` is `document:year:status`, so a re-extraction
  replaces the same key; `result_id` is `document:` plus a random suffix.
- **Provenance**: each bracket is attributed to the candidate table whose
  normalized row matches its rate and lower bound, falling back to the first
  candidate table, so BR1.8's fields are never empty.
- **No network capability**: U1 imports no HTTP client; the only outbound
  surface is the `ModelClientPort` U2 implements. A test scans the package AST
  to keep it that way.
- **StrEnum** for the contract enums (Python 3.11+) - identical string values
  to Contract 1.

## Test coverage summary

Command: `pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q`

- 69 tests pass; total coverage 92.63% line+branch (floor 80%).
- Per module: `models.py` 100%, `ports.py` 100%, `__init__.py` 100%,
  `errors.py` 94%, `parser.py` 93%, `extractor.py` 90%.
- `make check` also passes `ruff check .`, `black --check .` and
  `mypy u1_extraction` (strict).

## Tests written but not executed in this stage

None. Every test in the suite ran locally.

## Deviations from the plan

- The candidate page cap is six per the approved plan (and answered Q3), not
  BR1.3's four; priority order is filing-status and deduction pages first, then
  document order.
- `tests/helpers.py` was added beside `tests/conftest.py` so the fakes and
  sample content are importable by both conftest and the test modules.
- The bundled IRS sample PDFs are not present in this workspace. The resolver,
  the assets folder and the missing-asset refusal are implemented and tested;
  AC1.1.3's actual ingestion needs the PDFs dropped into
  `u1_extraction/assets/` and U2/U3's trigger.
- A project-local `.venv` holds the pinned dependencies so the checks can run on
  this machine (the system Python is externally managed). It is environment,
  not application source, and is not listed in `source-manifest.json`.
- `requirements.txt` was produced by `uv pip compile pyproject.toml --extra dev
  --generate-hashes`, so dev tools are pinned alongside the runtime deps.

## Issues

- BR1.3 (four pages) and the approved plan/Q3 (six pages) disagree; the plan
  was followed. A later design refresh should align BR1.3.
- AC1.1.1 (10 MB size cap and 4-document cap) and AC2.1.3 (durability across a
  restart) are U2's at the API and SQLite layers; the U1 table hands both to
  `u2-tax-rag-api`.

## Next Steps

- Build and Test on U1 (`make check`), then U2, which implements both ports and
  imports these models unchanged.
