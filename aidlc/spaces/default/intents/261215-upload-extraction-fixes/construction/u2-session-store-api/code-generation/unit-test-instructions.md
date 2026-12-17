# Unit Test Instructions — u2-session-store-api

## Framework

- pytest with FastAPI `TestClient` over a temporary-file SQLite store (`tests_u2/conftest.py`), run from the workspace root with the project virtualenv interpreter.
- Fakes only: `FakePipeline` and `FakeModelClient` from `tests_u2/helpers.py` / `conftest.py`; the stub-transport integration tests in `tests_u2/test_integration.py` stay the pattern for client-level cases. No live Ollama, no network.
- Ordering is test-after: implement each layer, then run that layer's tests (plan Steps 2–6 name the files per layer). Targeted regressions are added where the plan's verification shows a gap.

## Commands (unit-scoped, run from the workspace root)

Store layer tests:

```
.venv/bin/pytest tests_u2/test_store.py -q
```

API/session lifecycle tests:

```
.venv/bin/pytest tests_u2/test_api.py -q
```

Copilot/retrieval epoch and empty-read tests:

```
.venv/bin/pytest tests_u2/test_copilot.py tests_u2/test_retrieval.py -q
```

Full unit suite:

```
.venv/bin/pytest tests_u2/ -q
```

Coverage floor (project-wide 80% line + branch for `u2_api`) — its own command, run last and on its own:

```
.venv/bin/pytest tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q
```

## Expected Coverage Targets

- Project floor: 80% line + branch coverage for `u2_api`, enforced by the command above. This floor is measured on the full assembled suite by Build and Test; a unit-scoped run does not judge it, and its threshold must never be lowered to make a unit run pass. If the coverage command exits non-zero only on the threshold while every selected test passes, record that with the unit's results — it is not a failed test.

## Mocking and Stubbing Guidance

- Extraction: drive uploads through `FakePipeline` results (including a refused/duplicate year case) rather than the real extractor; the real `LocalModelClient` is exercised only over the existing stub transport.
- Time-based session behaviour (10 s grace): inject or fake the clock/scheduler seam the implementation exposes; do not sleep 10 s in tests. Assert pending-wipe scheduling and cancellation by registration directly.
- Wipe strength: assert on row counts per table and, for the not-recoverable property, on raw store-file bytes containing no marker text from a wiped document.

## Test Data Management

- Each test gets its own temporary store file from the existing fixtures; seed multi-year state through the public store/upload helpers, not hand-written SQL, except the raw-bytes wipe assertion which reads the file after closing the store.
- No test depends on `u1_extraction/assets/`, a running server, or a live model.
