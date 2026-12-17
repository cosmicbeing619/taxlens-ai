# Build Instructions — TaxLens AI (261215-upload-extraction-fixes)

## Prerequisites

- Python virtualenv at `.venv/` with `requirements.txt` installed (`make install`).
- Web workspace dependencies installed in `web/node_modules/` (`make web-install`).
- Local Ollama server on loopback only for the live-model check (Step 9 evidence); unit suites run entirely on fakes and need no server.
- No git repository in this workspace; there is no CI pipeline (the plan runs none), so the local `make` gates below are the ship criteria.

## Environment

Configuration comes from the environment / `.env` at the workspace root (loaded by the app, never committed values beyond the shipped defaults):

- `LOCAL_LLM_BASE_URL` (default `http://localhost:11434/v1`, loopback enforced)
- `LOCAL_QWEN_MODEL` (default `qwen2.5:7b-instruct`)
- `LOCAL_EMBEDDING_MODEL` (default `nomic-embed-text`)
- `LOCAL_LLM_MAX_TOKENS` (default `8192`)
- `LOCAL_LLM_CHAT_TIMEOUT_SECONDS` (default `180`)
- `TAXLENS_DB_PATH` (default `taxlens.db` in the workspace root)

## Build Commands

From the workspace root:

```
.venv/bin/python -m compileall -q u1_extraction u2_api
make web-build
```

`make web-build` runs the Next.js production build (`next build`) in `web/`.

## Verification Commands

Assembled quality gates (the same commands `make check` runs):

```
.venv/bin/ruff check .
.venv/bin/black --check .
.venv/bin/mypy u1_extraction u2_api
make check-web
```

Per-unit test commands are recorded in each unit's `unit-test-instructions.md` under `construction/<unit>/code-generation/` and are executed exactly as written there (deduplicated) in Build and Test Step 9. Project coverage floors (80% line + branch) are checked by the coverage commands in those files on the assembled suites.

## Troubleshooting

- `test_bundled_sample_pdfs_are_present` no longer exists (removed with the sample path); if a stale `.pyc` references it, clear `tests/__pycache__`.
- Web commands fail with missing binaries: run `make web-install` first; all tools are invoked as `./node_modules/.bin/<tool>` from `web/`.
- Live-model check unreachable: confirm Ollama is listening on loopback (`curl http://localhost:11434/api/tags`) and that `LOCAL_QWEN_MODEL` names a pulled instruction model; the app refuses non-loopback endpoints by design.
- Port already in use when starting the app (`make up`): ports 8000 (API) and 3000 (web dev) must be free.
