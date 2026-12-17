# Build Instructions - TaxLens AI

## Prerequisites

- Python 3.12 with the project virtualenv at `.venv/` (pinned in `requirements.txt`).
- Node.js LTS with npm, on PATH (`web/package-lock.json` pins the frontend dependencies).
- Local Ollama serving `LOCAL_LLM_BASE_URL` (default http://localhost:11434/v1) for live runs only - builds and tests never call it.

## Dependency Installation

```bash
python -m venv .venv            # once
.venv/bin/pip install -r requirements.txt
cd web && npm ci               # once
```

## Environment Setup

- `.env` at the repo root: `LOCAL_LLM_BASE_URL`, `LOCAL_QWEN_MODEL`, `LOCAL_EMBEDDING_MODEL` (only for live runs; tests use fixtures).
- `web/.env.local`: `NEXT_PUBLIC_API_BASE=http://localhost:8000` (defaults exist in code).
- `NEXT_TELEMETRY_DISABLED=1` is set by the Makefile build targets.

## Build Commands

```bash
make check        # lint + types + both test suites with coverage + web production build
make up           # start API + web dev servers (needs Ollama running)
```

Individual targets: `make lint`, `make typecheck`, `make test-u1`, `make test-u2`, `make web-test`, `make web-build`.

## Build Verification

- `make check` exits 0 and prints: ruff/black/mypy clean, pytest U1 (69 passed, 92.63%), pytest U2 (116 passed, 90.84%), Vitest web (71 passed, 96.66% lines / 92.23% branches), and a successful `next build` (route `/` prerendered, 113 kB first load).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `env: 'node': No such file or directory` | Node is not on PATH. On this machine: `export PATH="$HOME/.vscode-server/bin/c1c08d4bc39acf595a956a93846b9cd257d466af:$PATH"` (already appended to `~/.bashrc`). |
| `ModuleNotFoundError` | Reinstall: `.venv/bin/pip install -r requirements.txt`. |
| sqlite-vec load error | The pinned `sqlite-vec` wheel must match the Python version; reinstall from `requirements.txt`. |
| Next build warns about the ESLint plugin | Advisory only; ESLint runs as its own stage and passes. |

## Assumptions & Open Questions

None.
