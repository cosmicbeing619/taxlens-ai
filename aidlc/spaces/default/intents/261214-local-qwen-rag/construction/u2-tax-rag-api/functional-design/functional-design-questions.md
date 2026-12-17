# Functional Design Questions - u2-tax-rag-api

## Q1. [architect] How is money handled in the tax engine?
Context: Floating-point error is unacceptable in tax figures.
A. `Decimal` internally for all money; round half-up to cents only at display; percentages as `Decimal` too
B. Python floats everywhere
C. Integers in cents
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [architect] What are the tax engine's edge behaviours?
Context: Income may be below the deduction, exactly on a bracket boundary, or zero.
A. Income <= deduction -> taxable 0, tax 0, marginal 0; at a boundary the dollar belongs to the higher bracket (min-inclusive ranges); negative income is invalid input (422)
B. Boundary belongs to the lower bracket
C. Negative income is clamped to zero
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [developer] How are BM25 and vector results fused?
Context: Hybrid retrieval must be deterministic and explainable.
A. Reciprocal Rank Fusion (RRF, k=60) over the two ranked lists, ties broken by chunk id; top-k 5 for the prompt
B. Weighted score sum with 0.5/0.5 weights
C. Vector only
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [developer] How does the copilot tool loop run?
Context: The model may call calculate_tax and must not loop forever.
A. Max 2 tool iterations per question; each call's JSON result is appended; the final answer must cite at least one source per factual claim or be replaced by the abstention message
B. Single tool call only
C. Unlimited iterations until the model stops
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q5. [quality engineer] When exactly does the copilot abstain?
Context: Explicit abstention is required when the docs and tools cannot answer.
A. Abstain when retrieval returns no chunk above the relevance floor AND no tool was called, or when the model's draft answer contains a number not present in any tool result or chunk text
B. Abstain only when retrieval is empty
C. Never abstain; always answer
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q6. [developer] What API-level behaviours are fixed?
Context: Contract 2 pins the endpoints; the details below are still open.
A. One concurrent request (second gets 429), upload caps 10 MB/50 pages/4 documents, every error in the {code,message,detail} envelope, POST /documents synchronous 200, /chat non-streaming with at most 4 history turns
B. Unlimited concurrency
C. Different (please specify)
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
