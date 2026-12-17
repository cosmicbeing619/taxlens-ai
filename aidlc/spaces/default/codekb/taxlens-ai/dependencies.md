# Dependencies - TaxLens AI

Three dependency layers: **external third-party packages**, **internal
cross-package dependencies**, and **external services**. The lockfiles are the
authority: `requirements.txt` (uv-compiled with hashes, 42 distributions) and
`web/package-lock.json`.

## External Python Dependencies

### Runtime (declared in `pyproject.toml` `[project.dependencies]`)

| Package | Declared | Resolved | Needed for | Failure mode if absent |
|---|---|---|---|---|
| `pydantic` | `>=2.7,<3` | 2.14.4 | Every model, validation, JSON schema | Import error at startup |
| `pdfplumber` | `>=0.11,<1` | 0.11.11 | Page text and table extraction | Import error at startup |
| `fastapi` | `>=0.115,<1` | 0.168.1 | HTTP surface | Import error at startup |
| `uvicorn` | `>=0.30,<1` | 0.57.0 | ASGI server | `make serve` fails |
| `httpx` | `>=0.27,<1` | 0.29.0 | Local model client | Import error at startup |
| `sqlite-vec` | `>=0.1,<1` | 0.1.9 | Vector index | `Store` raises `PersistenceError("sqlite-vec is not installed...")` |
| `python-multipart` | `>=0.0.9,<1` | 0.0.34 | Multipart upload parsing | `POST /documents` with a file fails |

### Development (declared in `[project.optional-dependencies].dev`)

| Package | Declared | Resolved |
|---|---|---|
| `black` | `>=24,<26` | 25.12.0 |
| `mypy` | `>=1.10,<2` | 1.20.2 |
| `pytest` | `>=8,<10` | 9.2.0 |
| `pytest-cov` | `>=5,<8` | 7.1.0 |
| `ruff` | `>=0.6,<1` | 0.17.7 |

### Transitive (resolved, notable)

| Package | Resolved | Pulled in by | Note |
|---|---|---|---|
| `starlette` | 1.10.0 | fastapi | The suite needs a `filterwarnings` carve-out for its `httpx` deprecation warning, which is recorded inline in `pyproject.toml` |
| `anyio` | 4.16.0 | fastapi, httpx, starlette | async primitives |
| `pydantic-core` | 2.50.5 | pydantic | Rust validation core |
| `annotated-doc` | 0.0.7 | fastapi | docstring annotation support |
| `annotated-types`, `typing-extensions`, `typing-inspection` | 0.8.0 / 4.16.0 / 0.4.5 | pydantic, fastapi (typing-extensions also via mypy, starlette, opentelemetry-api) | typing support |
| `opentelemetry-api` | 1.46.1 | **fastapi** | Instrumentation hooks FastAPI declares but this project never imports or initialises - the tree contains no `opentelemetry` import |
| `pdfminer-six` | 20260107 | pdfplumber | Provides `PDFPasswordIncorrect`, which maps to `encrypted_pdf` |
| `pypdfium2` | 5.15.2 | pdfplumber | PDF rendering backend |
| `pillow` | 13.0.0 | pdfplumber | Image backend behind pdfplumber's rendering path; no project module imports `PIL` |
| `cryptography` | 51.0.1 | pdfminer-six | Encrypted-PDF detection |
| `cffi` | 2.1.1 | cryptography | C bindings for `cryptography` |
| `pycparser` | 3.12 | cffi | C parser for `cffi` |
| `charset-normalizer` | 3.5.3 | pdfminer-six | text decoding |
| `httpx` chain: `httpcore` 1.0.9, `h11` 0.16.0, `certifi` 2026.11.20, `idna` 3.22 | as shown | httpx | transport (`sniffio` is no longer in the lockfile) |
| `click` 8.5.1 | - | black, uvicorn | CLI |
| `coverage` 7.18.0, `iniconfig` 2.3.1, `pluggy` 1.7.0, `packaging` 26.4, `pygments` 2.21.0 | as shown | pytest, pytest-cov | test runner |
| `pathspec` 1.1.1, `platformdirs` 4.15.1, `mypy-extensions` 1.2.0, `librt` 0.17.0, `pytokens` 0.4.1 | as shown | black, mypy, ruff (`librt` via mypy, `pytokens` via black) | tooling |

`requirements.txt` is generated with `uv pip compile pyproject.toml --extra dev
--generate-hashes`, so every distribution carries `--hash=sha256:` entries and
the `# via` comment naming its parent. 42 distributions are pinned in total.

### Python packages declared but deliberately not imported

