# Contract Design Questions

## Q1. [architect] Is the REST API only the UI-facing boundary, or also a public contract?
Context: U3 (UI) is the only consumer inside the system; for a local app, a developer could also call the API directly.

A. Inter-unit only: REST between U2 and U3 is an internal contract; no external API surface in v1
B. Also a public developer API: document it as external too (openapi.json published in the repo)
C. Not yet defined
X. Other (please specify)

[Answer]:A

## Q2. [architect] What mechanism carries the U1 <-> U2 contract?
Context: U1 is a Python library imported by U2, so the "boundary" is an in-process Python interface plus the TaxYearSchema data it emits.

A. Shared schema: U1's Pydantic models ARE the contract (imported by U2); U1 exposes port Protocols that U2 implements
B. JSON files on disk exchanged between processes
C. REST between U1 and U2 as separate services
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q3. [architect] What mechanism carries the U2 <-> U3 contract?
Context: The UI consumes the FastAPI service.

A. Synchronous REST/HTTP (OpenAPI 3.1), non-streaming JSON responses
B. REST plus SSE for chat streaming
C. GraphQL
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q4. [architect] Who owns each contract spec?
Context: Ownership decides who may change a contract and who adapts.

A. U2 owns the OpenAPI spec and REST DTOs; U1 owns TaxYearSchema and the port Protocols; U3 consumes generated types and never edits specs
B. U3 owns the OpenAPI spec (consumer-driven contracts)
C. No owner; both sides coordinate per change
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q5. [developer] What versioning and breaking-change policy applies?
Context: One repo, three Units, one developer - but contracts still need rules.

A. Additive-only within v1: new optional fields are safe, consumers ignore unknown fields; a breaking change must update provider + consumer in the same commit (monorepo)
B. Semantic versioning per contract with deprecation windows
C. No policy - change freely
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q6. [developer] What error, timeout and retry behaviour crosses each boundary?
Context: The model server can be slow or down; the UI must show something useful.

A. Standard JSON error envelope {code, message, detail?} with HTTP 4xx/5xx; model timeouts (60 s chat, 30 s embeddings) with one retry, then a typed error the UI renders as a plain message with a next action
B. Raw exception strings; no retries
C. Infinite retries until success
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
