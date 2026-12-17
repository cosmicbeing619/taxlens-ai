# Market Trends — TaxLens AI

## Relevant Industry Trends

Confirmed in Q3: [desc][Q3]

### 1. Annual Tax Bracket and Deduction Updates (IRS Rev. Proc. Cycle)

Tax brackets, standard deductions, and inflation adjustments change annually through IRS Revenue Procedures. TaxLens AI must support Year-over-Year diffing to show threshold shifts and deduction deltas between tax years. [desc][Q3]

### 2. Local-First AI / Data Privacy

Enterprise demand for local-first, zero-cloud financial document privacy is growing. Tax documents contain sensitive PII and financial data; running inference entirely on-device via a local Qwen endpoint (Ollama at http://localhost:11434/v1) removes cloud exposure. [desc][Q3]

### 3. Deterministic Computation for Regulated Domains

Regulated domains (tax, finance, healthcare) require deterministic computation — LLMs must not perform arithmetic. TaxLens AI offloads all tax math to pure calculator tools exposed to the LLM, guaranteeing zero LLM arithmetic. [desc][Q3]

## Customer Expectations

Confirmed in Q4: [desc][Q4]

**Table-stakes:**
- 100% accurate slab extraction from multi-column tax tables
- Error-free marginal and effective tax math
- Crisp, professional UI matching mockup.html

**Differentiators:**
- Local Qwen + local embeddings (nomic-embed-text or bge-m3)
- Deterministic PDF table pre-parser (Docling or pdfplumber)
- Clickable page/table citation pills
- Year-over-Year diff mode
- Inspectable AIDLC artifacts with explicit human approval gates

## Target Market

Technical evaluators reviewing fintech portfolio projects (primary), with simulated end-user personas of individual taxpayers analyzing yearly slabs and comparing tax years. [desc][Q7]

## Assumptions & Open Questions

None.
