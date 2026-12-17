# Delivery Planning Questions

## Q1. [delivery lead] What should we build first?
Context: A Bolt is one build pass over a piece of the work, ending in something that runs. The Unit DAG is a strict chain (U1 extraction -> U2 API -> U3 UI), so topology already forces U1 first; this answer shapes the rationale and any future re-planning.

A. Risk-first - start with the riskiest slice (U1: quantized-model extraction accuracy); each Bolt de-risks the next
B. Value-first - start where the demo looks best (U3 against mocks), then backfill
C. Thin end-to-end slice that proves the whole thing hangs together
D. Mix (say which approach applies where)
X. Other (please specify)

[Answer]:A

## Q2. [delivery lead] Should we score and rank the work with a formal model?
Context: WSJF-style scoring = (value + urgency + risk reduction) / size. With a 3-Unit linear chain there is little to rank, but the rationale artifact may still record scores.

A. No formal scoring - the DAG forces one order; justify risk-first in prose
B. Light WSJF table for the record (equal weight value/risk/size)
C. Full WSJF with weights (say how much on risk, value, size)
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q3. [delivery lead] How big should one Bolt be?
Context: Options trade feedback speed against overhead.

A. One Unit per Bolt (3 Bolts: U1, U2, U3)
B. Bundle U1+U2 in one Bolt, U3 in the next (2 Bolts)
C. Thin slices cutting across Units
D. Not yet defined
X. Other (please specify)

[Answer]:A

## Q4. [delivery lead] Can several Bolts be built at the same time?
Context: Solo developer, linear DAG.

A. One after another (serial) - the only honest option for a solo dev on a linear chain
B. Parallel where possible (none possible on this DAG)
C. Not yet defined
X. Other (please specify)

[Answer]:A

## Q5. [delivery lead] Is anything outside this team going to hold us up?
Context: External items: Ollama install + Qwen/embedding model downloads, sample tax PDFs, the local hardware itself.

A. Yes - capture Ollama/model downloads and sample docs as external dependencies with owner, lead time, blocking Bolt and fallback
B. No - everything is already available locally
C. Not yet defined
X. Other (please specify)

[Answer]:A

## Q6. [delivery lead] What worries you most about this build?
Context: It shapes what the first Bolt proves.

A. Extraction accuracy from quantized Qwen on dense tax tables
B. RAG grounding quality (citations, abstention)
C. UI fidelity to the mockup under the split-pane layout
D. Nothing specific - proceed
X. Other (please specify)

[Answer]:A

## Assumptions & Open Questions

None.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
