# Technology Stack - TaxLens AI

Versions are recorded twice where the project declares a range and a lockfile
pins a resolution: **declared** comes from `pyproject.toml` or
`web/package.json`, **resolved** from `requirements.txt` or
`web/package-lock.json`.

## Languages and Runtimes

| Layer | Language | Version constraint | Source |
|---|---|---|---|
| Extraction library (U1) | Python | `>=3.11` (`requires-python`) | `pyproject.toml` |
| API service (U2) | Python | `>=3.11`; mypy targets `3.11`; ruff targets `py311` | `pyproject.toml` |
| Web workspace (U3) | TypeScript | `5.9.3`; `target: ES2022`, `lib: [dom, dom.iterable, esnext]`, `strict: true` | `web/tsconfig.json`, `web/package.json` |
| Web markup/style | TSX + CSS | React 19 JSX, Tailwind 3 utilities plus `globals.css` | `web/src` |
| Build orchestration | GNU Make | any | `Makefile` |
| Data | SQL | SQLite with FTS5 and sqlite-vec | `u2_api/store.py` |

The project-local virtualenv is `.venv/` (gitignored); the Makefile defaults
every Python tool to `.venv/bin/*` and allows overriding with
`PYTHON=`, `RUFF=`, `BLACK=`, `MYPY=`, `PYTEST=`. The environment present on
this machine is Python 3.12 (`.venv/lib/python3.12/`), one minor version above
the declared floor of 3.11.

## Backend Framework

| Technology | Declared | Resolved | Role |
|---|---|---|---|
| FastAPI | `>=0.115,<1` | 0.168.1 | HTTP surface, dependency-free route functions, exception handlers |
| Starlette | transitive | 1.10.0 | ASGI foundation, `TestClient`, `HTTPException` |
| Uvicorn | `>=0.30,<1` | 0.57.0 | ASGI server (`--factory --host 127.0.0.1 --port 8000`) |
| Pydantic | `>=2.7,<3` | 2.14.4 | Contract 1 and Contract 2 models, validation, JSON schema |
| python-multipart | `>=0.0.9,<1` | 0.0.34 | `multipart/form-data` parsing for `POST /documents` |
| AnyIO | transitive | 4.16.0 | async primitives under FastAPI/httpx |
| opentelemetry-api | transitive (via FastAPI) | 1.46.1 | Present in the lockfile but never imported or initialised; no module in the tree references `opentelemetry` |

## Document Processing

| Technology | Declared | Resolved | Role |
|---|---|---|---|
| pdfplumber | `>=0.11,<1` | 0.11.11 | Page text and table extraction; text-alignment fallback |
| pdfminer.six | transitive | 20260107 | pdfplumber's parsing engine; `PDFPasswordIncorrect` maps to `encrypted_pdf` |

## Model and Retrieval

| Technology | Declared | Resolved | Role |
|---|---|---|---|
| httpx | `>=0.27,<1` | 0.29.0 | The only outbound HTTP client; `POST /chat/completions`, `POST /embeddings` |
| sqlite-vec | `>=0.1,<1` | 0.1.9 | `vec0` virtual table, cosine distance, float32 serialisation |
| SQLite (stdlib `sqlite3`) | bundled with Python | - | One WAL database; FTS5 `bm25()` ranking |
| Ollama (external, not bundled) | - | - | Serves `LOCAL_QWEN_MODEL` and `LOCAL_EMBEDDING_MODEL` over an OpenAI-compatible API |
| Qwen chat model | default `qwen2.5:7b-instruct` | - | Slab extraction and copilot generation |
| nomic-embed-text | default `nomic-embed-text` | - | 768-dimension embeddings for chunks and questions |

Ollama, the chat model and the embedding model are **prerequisites, not
dependencies**: nothing installs or downloads them, and the app reports
`MODEL_UNAVAILABLE` ("Start Ollama and retry.") when they are absent.

## Python Toolchain

| Tool | Declared | Resolved | Configuration |
|---|---|---|---|
| ruff | `>=0.6,<1` | 0.17.7 | `line-length = 100`, `target-version = "py311"`, `select = ["E","F","I","B","UP","SIM"]`, per-file `B011` ignore for both test packages, excludes `.venv`, `web/node_modules`, `web/.next`, `web/coverage` |
| black | `>=24,<26` | 25.12.0 | `line-length = 100`, `target-version = ["py311"]` |
| mypy | `>=1.10,<2` | 1.20.2 | `strict = true`, `warn_unreachable`, `show_error_codes`, files `u1_extraction` + `u2_api`, `ignore_missing_imports` for `pdfplumber`/`pdfminer`/`sqlite_vec` |
| pytest | `>=8,<10` | 9.2.0 | `testpaths = ["tests","tests_u2"]`, `addopts = "-q"`, `filterwarnings = ["error", <one Starlette deprecation ignore>]`, markers `eval` and `benchmark` |
| pytest-cov | `>=5,<8` | 7.1.0 | branch coverage, `fail_under = 80`, sources `u1_extraction` + `u2_api` |
| uv | not declared as a dependency | - | Used once to compile `requirements.txt` with `--generate-hashes` (recorded in the file header) |

## Frontend Framework

| Technology | Version | Role |
|---|---|---|
| Next.js | 15.5.29 | App Router; `web/src/app/layout.tsx` + `page.tsx`; security headers via `next.config.mjs` |
| React | 19.1.10 | Function components, `memo`, hooks |
| React DOM | 19.1.10 | Renderer |
| TypeScript | 5.9.3 | `strict: true`, `noImplicitOverride`, `isolatedModules`, `noEmit`, `@/*` -> `./src/*` |
| Tailwind CSS | 3.4.19 | Utility styling; custom palette `canvas`, `card`, `line`, `ink`, `muted`, `brand`, `positive`; Inter and JetBrains Mono |
| PostCSS | 8.5.35 | Tailwind + autoprefixer pipeline |
| Autoprefixer | 10.7.1 | Vendor prefixing |

