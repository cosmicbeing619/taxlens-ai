# Logical Components - u1-extraction-pipeline

Upstream: `security-requirements`, `tech-stack-decisions`, `functional-spec`, `contract-summary`.

## Component Inventory

```
+---------------------------------------------------------------+
|                  u1-extraction-pipeline (library)             |
|                                                               |
|  +----------------+    +----------------+    +-------------+  |
|  |   pp-parser    |--->|  pp-extractor  |--->|  pp-ports   |  |
|  | (PDF -> MD)    |    | (MD -> Slabs)  |    | (Protocols) |  |
|  +----------------+    +----------------+    +-------------+  |
|          |                     |                    |         |
+----------|---------------------|--------------------|---------+
           v                     v                    v
     pdfplumber          model client port     persistence port
     (local dep)         (U2 implements)       (U2 implements)
```

## Failure Domains and Blast Radius

| Component | Failure domain | Blast radius | Isolation strategy |
|---|---|---|---|
| pp-parser | One document parse | That document only | No shared mutable state; each document is parsed independently |
| pp-extractor | One extraction attempt | That document only | Pure functions over inputs; a refusal raises and persists nothing |
| pp-ports | Protocol definitions plus the typed errors (ExtractionRefused, ModelUnavailable, PersistenceError) | Compile-time only | U1 ships no implementation, so runtime failures of the model or DB belong to U2's domain |
| pdfplumber | Process-level | The call | Exceptions mapped at the parser boundary |

## Isolation Strategy

- Every extraction call is independent: no module-level mutable caches, no cross-document state.
- A parser failure raises before the extractor runs; an extractor refusal leaves the persistence untouched (transactional in U2's implementation).
- The library holds no long-lived resources: connections and HTTP clients are owned by U2.

## Shared Resources

| Resource | Shared with | Note |
|---|---|---|
| Local Qwen / embedding server | U2 (client) | U1 reaches it only through the port |
| SQLite file | U2 | U1 reaches it only through the port |

## Resource Bounds

| Bound | Value | Enforcement |
|---|---|---|
| Peak memory | 512 MB RSS for a 50-page document | Measured by the benchmark test; page-by-page parsing keeps only one page's tables in memory at a time |
| Zip-bomb guard | A page's extracted text over 5 MB, or more than 50 pages, aborts with corrupt_pdf | Parser boundary check |
| Model call budget | 60 s total wall clock per request including the one retry (each attempt gets the remaining budget); the REST 504 fires when it is exhausted | LocalModelClient (U2) with U1's port contract |
| Empty PDF | Zero pages aborts with corrupt_pdf at the parser boundary | Parser boundary check |

## Assumptions & Open Questions

- The four design questions were answered with option A each (AI-selected under autonomous construction); confirm at the checkpoint.
