# Evidence — Practices Discovery

## Participants

- **Lead** (delivery lead / release engineer): drafted the practices record and integrated the contributions and interview decisions.
- **aidlc-quality-agent** (quality engineer): reviewed testing posture, coverage, CI gates, and NFR validation.
- **aidlc-developer-agent** (developer): reviewed code style, naming, file organization, layer boundaries, and error handling.
- **aidlc-devsecops-agent** (security engineer): reviewed the offline security toolchain, dependency/secret scanning, and supply-chain controls.
- **Human** (project owner): answered the eight interview questions and affirmed the consolidated summary.

## Inspected / Inferred

- **Lead**: read `aidlc/spaces/default/memory/org.md` (Way of Working, Walking Skeleton, Testing Posture, Deployment, Code Style) as suggested defaults only, and the inception phase guardrails in `aidlc/spaces/default/memory/phases/inception.md`. Inferred the project is greenfield from the absence of reverse-engineering artifacts.
- **Quality agent**: reviewed the draft's test-after baseline and feature-scope 80% line floor; argued methodology must be an explicit human choice, that line coverage alone is a weak signal, and that RAG latency and retrieval quality need their own validation plan.
- **Developer agent**: reviewed style and naming; proposed colocated `*.test.ts`, one-export modules, one-way layer flow (`ui -> service -> domain -> data`), and loud boundary error handling.
- **Devsecops agent**: reviewed the draft against the zero-egress stack; required offline-capable scanners (a scanner that fetches its vulnerability DB over the network is disqualified), security lint rules, and supply-chain pinning (model digests, lockfiles, SBOM).
- **Human interview**: `practices-discovery-questions.md` records the authoritative answers for Q1-Q8.

## Interview Decisions

- **Q1 (branch/release)** → B: `main`, direct pushes after local test gates pass (solo portfolio repository).
- **Q2 (walking skeleton)** → B: no skeleton; build unit by unit in the 3-Unit risk-first sequence (PDF Pre-Parser & Qwen Extraction → Deterministic Tax Engine & RAG Copilot → Split-Pane Fintech UI).
- **Q3 (test methodology)** → A: test-after.
- **Q4 (test tooling/coverage/NFR)** → B: 80% line + branch coverage, pytest + Vitest, the 15-query golden Q&A/math eval suite, and latency budgets (<15 s PDF ingestion, <100 ms tax calculation).
- **Q5 (deployment)** → B: local-only app; single-command startup, pre-bundled sample docs, no cloud staging/production.
- **Q6 (code style)** → B: Prettier + ESLint, strict TypeScript with no `any`, Ruff/Black for Python, idiomatic naming.
- **Q7 (security checks)** → B: minimal offline set — gitleaks (secrets) + dependency scanning.
- **Q8 (hard privacy rules)** → A: record both NEVER rules in `discovered-rules.md`.

The human then affirmed the consolidated summary ("Looks correct").

## Unresolved Uncertainty

- **Offline vulnerability-DB refresh cadence and owner**: the devsecops specialist flagged that the dependency scanner's local vulnerability database needs someone to refresh it; no cadence or owner was decided (Q7 chose the minimal set).
- **Supply-chain hardening not yet affirmed**: model-weight digest pinning (Qwen GGUF, embeddings), committed lockfiles, and a locally generated SBOM were proposed but are not team rules yet.
- **Additional SAST**: semgrep/bandit with vendored rule packs was proposed but not adopted; Q7 chose the minimal set.
- **Developer structural conventions**: file organization, layer boundaries, and error-handling conventions were proposed by the developer agent but not affirmed as rules.
- **Startup mechanism**: "single-command startup" is affirmed, but the exact command or tooling (script vs container) is not yet specified.

## Support Contributions

- `contributions/aidlc-quality-agent.md`
- `contributions/aidlc-developer-agent.md`
- `contributions/aidlc-devsecops-agent.md`