No UI kit is installed: `vision.md` names `shadcn/ui` and Lucide icons, but the
tree ships five hand-written primitives under `web/src/components/ui/` and no
icon library, so the mockup's look is reproduced with Tailwind utilities and
`globals.css` classes instead.

## Frontend Toolchain

| Tool | Version | Configuration |
|---|---|---|
| ESLint | 8.57.1 | `web/.eslintrc.json`: `eslint:recommended`, `plugin:@typescript-eslint/recommended`, `plugin:react-hooks/recommended`, `plugin:jsx-a11y/recommended`; `no-explicit-any: error`; `no-restricted-syntax` bans `dangerouslySetInnerHTML`; ignores `node_modules/`, `.next/`, `coverage/`, `next-env.d.ts`, `src/lib/api-types.ts` |
| @typescript-eslint parser/plugin | 7.18.0 | parser + rules |
| eslint-plugin-react-hooks | 4.6.2 | hook rules |
| eslint-plugin-jsx-a11y | 6.10.2 | accessibility rules (the ruleset the upload dropzone currently trips) |
| Prettier | 3.10.3 | `semi: true`, `singleQuote: false`, `trailingComma: "all"`, `printWidth: 100`, `tabWidth: 2`; ignores generated types, the OpenAPI snapshot and `package-lock.json` |
| Vitest | 2.1.9 | jsdom, globals, `restoreMocks`, setup `src/test/setup.ts`, `css: false` |
| @vitest/coverage-v8 | 2.1.9 | v8 provider, `text` + `json-summary`; thresholds lines/branches/functions/statements all 80; excludes `src/app/**`, generated types and the test harness |
| jsdom | 25.0.1 | DOM environment |
| @testing-library/react | 16.3.3 | `render`, queries, `fireEvent` |
| @testing-library/user-event | 14.6.15 | Keyboard and pointer interaction |
| @testing-library/jest-dom | 6.10.0 | DOM matchers |
| axe-core | 4.14.1 | Accessibility assertions (serious/critical must be zero) |
| openapi-typescript | 7.13.0 | Generates `web/src/lib/api-types.ts` from `web/openapi/taxlens-api.json` |
| @types/node / @types/react / @types/react-dom | 22.20.8 / 19.3.4 / 19.3.0 | Type packages |
| @vitejs/plugin-react | 4.7.0 | JSX transform for Vitest |

## Configuration and Environment

| Variable | Default | Consumer | Effect |
|---|---|---|---|
| `LOCAL_LLM_BASE_URL` | `http://localhost:11434/v1` | `u2_api/config.py` | Must resolve to loopback or startup fails |
| `LOCAL_QWEN_MODEL` | `qwen2.5:7b-instruct` | `LocalModelClient` | Chat model tag |
| `LOCAL_EMBEDDING_MODEL` | `nomic-embed-text` | `LocalModelClient` | Embedding model tag |
| `LOCAL_EMBEDDING_DIMENSIONS` | `768` | `Settings`, `Store` | sqlite-vec vector width; validated positive |
| `LOCAL_LLM_MAX_TOKENS` | `8192` | `Settings` -> `LocalModelClient.chat` | The `max_tokens` output cap; validated positive |
| `TAXLENS_DB_PATH` | `taxlens.db` | `Settings` -> `Store` | SQLite file location |
| `NEXT_PUBLIC_API_BASE` | `http://localhost:8000` | `web/src/lib/api.ts`, `web/next.config.mjs` | Client base URL and the CSP `connect-src` entry |
| `NODE_ENV` | - | `next.config.mjs` | Adds `'unsafe-eval'` to `script-src` in development only |

`.env` at the repository root holds the four `LOCAL_LLM_*` values; the Makefile
`include`s and `export`s it so recipes see the variables, and the application
itself reads the **process environment**, never the file.

## Ports and External Services

| Service | Default endpoint | Direction | Required |
|---|---|---|---|
| Ollama OpenAI-compatible API | `http://localhost:11434/v1` | outbound | yes, for extraction and chat |
| FastAPI service | `http://127.0.0.1:8000` | inbound | yes |
| Next.js dev/prod server | `http://localhost:3000` | inbound | yes for the UI |
| Anything else | - | - | no outbound target exists in the tree |

## Browser and Platform Requirements

- Desktop browser; the layout is a two-pane split (`left` / `right` with
  `aria-label` regions) built for a desktop viewport, with `viewportFit: cover`
  and a responsive-capable viewport meta tag.
- No polyfills, no service worker, no offline cache.
- CSP on every route: `default-src 'self'`; `connect-src 'self' <apiBase>`;
  `frame-ancestors 'none'`; plus `X-Content-Type-Options: nosniff` and
  `Referrer-Policy: no-referrer`.

## Deliberate Absences

Recorded because their absence is a design decision, not an oversight:

- No cloud SDK, no AWS/other provider client, and no telemetry or analytics
  library is imported, initialised or called anywhere in the tree. FastAPI does
  pull `opentelemetry-api` transitively into the lockfile, but no project module
  references it, and `tests/test_ports.py` guards U1 against network and
  telemetry imports from its AST.
- No container definition (`Dockerfile`, `docker-compose.yml`) and no IaC
  (`cdk.json`, `template.yaml`, `serverless.yml`).
- No CI configuration of any kind (`.github/workflows/`, `.gitlab-ci.yml`,
  `Jenkinsfile`).
- No authentication library, no ORM, no migration framework (the schema is
  created idempotently by `Store.migrate()`).
- No `README.md` at the root and no `docs/` directory.
