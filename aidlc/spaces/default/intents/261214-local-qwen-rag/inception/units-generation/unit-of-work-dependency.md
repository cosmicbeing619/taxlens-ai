# Unit Dependencies - TaxLens AI

## Dependency DAG

Arrow convention: A --> B means **A depends on B**.

```
u3-split-pane-ui  -->  u2-tax-rag-api  -->  u1-extraction-pipeline
```

Directed edges (A depends on B, meaning A needs B's code to build or pass):

- `u2-tax-rag-api` depends on `u1-extraction-pipeline` - it imports the extraction library and its persisted TaxYearSchema output.
- `u3-split-pane-ui` depends on `u2-tax-rag-api` - it consumes the REST contract and its responses.

The graph is acyclic and linear.

## Machine-Readable Edge Block

```yaml
units:
  - name: u1-extraction-pipeline
    kind: library
    depends_on: []
  - name: u2-tax-rag-api
    kind: service
    depends_on: [u1-extraction-pipeline]
  - name: u3-split-pane-ui
    kind: ui
    depends_on: [u2-tax-rag-api]
```

## Integration Points

| From | To | Contract |
|---|---|---|
| U1 | U2 | TaxYearSchema JSON (document_id, tax_year, currency, per-status standard_deduction/brackets with source pages); U1 declares persistence/model-client ports that U2 implements |
| U2 | U3 | REST (FastAPI OpenAPI schema): POST /documents, GET /slabs, POST /simulate, POST /chat, GET /diff |
| U1/U2/U3 | all | Shared schema types with one source of truth: U2's Pydantic models generate the OpenAPI schema, and U3's TypeScript types are generated from that OpenAPI schema with `openapi-typescript` |

## Parallel Development Opportunities

None in the strict chain - each Unit needs the previous one's code. Multiple valid topological orders do not exist for this DAG (only U1, U2, U3).

## Walking Skeleton

Not applicable: the team affirmed no walking skeleton, and the 3-Unit risk-first sequence is built unit by unit.
