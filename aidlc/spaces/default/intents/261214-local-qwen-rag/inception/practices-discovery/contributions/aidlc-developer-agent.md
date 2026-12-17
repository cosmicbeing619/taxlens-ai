**Collaborator:** aidlc-developer-agent

## Contribution

Implementation-level conventions for a greenfield TaxLens AI codebase, kept
minimal so the team can affirm them without over-committing.

- **Naming** — language-idiomatic. TypeScript: `camelCase` for values/functions,
  `PascalCase` for types, classes, React components, `SCREAMING_SNAKE_CASE` for
  module-level constants, `kebab-case` for file names (`tax-rule.ts`,
  `tax-rule.test.ts`). No project-wide rename rules.
- **File organization** — one primary export per module; tests colocated as
  `*.test.ts` beside the unit they cover; configuration at repo root; barrel
  (`index.ts`) re-exports only at package/module boundaries, never inside a
  feature folder.
- **Layer boundaries** — one-directional dependency flow, e.g.
  `ui/entrypoint -> service -> domain -> data/adapters`. The domain layer stays
  free of framework, IO and transport imports; cross-layer calls go through the
  next layer's public surface only. Shared utilities live in a leaf module
  nothing above depends upward on.
- **Error handling** — fail fast and loud at every integration boundary (API,
  DB, file IO, external service). No silent `catch`; either surface the error to
  the caller or log with context and rethrow/return a typed failure. Distinguish
  recoverable (retry/fallback) from fatal (abort) paths. Validate and sanitize
  inputs at system boundaries before they reach the domain.
- **Code style** — Prettier for formatting and ESLint for linting on TS,
  configured at repo root and enforced in CI; a lint failure blocks the PR.
  Project linter config wins over any framework suggestion.

## Positions

AGREE: Code Style defers to project-level Prettier + ESLint for TS, run in CI
with lint failure blocking the merge.

AGREE: Naming is language-idiomatic with no project-wide rename rules unless
the team affirms one.

AGREE: Trunk-based development with `main` as the single integration branch;
Bolt branches squash-merged into `main`.

OBJECT: Leaving file organization, layer boundaries, and error-handling
conventions entirely unspecified. I propose the lightweight defaults above
(one-export modules, colocated tests, one-way layer flow, loud boundary errors)
so the first Bolt has a shared shape to follow; the team may trim or reject
any of them at the gate.
