# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

We work trunk-based on a single integration branch. This is a solo portfolio
repository: we commit in clean unit-level commits and push directly to `main`
after the local test gates pass, rather than opening pull requests. AI-DLC's
Construction worktrees follow the same one-trunk model: each Bolt branch is
squash-merged into `main` as one commit named by the Bolt slug, so `main` stays
linear and maps 1:1 to the delivery-planning Bolt sequence.

- **Integration branch**: main
- **Changes reach main**: by direct push

## Walking Skeleton

We do not build a walking skeleton. There is no separate skeleton unit and no
skeleton checkpoint. We build unit by unit in our 3-Unit risk-first sequence,
riskiest slice first:

1. **Unit 1 — PDF Pre-Parser & Qwen Extraction**: ingest a tax PDF and extract
   its slabs with the local Qwen model.
2. **Unit 2 — Deterministic Tax Engine & RAG Copilot**: compute tax
   deterministically from the extracted slabs and answer questions over them.
3. **Unit 3 — Split-Pane Fintech UI**: the split-pane interface that ties the
   document, the computation, and the copilot together.

## Testing Posture

Tests are a first-class deliverable in every Bolt.

- **Methodology**: test-after
- **Methodology evidence**: Affirmed by the human at the affirmation gate (Q3), after the quality specialist objected that methodology must be an explicit choice rather than inherited from the org default.
- **Ordering**: Implement each applicable testable layer cleanly, then write and run that layer's unit and integration tests.
- **Coverage floor**: 80% line + branch coverage, enforced locally before pushing to `main`.
- **Test runners**: pytest for Python, Vitest for TypeScript.
- **Retrieval-quality eval**: the 15-query golden Q&A/math eval suite must pass whenever retrieval or extraction changes.
- **Latency budgets**: under 15 s for PDF ingestion and under 100 ms for the deterministic tax calculation.

The active Test Strategy still applies in every scope and determines test
volume and types; the floors above are additive and are never weakened to make
a step pass.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

TaxLens AI is a local-only application. It runs directly on the developer's or
evaluator's machine with a single-command startup and pre-bundled sample
documents. There are no cloud staging or production environments and no
deployment pipeline to promote through.

## Code Style

- **Formatting and linting (TypeScript/TSX)**: Prettier for formatting and
  ESLint for linting; a lint failure blocks the change.
- **TypeScript**: `strict: true`, and no `any`.
- **Python**: Ruff for linting and Black for formatting.
- **Naming**: language-idiomatic, with no project-wide rename rules.
- **Security checks (offline)**: gitleaks for secrets and dependency scanning,
  both running fully offline against locally available data.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
