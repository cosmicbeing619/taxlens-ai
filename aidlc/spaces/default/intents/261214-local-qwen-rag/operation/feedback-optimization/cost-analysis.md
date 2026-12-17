# Cost Analysis - TaxLens AI

Upstream: performance-validation results, team Deployment practice.

| Item | Cost |
|---|---|
| Cloud infrastructure | $0 - no cloud resources exist |
| Model inference | $0 - local Qwen via Ollama on the developer's hardware |
| Embeddings | $0 - local model |
| Storage | $0 beyond local disk |
| CI | $0 - local make check |
| Human time | The only real cost: local model runs and review cycles |

## Optimization Opportunities

- Keep the context small (4 candidate pages, top-5 chunks) to keep the local model fast - already designed.
- No right-sizing is needed: one workstation, one user.

## Assumptions & Open Questions

None.
