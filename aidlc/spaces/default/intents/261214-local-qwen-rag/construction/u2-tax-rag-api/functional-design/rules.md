# Business Rules - u2-tax-rag-api

## Rules (source of truth)

```yaml
rules:
  - id: BR2.1
    statement: All money arithmetic uses Decimal; floats never touch a tax figure, and rounding to cents happens only at display.
    category: calculation
    applies_to: CalculationResult, TaxBucket, YoYDiff
    trigger: Any computation
    logic: Parse money as Decimal, compute exactly, round half-up to 2 dp only when rendering.
    violation_behaviour: A float in a money path is a defect; tests compare exact Decimals.
    source: NFR2

  - id: BR2.2
    statement: Bracket ranges are min-inclusive and max-exclusive except the last; income at a boundary falls in the higher bracket.
    category: calculation
    applies_to: CalculationResult
    trigger: calculate_tax
    logic: >
      IF income <= standard_deduction THEN taxable 0, tax 0, marginal 0, effective 0
      ELSE taxable = income - deduction; a dollar exactly on a cap belongs to the next bracket.
      Negative income is invalid input.
    violation_behaviour: Negative income is rejected as a 422 validation error.
    source: FR3.1

  - id: BR2.3
    statement: Marginal rate is the bracket that the next dollar would enter; effective rate is tax divided by gross income.
    category: calculation
    applies_to: CalculationResult
    trigger: calculate_tax
    logic: marginal = rate of the bracket with lower <= taxable < upper (the last, unbounded bracket when taxable exceeds every cap); effective = tax / income * 100 (0 when income is 0).
    violation_behaviour: n/a.
    source: FR3.2

  - id: BR2.4
    statement: Buckets tile the taxable income exactly - contiguous, summing to taxable income and to total tax.
    category: validation
    applies_to: CalculationResult, TaxBucket
    trigger: After computation
    logic: IF sum(in_bucket) != taxable OR sum(owed) != tax THEN raise an internal error (never show a figure that does not reconcile).
    violation_behaviour: Internal error surfaced as 500 with the reconciliation reason.
    source: FR3.2

  - id: BR2.5
    statement: YoY diff compares exactly two years for one filing status, pairing brackets by rate.
    category: calculation
    applies_to: YoYDiff
    trigger: GET /diff with two persisted years
    logic: For each rate present in either year, threshold_delta = uploaded_cap - prior_cap (absent side treated as 0); deduction_delta = uploaded_deduction - prior_deduction.
    violation_behaviour: A missing year is a 404.
    source: FR3.3

  - id: BR2.6
    statement: Hybrid retrieval fuses BM25 and vector rankings deterministically with Reciprocal Rank Fusion.
    category: calculation
    applies_to: DocumentChunk
    trigger: Copilot question
    logic: ranks from FTS5 and sqlite-vec similarity start at 1; score = sum(1 / (60 + rank)); sort desc, ties by chunk_id; take top 5.
    violation_behaviour: Zero chunks returns an empty context (the copilot then abstains or answers from tools).
    source: FR5.1

  - id: BR2.6b
    statement: A chunk is relevant when its vector cosine similarity is at least 0.5 or it matched an FTS query term; the relevance floor is at least one relevant chunk.
    category: validation
    applies_to: DocumentChunk
    trigger: After fusion
    logic: relevant(chunk) = cosine >= 0.5 OR bm25_matched; relevant_set = [c for c in top5 if relevant(c)].
    violation_behaviour: An empty relevant_set means no document grounding for this question.
    source: FR5.1

  - id: BR2.7
    statement: The copilot runs at most two tool iterations per question and ends with one answer.
    category: constraint
    applies_to: ConversationTurn, ToolCall
    trigger: Chat turn
    logic: Loop while the model requests a tool AND iterations < 2; append each result; then demand a final answer (no further tools).
    violation_behaviour: A third tool request is answered with a forced text reply.
    source: FR3.4

  - id: BR2.8
    statement: Every factual claim in an answer carries a citation - a tool result for a computed number, a chunk [year, page] for quoted document text.
    category: validation
    applies_to: Citation
    trigger: Before an assistant turn is persisted
    logic: >
      Every derived figure (tax, rate, total, delta) must equal a calculate_tax tool result exactly.
      A number quoted from a document must appear in a retrieved chunk's text and carry that chunk's citation.
      Any other number, or a document claim without a citation, flags the answer.
    violation_behaviour: A flagged answer is replaced by the abstention message.
    source: FR5.2, FR3.4

  - id: BR2.9
    statement: The copilot abstains explicitly when neither tools nor documents can answer, and never guesses.
    category: policy
    applies_to: ConversationTurn
    trigger: Answer assembly
    logic: IF relevant_set empty (BR2.6b) AND no tool ran THEN abstain; IF the citation check (BR2.8) fails THEN abstain. The abstention text says the information is not present in the provided records.
    violation_behaviour: n/a (the abstention is the outcome).
    source: FR5.5

  - id: BR2.10
    statement: Each question is answered independently; at most the last 4 turns ride along for pronoun resolution, and Reset clears the conversation.
    category: constraint
    applies_to: ConversationTurn
    trigger: Chat request
    logic: >
      history sent to the model = the last min(4, persisted turns) from the server's own store; the client's `history`
      field is a seed used only when the server has none for the session (after restart), and the server's persisted turns win.
      POST /chat accepts at most 4 supplied history items (schema maxItems); reset deletes all turns.
    violation_behaviour: More than 4 history items is a 422.
    source: FR5.6

  - id: BR2.11
    statement: The API enforces one concurrent request, the upload caps and the error envelope on every endpoint.
    category: policy
    applies_to: ApiError
    trigger: Every request
    logic: >
      A second concurrent request returns 429; uploads over 10 MB or 50 pages return 413;
      a fifth document returns 409; every error body is {code, message, detail?};
      FastAPI validation errors are mapped to the same envelope.
    violation_behaviour: n/a.
    source: FR1.1, FR7.2
  - id: BR2.12
    statement: The runtime talks only to the configured local model endpoint and emits no telemetry.
    category: policy
    applies_to: ApiError, ConversationTurn
    trigger: Every outbound connection
    logic: The only HTTP target is LOCAL_LLM_BASE_URL (default http://localhost:11434/v1); no analytics, crash reporting or external logging sink is configured.
    violation_behaviour: An outbound call to any other host is a defect, caught by the no-network test scan.
    source: FR7.2, NFR5

  - id: BR2.13
    statement: The LLM never performs arithmetic - every derived figure in an answer comes from a calculate_tax tool result.
    category: calculation
    applies_on: ConversationTurn, ToolCall
    trigger: Answer assembly
    logic: A figure is derived when it is not a verbatim quote from a chunk; every derived figure must match a ToolCall result within the turn, else the citation check (BR2.8) fails.
    violation_behaviour: The answer is replaced by the abstention message.
    source: FR3.4
```

