# Unit of Work Dependency — Upload & Extraction Fixes

## Dependency DAG

Dependency direction: "A depends on B" means A's code or tests need B's code to build or pass.

- **U2 `u2-session-store-api` depends on U1 `u1-extraction-fixes`** — the API package imports U1's Contract 1 models, parser, and extractor (including `ParseResult.table_status`, deduction sources with page years, and the extractor's reply handling). The upload route's parse-once-then-extract hand-off and duplicate check sit on that contract, so U2's code and tests cannot build or pass without U1's shapes.
- **U3 `u3-workspace-lifecycle-ui` depends on U2 `u2-session-store-api`** — the workspace consumes the HTTP surface, including the new session endpoints (tab registration, pending-wipe reset) whose request/response shapes U3's typed client and tests are written against. U3's tests can run against fetch fakes, but its contract types and the retained-pair behaviour are defined by U2's surface.
- **U1 depends on nothing.** The extraction library stands alone behind its ports, exactly as today.

```yaml
units:
  - name: u1-extraction-fixes
    kind: library
    depends_on: []
  - name: u2-session-store-api
    kind: service
    depends_on: [u1-extraction-fixes]
  - name: u3-workspace-lifecycle-ui
    kind: ui
    depends_on: [u2-session-store-api]
```

The graph is a chain, so there are no parallel development sets: with the strict-order preference (answered Q3 = A) the topology and the sequencing coincide. This artifact records topology only; it does not pick an economic build order beyond the dependencies themselves.

No walking skeleton applies: the team's affirmed practice is no skeleton unit and no skeleton checkpoint, building unit by unit in dependency order.

## Integration Points

| From | To | Integration point |
|---|---|---|
| U2 → U1 | Extraction library | Contract 1 Python imports: models, `PdfPreParser`/`ParseResult`, `SlabExtractor`, typed errors, ports. The ApiLayer parses once and hands the `ParseResult` to the extractor as data. |
| U2 (Store) → U1 (port) | Persistence port | `SlabExtractor` persists through the port the U2 Store satisfies; epoch-guarded writes are U2 behaviour behind the same port. |
| U3 → U2 | HTTP API | Existing REST surface (`/documents`, `/slabs`, `/simulate`, `/chat`, `/diff`) plus the session endpoints (tab registration, reset/end-session). Types flow from the checked-in OpenAPI snapshot into the generated TypeScript types. |
| U3 → U3 (client) | End-session beacon | `sendBeacon` on last-tab pagehide bypasses the client queue by design; the server accepts it as a pending wipe with grace rather than a retryable request. |

## Parallel Development Opportunities

None under the recorded DAG: U2 needs U1's contract shapes and U3 needs U2's HTTP surface, so each unit's tests require the units it depends on. Independent work inside a unit (for example U1's parser tests while its extractor changes land) is internal to that unit's build.
