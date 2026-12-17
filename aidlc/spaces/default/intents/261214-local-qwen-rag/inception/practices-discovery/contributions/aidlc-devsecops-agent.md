**Collaborator:** aidlc-devsecops-agent

## Contribution

My security assessment of the lead draft for TaxLens AI (greenfield, 100% local stack: local Qwen via Ollama, local embeddings, SQLite/LanceDB, zero cloud API calls, zero egress). The lead draft covers formatting/linting but states no security controls; the hard constraints make most cloud-hosted scanners unusable, so the toolchain must be chosen for offline operation.

### Lint/format (security-relevant)

- I agree with deferring to project config (Prettier/Black/gofmt). I add that the linter set must include security rules, not just style: `eslint-plugin-security` (+ `no-eval`, `no-implied-eval`, `no-new-func`) and `eslint-plugin-no-unsanitized` for JS/TS; `bandit` and `ruff` (`flake8-bandit` rules) for Python. Lint failure blocks the PR, matching the lead draft.

### SAST / DAST

- SAST: `semgrep` with local rule packs (OWASP top-ten, secrets) plus `bandit` for Python. All rules vendored in-repo and pinned — no rule fetch over the network at scan time.
- DAST: OWASP ZAP baseline scan against the service on `localhost` only during CI; no external target ever.

### Secret and dependency scanning

- Secrets: `gitleaks` (or `trufflehog --no-verification`) as a pre-commit hook and a CI gate; `.env` files gitignored; no secrets ever committed.
- Dependencies: `osv-scanner` / `Trivy fs` / `pip-audit` / `npm audit --offline`, but they MUST run against a locally mirrored vulnerability database (Trivy `--offline-scan` with a pre-synced DB, or OSV DB snapshot). A scanner that phones home violates zero egress.

### Supply-chain controls

- Lockfiles committed and reproducible; dependency versions pinned with hashes where the ecosystem supports it.
- SBOM generated locally (`syft`, CycloneDX JSON) and stored on disk per release.
- Ollama model pull is a supply-chain event: pin the model tag/digest and record the GGUF checksum; never pull `latest`. Embedding model weights likewise pinned and checksummed.
- No telemetry: scanners and tools must run with telemetry disabled; scan artifacts (SARIF/JSON) stay on local disk (data residency), never uploaded to a SaaS dashboard.

## Positions

AGREE: Defer formatter to project config (Prettier/Black/gofmt) and block merge on lint failure.
AGREE: Trunk-based development, base/merge `main`, squash-merge, one trunk across environments; deploy on merge to staging with manual production approval.
AGREE: Test-after baseline and additive scope coverage floors (the security-patch scope's targeted regression suits CVE fixes).
AGREE: Keep `discovered-rules.md` honest, but it is under-filled for a tax-data project (see OBJECT).
OBJECT: The Code Style section names linters only for style; security lint rules (`eslint-plugin-security`, `no-unsanitized`, `bandit`) must be part of the affirmed set, not optional.
OBJECT: Dependency scanning is unsafe to adopt as-is on this stack — any scanner that fetches its vulnerability DB over the network breaks zero egress. Require a locally mirrored DB / offline scan mode, or the control cannot be claimed.
OBJECT: No supply-chain pinning is stated. Model weights (Qwen GGUF, embeddings) and dependencies must be digest/checksum-pinned; `latest` pulls are a supply-chain risk.
OBJECT: `discovered-rules.md` holds `None.` under Mandated/Forbidden; for a tax-handling app I propose affirming at least: NEVER commit secrets or `.env`; NEVER send data to a cloud API or SaaS scanner; NEVER pull an unpinned model tag — pending human affirmation.
