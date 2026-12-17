# Risk and Sequencing Rationale - TaxLens AI

## Heuristic

Risk-first (Cohn / Reinertsen CD3 style - cost of delay is dominated by uncertainty in this build), with no formal WSJF scoring: the Unit DAG is a strict chain, so there is nothing to rank, only a rationale to record.

## Why Risk-First, in This Order

The DAG forces U1 -> U2 -> U3 topologically, and risk-first agrees with it:

1. **The one thing that can sink the project is extraction accuracy** on dense tax tables from a quantized local model (your stated biggest worry, Q1/Q6). U1 is the only Unit where that risk lives, and the mitigation (deterministic pdfplumber pre-parsing before Qwen sees anything) is implemented and proven inside it. Building it first means the 100% numeric-accuracy goal is validated or falsified before any UI work is spent.
2. **U2 turns validated data into the product's correctness core.** Once slabs are trustworthy, the deterministic engine and the grounded copilot are the next-highest uncertainty (tool calling, citation grounding, abstention). If U1's output shapes change, U2 adapts cheaply; the reverse is not true.
3. **U3 is the lowest-risk consumer.** The mockup already fixes the design, and the UI only depends on a pinned REST contract. Building it last means every screen is wired to real data on the first attempt rather than to throwaway mocks.

## Deviation from Topological Order

None - the chosen order is the only topological order of the DAG.

## Confidence Gained per Bolt

- After Bolt 1: extraction accuracy and invariants are real (or we know what to fix before spending more).
- After Bolt 2: the API contract holds, the math is deterministic end to end, and the copilot cites or abstains.
- After Bolt 3: the product is usable and matches the evaluator-facing design.

## Serial Execution

Solo developer + linear DAG = serial Bolts. Running them out of order would break the chain (U2 imports U1; U3 consumes U2's contract).

## Assumptions & Open Questions

None.
