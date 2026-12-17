## Sources

- [desc] Initial description: "Read @vision.md and inspect @mockup.html. Update our architecture to run 100% locally using my local Qwen model (via an OpenAI-compatible local endpoint such as Ollama at http://localhost:11434/v1, configurable via LOCAL_LLM_BASE_URL and LOCAL_QWEN_MODEL in .env) for RAG grounded Q&A, tool calling, and structured slab extraction, paired with local embeddings (e.g., nomic-embed-text or bge-m3) in SQLite/LanceDB.\n\nInitialize our AIDLC workflow by updating @vision.md and creating AGENTS.md and .aidlc/01-inception-plan.md. Include a deterministic PDF table pre-parser (Docling or pdfplumber) before passing clean Markdown tables to Qwen for JSON schema extraction so local quantized models achieve 100% numeric accuracy. Confirm that you understand the data schema, the no-LLM-math constraint, the local Qwen integration, and how the frontend components must match @mockup.html before we move to Phase 2."
- [scope] Workflow-selected scope: `feature`.
- [memory:M1] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Methodology**: test-after"
- [memory:M2] `aidlc/spaces/default/memory/org.md#Testing-Posture`: "- **Ordering**: implement each applicable testable layer, then write and run that layer's tests."

## Q1. [designer] What are the primary user entry points and key screens/views?
Context: mockup.html defines a split-pane workspace: navbar (tax year selector, filing status, upload actions), left canvas (KPI cards, simulator, slab table), right copilot dock (chat feed, input bar). Confirm these match the intended entry points.
A. Navbar entry → left canvas (KPIs + simulator + slab table) → right copilot dock (chat) — exactly as mockup.html
B. Different entry point or screen layout
C. Not yet defined
X. Other (please specify)

[Answer]: A — Navbar entry → left canvas (KPIs + simulator + slab table) → right copilot dock (chat), matching @mockup.html.

## Q2. [designer] What is the core user flow (happy path)?
Context: The happy path is: upload/load PDF → slabs extracted → adjust income slider → see tax recalculated → ask copilot questions with citations → compare YoY. Confirm this flow.
A. Upload/load → extract slabs → simulate tax → Q&A with citations → YoY compare — as mockup.html
B. Different flow order
C. Not yet defined
X. Other (please specify)

[Answer]: A — Upload/load sample docs → extract slabs → simulate tax via slider/presets → grounded Q&A with clickable citations → YoY compare, matching @mockup.html.

## Q3. [designer] What is the information hierarchy?
Context: mockup.html establishes: KPI cards (top, high contrast), simulator (middle, interactive), slab table (bottom, detailed), copilot dock (right, secondary). Confirm this hierarchy.
A. KPIs → Simulator → Slab Table → Copilot dock — as mockup.html
B. Different hierarchy
C. Not yet defined
X. Other (please specify)

[Answer]: A — KPIs → Simulator → Slab Table on the left canvas, with the Copilot dock on the right, matching @mockup.html.

## Q4. [designer] Are there existing brand guidelines, design systems, or UI patterns to follow?
Context: mockup.html defines the visual system: #F8FAFC bg, #FFFFFF cards, #E2E8F0 borders, #0F172A ink, #059669 emerald accents, #2563EB cobalt for active elements, Inter + JetBrains Mono fonts, Tailwind CSS, Lucide icons. Confirm this is the design system.
A. mockup.html visual system is the design system — follow it exactly
B. Different design system or brand guidelines
C. Not yet defined
X. Other (please specify)

[Answer]: A — @mockup.html visual system is the exact design system (#F8FAFC bg, #FFFFFF cards, #E2E8F0 borders, #0F172A ink, #059669 emerald accents, #2563EB cobalt active elements, Inter + JetBrains Mono fonts, Tailwind CSS, Lucide icons).

## Q5. [designer] What device/form factors must be supported?
Context: mockup.html is desktop-first (split-pane 60/40) with mobile-responsive stacked layout. Confirm supported form factors.
A. Desktop primary, mobile responsive (stacked below 900px) — as mockup.html
B. Desktop only
C. Mobile first
D. Not yet defined
X. Other (please specify)

[Answer]: A — Desktop primary (60/40 split-pane) with mobile-responsive stacked layout below 900px, matching @mockup.html.

## Q6. [designer] Are there known accessibility requirements (WCAG level, screen reader support, keyboard-only navigation)?
Context: mockup.html includes focus-visible outlines, ARIA labels, semantic HTML, reduced motion support. Confirm WCAG 2.1 AA.
A. WCAG 2.1 AA — keyboard navigable, ARIA labels, focus indicators, reduced motion — as mockup.html
B. WCAG 2.1 AAA
C. No specific accessibility requirements
D. Not yet defined
X. Other (please specify)

[Answer]: A — WCAG 2.1 AA compliance (keyboard navigable, ARIA labels, focus-visible indicators, reduced motion support), matching @mockup.html.

## Assumptions & Open Questions

- Interactive Citation Highlighting: Clicking an inline citation pill in the Copilot dock must smoothly scroll to and briefly highlight the corresponding slab row or footnote source in the left pane, just as demonstrated in @mockup.html.

## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]: Looks correct
