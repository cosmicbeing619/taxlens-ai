# Domain Design Questions

## Q1. [architect] Where should the session lifecycle live?
Context: The startup wipe, browser-session wipe, two-year FIFO eviction, and tab tracking cut across the store, the API routes, and the web shell. Where they live decides which component owns upload order and deletion, and how much new structure the fix adds to the existing three packages.

A. Extend the existing Store component with wipe and evict operations, called from the API routes (fewest new parts)
B. Add a dedicated SessionLifecycle component in the API package that owns the wipe, FIFO order, tab registry, and in-flight guard, calling primitive delete/wipe operations on the Store (clearer ownership, more code)
X. Other (please specify)

[Answer]: A

## Q2. [architect] How should the app know the last tab has closed?
Context: The requirements settle the outcome — only the last tab/window closing wipes, a refresh does not — but not the detection mechanism. A tab that crashes without a close event is the hard case for every option.

A. Client-side only: tabs share a count (for example via localStorage or BroadcastChannel), and the last tab sends the reset on pagehide; a crash that skips pagehide can leave the count stale until the next load or backend restart
B. Server-side registry: each tab registers on load and heartbeats, and the server wipes when the registry empties or expires, with a grace period so a refresh re-registering the same tab keeps the data (more robust, more moving parts)
X. Other (please specify)

[Answer]: A

## Q3. [developer] How completely should a wipe empty the store file?
Context: The requirements settle the outcome — deleted documents, chunks, and embeddings must not be recoverable from the SQLite file itself, including its WAL — but not the method. A session wipe happens while the server keeps running, which constrains the choice.

A. Recreate the store file on every wipe (close, remove the database and WAL files, re-create the schema); strongest guarantee, but a runtime session wipe must re-open the store safely
B. Empty in place: secure-delete mode on, delete the rows, VACUUM, and truncate the WAL checkpoint, keeping the same open store (same not-recoverable outcome when done completely, less disruption at runtime)
X. Other (please specify)

[Answer]: B
