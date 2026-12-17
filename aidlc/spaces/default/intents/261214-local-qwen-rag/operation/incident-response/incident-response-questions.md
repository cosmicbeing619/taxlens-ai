# Incident Response Questions

## Q1. [operations engineer] What severity model fits a solo local app?
A. Three levels: P1 app unusable (cannot start, DB corrupt), P2 core flow broken (extraction, tax math, copilot), P3 degraded (a screen or state broken)
B. Standard enterprise SEV1-5
C. No severity model
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [operations engineer] What is the escalation path?
A. None beyond the developer: there is no on-call and no external service owner; the runbook's final step is "open an AI-DLC issue report or escalate to the developer/owner of the machine"
B. Pager rotation
C. Vendor support
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [operations engineer] Which runbooks are needed?
A. Local failure modes: API won't start, SQLite locked/corrupt, Ollama unreachable or model missing, web build/test failure, port already in use
B. Cloud outage runbooks
C. None
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
