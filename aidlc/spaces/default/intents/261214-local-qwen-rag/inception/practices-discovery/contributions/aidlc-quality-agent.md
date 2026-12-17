**Collaborator:** aidlc-quality-agent

## Contribution

Reviewed the lead draft on testing posture, coverage tooling, CI gates, and test/code patterns for this greenfield intent.

- The draft inherits org.md's test-after baseline and the feature-scope 80% line-coverage floor. Both are acceptable floors, but greenfield work is exactly where a red-green cadence is cheapest, so the interview should affirm methodology rather than inherit it by default.
- Line coverage is a weak signal on its own (it counts executed lines, not assertions). Pair the 80% floor with a branch-coverage target and a "no always-pass tests" rule; the construction phase guardrails already forbid tautological tests.
- CI before merge should be a concrete gate list, not just "tests run": lint, type-check, unit, integration, contract, dependency/secret scan, and the coverage floor. Each should be blocking.
- Test/code patterns worth affirming: Arrange-Act-Assert structure, fixtures/factories over shared mutable state, no network or clock dependence in unit tests, contract tests at every service/API boundary, and a documented test-data strategy.
- NFR/performance validation is unaddressed in the draft; for a retrieval/RAG system, latency and relevance quality need their own validation plan.

## Positions

AGREE: Tests are a first-class deliverable in every Bolt; keep that line as affirmed practice.
AGREE: An 80% line-coverage floor with CI execution before merge is a reasonable minimum for feature scope.
AGREE: Lint must run in CI and block the PR; that gate is already drafted.
OBJECT: Adopting test-after as the affirmed methodology without an explicit interview question. Greenfield is the cheapest place to practise TDD/BDD, so methodology and ordering must be decided by the human, not inherited from org.md defaults.
OBJECT: Leaving NFR/performance validation out of the posture. A RAG product needs latency, throughput, and retrieval-quality checks defined before Build and Test can verify them.