- `uvicorn` is used only through `make serve`; no module imports it.
- `mypy`, `black`, `ruff`, `pytest`, `pytest-cov` are toolchain only.

## External Web Dependencies

### Runtime (`web/package.json` `dependencies`)

| Package | Version | Needed for |
|---|---|---|
| `next` | 15.5.29 | App Router, dev/build/start, security headers |
| `react` | 19.1.10 | Components |
| `react-dom` | 19.1.10 | Renderer |

That is the entire runtime dependency set: no UI kit, no icon library, no state
manager, no data-fetching library, no date library, no form library.

### Development (`web/package.json` `devDependencies`)

| Package | Version | Needed for |
|---|---|---|
| `typescript` | 5.9.3 | Type checking |
| `tailwindcss` | 3.4.19 | Styling |
| `postcss` | 8.5.35 | CSS pipeline |
| `autoprefixer` | 10.7.1 | Prefixing |
| `eslint` | 8.57.1 | Linting |
| `@typescript-eslint/parser` | 7.18.0 | TS parsing for eslint |
| `@typescript-eslint/eslint-plugin` | 7.18.0 | TS rules |
| `eslint-plugin-react-hooks` | 4.6.2 | Hook rules |
| `eslint-plugin-jsx-a11y` | 6.10.2 | Accessibility rules |
| `prettier` | 3.10.3 | Formatting |
| `vitest` | 2.1.9 | Test runner |
| `@vitest/coverage-v8` | 2.1.9 | Coverage |
| `jsdom` | 25.0.1 | DOM environment |
| `@testing-library/react` | 16.3.3 | Rendering |
| `@testing-library/user-event` | 14.6.15 | Interaction |
| `@testing-library/jest-dom` | 6.10.0 | DOM matchers |
| `axe-core` | 4.14.1 | Accessibility assertions |
| `@vitejs/plugin-react` | 4.7.0 | JSX transform |
| `openapi-typescript` | 7.13.0 | Type generation |
| `@types/node` | 22.20.8 | Node types |
| `@types/react` | 19.3.4 | React types |
| `@types/react-dom` | 19.3.0 | React DOM types |

All versions are exact pins (no `^` or `~`), and `package-lock.json` is
committed. `web/node_modules/` is gitignored and was not opened by this scan.

## Internal Cross-Package Dependencies

### `u2_api` -> `u1_extraction`

| Consumer | Imported from U1 | Symbols |
|---|---|---|
| `u2_api/main.py` | `u1_extraction.errors` | `ExtractionRefused`, `ModelUnavailable`, `ModelUnavailableReason`, `PersistenceError` |
| | `u1_extraction.models` | `Confidence`, `FilingStatus`, `SlabSet` |
| | `u1_extraction.parser` | `SAMPLE_DOCUMENTS`, `PdfPreParser`, `resolve_sample_asset` |
| | `u1_extraction.ports` | `ModelClientPort` |
| | `u1_extraction.extractor` | `SlabExtractor` - **imported inside `U1ExtractionPipeline.extract`**, not at module scope |
| `u2_api/models.py` | `u1_extraction.models` | `MAX_TAX_YEAR`, `MIN_TAX_YEAR`, `Confidence`, `FilingStatus`, `SlabSet` |
| `u2_api/engine.py` | `u1_extraction.models` | `FilingStatus`, `SlabSet`, `TaxBracket` |
| `u2_api/store.py` | `u1_extraction.errors` | `PersistenceError` |
| | `u1_extraction.models` | `FilingStatus`, `SlabSet`, `TaxBracket`, `TaxDocument` |
| `u2_api/model_client.py` | `u1_extraction.errors` | `ModelUnavailable`, `ModelUnavailableReason` |
| | `u1_extraction.ports` | `CHAT_TIMEOUT_SECONDS`, `EMBED_TIMEOUT_SECONDS` |
| `u2_api/retrieval.py` | `u1_extraction.ports` | `ModelClientPort` |
| `u2_api/copilot.py` | `u1_extraction.models` | `FilingStatus` |
| | `u1_extraction.ports` | `ModelClientPort` |

Every one of these is an import of Contract 1. U1 never imports U2, and no
module reaches into another's private names.

### `u1_extraction` internal

```
__init__  -> errors, extractor, models, parser, ports
extractor -> errors, models, parser (ParseResult), ports
parser    -> errors, models
ports     -> models
models    -> (pydantic only)
errors    -> (stdlib only)
```

`parser` does not import `extractor` and `extractor` does not import
`__init__`, so there is no cycle.

### `u2_api` internal

