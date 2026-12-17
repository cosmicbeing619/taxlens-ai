# TaxLens AI - U1 extraction pipeline, U2 tax/RAG API and U3 web workspace
# The virtualenv is project-local; override the tools for another environment.
# The web workspace's toolchain lives in web/node_modules (run `make web-install` once).

PYTHON ?= .venv/bin/python
RUFF ?= .venv/bin/ruff
BLACK ?= .venv/bin/black
MYPY ?= .venv/bin/mypy
PYTEST ?= .venv/bin/pytest

# Export .env (LOCAL_LLM_BASE_URL, LOCAL_QWEN_MODEL, LOCAL_EMBEDDING_MODEL, ...)
# to every recipe; the app reads the process environment, not the file.
ifneq (,$(wildcard .env))
include .env
export
endif

.PHONY: install samples check lint format typecheck test test-u1 test-u2 serve \
	web-install check-web web-test web-build dev up

install:
	uv pip install --python $(PYTHON) -r requirements.txt
	$(PYTHON) scripts/fetch_samples.py

# Restore the two bundled IRS sample PDFs (idempotent).
samples:
	$(PYTHON) scripts/fetch_samples.py

check:
	$(RUFF) check . && $(BLACK) --check . && $(MYPY) u1_extraction u2_api && \
		$(PYTEST) tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q && \
		$(PYTEST) tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q && \
		$(MAKE) check-web

lint:
	$(RUFF) check .

format:
	$(BLACK) .

typecheck:
	$(MYPY) u1_extraction u2_api

test: test-u1 test-u2

test-u1:
	$(PYTEST) tests/ --cov=u1_extraction --cov-branch --cov-fail-under=80 -q

test-u2:
	$(PYTEST) tests_u2/ --cov=u2_api --cov-branch --cov-fail-under=80 -q

serve:
	$(PYTHON) -m uvicorn u2_api.main:create_app --factory --host 127.0.0.1 --port 8000

# ---- web workspace (Next.js App Router + Vitest) ----------------------------

web-install:
	cd web && npm install

# prettier, eslint, tsc, vitest with coverage, then the production build.
check-web:
	cd web && ./node_modules/.bin/prettier --check . && ./node_modules/.bin/eslint . && \
		./node_modules/.bin/tsc --noEmit && ./node_modules/.bin/vitest run --coverage && \
		NEXT_TELEMETRY_DISABLED=1 ./node_modules/.bin/next build

web-test:
	cd web && ./node_modules/.bin/vitest run --coverage

web-build:
	cd web && NEXT_TELEMETRY_DISABLED=1 ./node_modules/.bin/next build

dev:
	cd web && ./node_modules/.bin/next dev

# One command for the whole workspace: the API on :8000 and the UI on :3000.
up:
	@trap 'kill 0' EXIT INT TERM; $(MAKE) serve & $(MAKE) dev & wait
