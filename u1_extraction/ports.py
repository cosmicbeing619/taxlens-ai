"""Ports U1 consumes; U2 supplies the implementations (Contract 1).

The Protocols are structural: U2's SQLite repository and Ollama client need
no inheritance from U1. Timeout and error semantics are part of the contract:

- ``ModelClientPort.chat`` has a 60 s budget and ``embed`` a 30 s budget
  (:data:`CHAT_TIMEOUT_SECONDS`, :data:`EMBED_TIMEOUT_SECONDS`).
- The model client raises :class:`~u1_extraction.errors.ModelUnavailable`
  with ``reason_code`` ``unreachable``, ``missing_model`` or ``timeout``; the
  extractor retries once on ``timeout`` or ``unreachable``.
- The persistence port raises
  :class:`~u1_extraction.errors.PersistenceError` and never retries: a
  ``save_slab_set`` either replaces the set for ``(tax_year, filing_status)``
  atomically or changes nothing.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from .models import FilingStatus, SlabSet, TaxDocument

#: Budget for one chat completion, in seconds (Contract 1).
CHAT_TIMEOUT_SECONDS = 60.0
#: Budget for one embedding call, in seconds (Contract 1).
EMBED_TIMEOUT_SECONDS = 30.0


@runtime_checkable
class PersistencePort(Protocol):
    """Storage U1 writes through; U2 owns the SQLite implementation."""

    def save_document(self, doc: TaxDocument) -> None:
        """Store the ingested document, raising ``PersistenceError`` on failure."""
        ...

    def save_slab_set(self, slabs: SlabSet) -> None:
        """Atomically insert or replace the set for its year and status.

        Raises ``PersistenceError``; on failure the previous set remains.
        """
        ...

    def get_slabs(self, tax_year: int, filing_status: FilingStatus) -> SlabSet | None:
        """Return the single persisted set for the year and status, if any."""
        ...

    def list_slab_sets(self) -> list[SlabSet]:
        """Return every persisted slab set."""
        ...


@runtime_checkable
class ModelClientPort(Protocol):
    """The local model server; U2 owns the Ollama-backed implementation."""

    def chat(
        self,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Return one OpenAI-compatible completion within 60 s.

        Raises ``ModelUnavailable`` (``unreachable``, ``missing_model`` or
        ``timeout``).
        """
        ...

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per text within 30 s.

        Raises ``ModelUnavailable``.
        """
        ...
