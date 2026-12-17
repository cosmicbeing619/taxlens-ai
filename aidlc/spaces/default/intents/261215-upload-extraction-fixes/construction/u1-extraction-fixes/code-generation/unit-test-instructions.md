# Unit Test Instructions — u1-extraction-fixes

## Framework

- pytest (project `pyproject.toml` configuration), run from the workspace root with the project virtualenv interpreter.
- Fakes only: `FakeModelClient` and the in-memory `MemoryPersistence` from `tests/conftest.py` / `tests/helpers.py`; transcribed `PageContent` grids via `page_reader_for`. No live model, no network, no real PDFs in unit tests.
- The existing suite already contains the targeted regressions for this unit (modelled on the defect signatures: empty/length replies, split tables, deduction context, page-year preference, bound filling). Steps in the plan run those tests after verifying each layer; add a test only where verification shows a gap.

## Commands (unit-scoped, run from the workspace root)

Targeted unit tests for this unit:

```
.venv/bin/pytest tests/test_parser.py tests/test_extractor.py -q
```

Integration tests for this unit (parse-then-extract with fakes):

```
.venv/bin/pytest tests/test_integration.py -q
```

Coverage floor (project-wide 80% line + branch for `u1_extraction`) — its own command, run last and on its own:

```
.venv/bin/pytest tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q
```

## Expected Coverage Targets

- Project floor: 80% line + branch coverage for `u1_extraction`, enforced by the command above. This floor is measured on the full assembled suite by Build and Test; a unit-scoped run does not judge it, and its threshold must never be lowered to make a unit run pass. If the coverage command exits non-zero only on the threshold while every selected test passes, record that with the unit's results — it is not a failed test.

## Mocking and Stubbing Guidance

- Model replies: queue dicts shaped like the OpenAI-compatible reply through `FakeModelClient` (`model_reply` helper), including empty-content and `finish_reason: length` variants for FR1.3.
- Persistence: assert through `MemoryPersistence` documents/slab sets; do not introduce a real store in U1 tests.
- PDFs: feed `PageContent` grids through `page_reader_for`, including multi-page grids whose rate table splits across pages and whose deduction section belongs to a different year than the document's.

## Test Data Management

- Transcribed IRS table grids live in `tests/helpers.py`; reuse them rather than adding new fixtures. New cases extend those grids per the plan steps that name them.
- No test in this unit depends on `u1_extraction/assets/` contents, network access, or a running Ollama server.
