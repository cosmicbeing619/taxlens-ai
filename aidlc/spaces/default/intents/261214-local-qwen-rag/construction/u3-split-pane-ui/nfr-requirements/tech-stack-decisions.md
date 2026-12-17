# Tech Stack Decisions - u3-split-pane-ui

Upstream: `functional-spec`, `requirements`, `contract-summary`.

| Area | Choice | Rationale | Alternative rejected |
|---|---|---|---|
| Framework | Next.js App Router | Named by the vision; local dev server | Vite SPA (not in the vision) |
| Language | TypeScript `strict: true`, no `any` | Team-affirmed | plain JS |
| Styling | Tailwind CSS with the mockup tokens | mockup.html is Tailwind | CSS modules |
| Components | shadcn/ui primitives restyled + hand-built Tailwind | Q1 of Refined Mockups | A third-party fintech kit |
| Icons | Lucide | mockup.html uses it | Heroicons |
| Data fetching | Plain typed fetch hooks + a single-flight queue | Small app, no cache need | TanStack Query (extra weight) |
| Tests | Vitest + Testing Library + axe-core | Team-affirmed runner; accessibility is a target | Jest |
| Types | openapi-typescript from Contract 2 | One source of truth | Hand-written DTOs |

## Assumptions & Open Questions

None.
