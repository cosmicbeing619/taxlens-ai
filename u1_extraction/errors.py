"""Typed errors of the extraction pipeline (Contract 1).

Every refusal carries exactly one of the five reason codes (BR1.7) and a
human message naming what failed and the next action. ``ModelUnavailable``
and ``PersistenceError`` are the other two typed errors U1 raises or lets
through from a port implementation.
"""

from __future__ import annotations

from enum import StrEnum


class RefusalCode(StrEnum):
    """The five refusal codes of BR1.7."""

    CORRUPT_PDF = "corrupt_pdf"
    ENCRYPTED_PDF = "encrypted_pdf"
    NO_TABLES = "no_tables"
    UNKNOWN_YEAR = "unknown_year"
    INVARIANT_VIOLATION = "invariant_violation"


class ModelUnavailableReason(StrEnum):
    """Why the model port could not answer (Contract 3 error semantics)."""

    UNREACHABLE = "unreachable"
    MISSING_MODEL = "missing_model"
    TIMEOUT = "timeout"


class ExtractionRefused(Exception):
    """A typed refusal: nothing was persisted.

    ``rule`` names the violated business rule or field when the refusal came
    from validation (``invariant_violation``).
    """

    def __init__(
        self,
        reason_code: RefusalCode | str,
        message: str,
        rule: str | None = None,
    ) -> None:
        self.reason_code = RefusalCode(reason_code)
        self.rule = rule
        self.message = message
        super().__init__(message)

    def __str__(self) -> str:
        if self.rule:
            return f"[{self.reason_code.value}] {self.rule}: {self.message}"
        return f"[{self.reason_code.value}] {self.message}"


class ModelUnavailable(Exception):
    """The local model server could not serve the call."""

    def __init__(self, reason_code: ModelUnavailableReason | str, message: str) -> None:
        self.reason_code = ModelUnavailableReason(reason_code)
        self.message = message
        super().__init__(message)


class PersistenceError(Exception):
    """The persistence port failed; the previous state is unchanged."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)
