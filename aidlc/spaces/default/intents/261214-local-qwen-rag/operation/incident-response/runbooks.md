# Runbooks - TaxLens AI

Upstream: `reliability-design`, `security-design`, `infrastructure-specification`.

Each runbook: symptom -> check -> fix -> verify -> escalate.

## RB-1 API will not start

- **Symptom**: `make up` fails or uvicorn exits.
- **Check**: the traceback in the terminal; `python -c "import u2_api"`; port 8000 (`ss -ltnp | grep 8000`).
- **Fix**: reinstall deps (`.venv/bin/pip install -r requirements.txt`); free the port; if the DB path is unwritable, fix permissions (0700 dir).
- **Verify**: `make check` and `make up`.
- **Escalate**: L1 for OS-level issues.

## RB-2 SQLite locked or corrupt

- **Symptom**: 500 PERSISTENCE_ERROR; "database is locked"; "file is not a database".
- **Check**: no other process holds the file; `sqlite3 data/taxlens.db "PRAGMA integrity_check;"`.
- **Fix**: stop the app (the single writer); if corrupt, move the file aside and let migrations recreate it, then re-ingest documents (`Load Sample Docs` / upload).
- **Verify**: start the app and load a document.
- **Escalate**: L1 if the disk itself is failing.

## RB-3 Ollama unreachable or model missing

- **Symptom**: 503 MODEL_UNAVAILABLE; "The local model server is not reachable".
- **Check**: `curl http://localhost:11434/v1/models`; the model name in `.env` exists in the list.
- **Fix**: start Ollama; `ollama pull <LOCAL_QWEN_MODEL>` / `<LOCAL_EMBEDDING_MODEL>`; correct `.env`.
- **Verify**: a chat question answers.
- **Escalate**: L3 for provider issues.

## RB-4 Web build or tests fail

- **Symptom**: `make check` fails in the web stage.
- **Check**: the failing stage's output (prettier/eslint/tsc/vitest/build); node on PATH (`node --version`).
- **Fix**: `npm ci` in `web/`; fix the reported defect; for PATH, `export PATH="$HOME/.vscode-server/bin/c1c08d4bc39acf595a956a93846b9cd257d466af:$PATH"`.
- **Verify**: `make check`.
- **Escalate**: L2 if the tooling itself is broken.

## RB-5 Port already in use

- **Symptom**: "address already in use" for 8000 or 3000.
- **Check**: `ss -ltnp | grep -E '8000|3000'`.
- **Fix**: stop the stale process, or change the port in `.env` / the web config.
- **Verify**: `make up`.

## Incident Log

| Date | Severity | Summary | Root cause | Prevention |
|---|---|---|---|---|
| (none yet) | | | | |

## Assumptions & Open Questions

- The three design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
