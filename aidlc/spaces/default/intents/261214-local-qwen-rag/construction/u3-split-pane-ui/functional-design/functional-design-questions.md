# Functional Design Questions - u3-split-pane-ui

## Q1. [designer] What is the component tree?
A. WorkspaceShell > Navbar (YearStatusControl, UploadDropzone) + left canvas (KpiCards, SimulatorPanel(IncomeSlider, PresetChips, ReconciliationStrip, BracketBar), SlabTable) + CopilotDock (MessageFeed(MessageBubble, ToolCallTrace, CitationPill), SuggestedPrompts, ChatComposer)
B. One giant App component
C. Flat components with no shell
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [developer] How is state managed?
A. Local React state in WorkspaceShell (selected year, filing status, slabs) passed down; per-panel local state (income, chat messages); no global store; TanStack-free plain fetch hooks
B. Redux Toolkit
C. Zustand
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [developer] How does the UI talk to the API?
A. Typed fetch wrapper generated from Contract 2's OpenAPI (openapi-typescript), one hook per endpoint, loading/error states mapped from the Error envelope, income input debounced 150 ms
B. Hand-written fetch with `any` types
C. GraphQL client
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q4. [designer] How does the citation bridge work?
A. CopilotDock raises a callback with target_row; WorkspaceShell passes it to SlabTable, which scrolls the row into view, flashes it 2.2 s and focuses it; reduced motion skips the flash
B. A global DOM query from the pill
C. A router navigation to an anchor
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