## Rules Summary

| ID | Rule | Category | Source |
|---|---|---|---|
| BR2.1 | Decimal money, round at display | calculation | NFR2 |
| BR2.2 | Min-inclusive brackets; zeros under the deduction | calculation | FR3.1 |
| BR2.3 | Marginal vs. effective definitions | calculation | FR3.2 |
| BR2.4 | Buckets reconcile exactly | validation | FR3.2 |
| BR2.5 | Two-year YoY diff paired by rate | calculation | FR3.3 |
| BR2.6 | RRF hybrid retrieval | calculation | FR5.1 |
| BR2.6b | Relevance floor (cosine >= 0.5 or BM25 match) | validation | FR5.1 |
| BR2.7 | Max 2 tool iterations | constraint | FR3.4 |
| BR2.8 | Citation per claim | validation | FR5.2 |
| BR2.9 | Explicit abstention | policy | FR5.5 |
| BR2.10 | 4-turn memory, reset clears | constraint | FR5.6 |
| BR2.11 | Concurrency, caps, error envelope | policy | FR1.1, FR7.2 |
| BR2.12 | Local endpoint only, no telemetry | policy | FR7.2, NFR5 |
| BR2.13 | Zero LLM arithmetic - derived figures from tool results | calculation | FR3.4 |

## Assumptions & Open Questions

- The six design questions were pre-marked with option A (AI-selected under autonomous construction); confirm at the checkpoint.
