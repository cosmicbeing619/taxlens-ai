# NFR Design Questions - u3-split-pane-ui

## Q1. [architect] Performance approach for the UI?
A. Memoized panels, CSS-only bracket bar, debounced slider, no chart library, code-split the dock
B. Heavy chart library with animations
C. No optimization
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q2. [security engineer] Frontend defense layers?
A. Text-only rendering of untrusted content, CSP, no secrets, client validation mirroring the server, error messages as text
B. Sanitize with a rich HTML renderer
C. None
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Q3. [architect] Logical component boundaries in the browser?
A. WorkspaceShell (state + layout) > panels (pure render) > API client (single-flight); failure domains per panel with one error boundary per panel
B. One big component
C. Per-page boundaries
D. Not yet defined
X. Other (please specify)

[Answer]: A (AI-selected under autonomous construction - confirm at checkpoint)

## Assumptions & Open Questions

None.
