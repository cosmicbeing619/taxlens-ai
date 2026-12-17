# Units Generation Questions

## Q1. [architect] How should the work be split into units?
Context: The design touches the three existing packages: the extraction library (parser/extractor fixes), the API service (configuration, startup/session wipe, two-year eviction, reset endpoints), and the web workspace (tab registry, Load Sample removal, retained-pair compare). The split decides what can be built and tested independently.

A. Reuse the three existing package units: U1 extraction library fixes, U2 API service lifecycle and configuration, U3 web workspace lifecycle UI
B. One single unit spanning all three packages
C. Three package units plus a fourth unit holding only the backend lifecycle work (wipe, FIFO, reset) separate from the U2 model/configuration fixes
X. Other (please specify)

[Answer]:A

## Q2. [architect] What deployment model do the units assume?
Context: The team has affirmed a local-only app started by a single command (`make up`) with no cloud environments. The units either confirm that shape or propose deploying pieces independently.

A. Monolithic local deployment: every unit is embedded in the existing single-command local app exactly as today
B. Independent deployment per unit, each with its own runtime or release path
X. Other (please specify)

[Answer]:A

## Q3. [delivery lead] Should the units be strictly sequential, or parallel-ready?
Context: Dependencies follow what each unit's code and tests actually need. A duplicate-year refusal in the API needs the parser's year first, and the web tab registry needs the API's reset endpoints to exist. Strict sequencing is simpler to reason about; a parallel-ready split records only real edges and lets independent pieces move at once.

A. Strict order only: extraction fixes, then API lifecycle, then web lifecycle, with no parallelism assumed
B. Parallel-ready DAG: record only true dependencies (API depends on extraction library, web depends on API contract), so units with no edge between them may proceed concurrently
X. Other (please specify)

[Answer]:A