```
main        -> config, copilot, engine, errors, model_client, models, retrieval, store
copilot     -> engine, models, retrieval, store
retrieval   -> models, store
store       -> models
engine      -> models
models      -> errors
config      -> (stdlib only)
errors      -> (stdlib only)
```

`engine` imports neither `httpx` nor `sqlite3`; `tests_u2/test_engine.py` parses
the module's AST and asserts exactly that, which is what keeps the tax math
independently testable and fast.

### `web` internal

```
app/page.tsx        -> components/workspace-shell
app/layout.tsx      -> app/globals.css
workspace-shell     -> lib/api, lib/labels, hooks/*, components/*, components/ui/badge, components/citation-pill (type)
hooks/*             -> lib/api
lib/api             -> lib/api-types (type-only import)
components/*        -> lib/*, hooks/use-chat (type), components/ui/*
lib/labels          -> lib/api (type only)
```

`lib/api-types.ts` is reached only through `import type`, so the generated file
adds no runtime edge. There is no cycle: `lib` -> nothing internal,
`hooks` -> `lib`, `components` -> `hooks`/`lib`, `app` -> `components`.

### Test packages

| Package | Depends on |
|---|---|
| `tests` | `u1_extraction` (models, errors, parser, extractor, ports) |
| `tests_u2` | `u1_extraction` (models, errors, ports), `u2_api` (config, main, models, retrieval, store, engine, copilot) |
| `web` tests | `web/src` only, through a `fetch` fake in `src/test/setup.ts` |

## External Services (not installable dependencies)

| Service | Default endpoint | Direction | Required for |
|---|---|---|---|
| Ollama OpenAI-compatible API | `http://localhost:11434/v1` | outbound, loopback-only | slab extraction, embeddings, copilot answers |
| Qwen chat model tag | `qwen2.5:7b-instruct` (override `LOCAL_QWEN_MODEL`) | via Ollama | extraction and chat |
| Embedding model tag | `nomic-embed-text`, 768 dims (override `LOCAL_EMBEDDING_MODEL` / `LOCAL_EMBEDDING_DIMENSIONS`) | via Ollama | chunk and question vectors |

A missing model tag maps to `ModelUnavailableReason.MISSING_MODEL` (the client
treats HTTP 404 as "pull the model and retry"), which the API renders as
`503 MODEL_UNAVAILABLE`.

## Dependency Health and Risks

- **Hash-pinned Python lockfile.** `requirements.txt` carries per-distribution
  SHA-256 hashes, so a tampered or substituted wheel fails installation. The
  trade-off is that adding a dependency requires regenerating the file with uv.
- **Exact-pinned web dependencies.** Every `web/package.json` entry is an exact
  version and `package-lock.json` is committed; upgrades are explicit, and no
  range can drift on install.
- **Very small web surface.** Three runtime packages. The whole UI is
  hand-written, so the supply-chain exposure of the frontend is minimal, at the
  cost of owning the primitives.
- **`starlette` 1.10.0 versus the installed `httpx`.** The test configuration
  must suppress Starlette's "Using `httpx` with `starlette.testclient` is
  deprecated" warning because warnings are errors; this is a live sign that the
  resolved pins are not perfectly aligned.
- **`sqlite-vec` is a load-bearing C extension.** If the extension fails to
  load, the store refuses to construct (`PersistenceError`), so vector search
  has no fallback path - FTS5 alone would still work but the app does not offer
  a degraded mode.
- **pdfplumber -> pdfminer.six -> cryptography -> cffi -> pycparser** plus
  pdfplumber -> pypdfium2/pillow is the deepest transitive chain in the tree,
  and it is the chain the extraction quality depends on.
- **`opentelemetry-api` arrives transitively through FastAPI and is never
  used.** No module in `u1_extraction` or `u2_api` imports `opentelemetry`, so
  the package adds install weight but no instrumentation; if a future change
  ever initialises it, that would violate the project's no-telemetry rule.
  `tests/test_ports.py::test_library_makes_no_network_or_telemetry_imports`
  guards the U1 half of that rule by walking the package's AST and rejecting
  `aiohttp`, `http`, `httpx`, `requests`, `sentry_sdk`, `socket`, `urllib` and
  `urllib3` imports. U2 has no equivalent AST guard, only the loopback
  validation at startup.
- **No version-conflict risk between the toolchains.** Python and Node share no
  package; the only cross-language coupling is the OpenAPI snapshot, which is a
  data file, not a dependency.
- **No dependency auditing runs anywhere.** `team.md` names gitleaks and offline
  dependency scanning as the security checks, but no configuration for either
  exists in the tree and there is no CI to run them.
