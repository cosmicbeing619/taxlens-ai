# Escalation Matrix - TaxLens AI

| Level | Who | Contact path | When |
|---|---|---|---|
| L0 | The developer at the keyboard | - | Always the first responder |
| L1 | The machine's owner/administrator | Their own access | OS-level problems (disk full, permissions) |
| L2 | AI-DLC team (via `/aidlc-issue-report`) | The report skill gathers the evidence and replaces personal details with labels | A framework/tooling defect no local fix resolves |
| L3 | External provider (Ollama, model, Node) | Their own documentation | Only when the runbook's evidence points there |

There is no on-call rotation, no pager and no team waiting: a solo local app escalates to its owner. The runbooks' final step names the matching level.

## Assumptions & Open Questions

None.
