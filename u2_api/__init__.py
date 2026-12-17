"""TaxLens AI tax/RAG API (U2).

The package implements Contract 2 (the REST surface U3 consumes) on top of
U1's shared schema (Contract 1): a deterministic Decimal tax engine, hybrid
retrieval over document chunks, a grounded copilot with a bounded tool loop,
and a SQLite + FTS5 + sqlite-vec store.

Only the configured local model endpoint is ever contacted (BR2.12); nothing
in this package emits telemetry.
"""

from __future__ import annotations

__all__ = ["__version__"]

__version__ = "0.1.0"
