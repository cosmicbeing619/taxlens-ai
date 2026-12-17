"""The one error vocabulary of the API (BR2.11, Contract 2's Error envelope).

``ApiErrorCode`` is the single source of the ``code`` values; every error
response is ``{code, message, detail?}``. ``ApiException`` carries the HTTP
status a route chose, so the exception handler can render the envelope without
routes building responses by hand.
"""

from __future__ import annotations

from enum import StrEnum


class ApiErrorCode(StrEnum):
    """Every ``code`` the Error envelope can carry."""

    SESSION_ENDED = "SESSION_ENDED"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    MODEL_TIMEOUT = "MODEL_TIMEOUT"
    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    CONFLICT = "CONFLICT"
    EXTRACTION_REFUSED = "EXTRACTION_REFUSED"


class ApiException(Exception):
    """A route-level failure that renders as the Error envelope.

    ``headers`` carries protocol headers such as ``Retry-After``; ``detail``
    is optional and never parsed by the UI (Contract 2).
    """

    def __init__(
        self,
        status_code: int,
        code: ApiErrorCode,
        message: str,
        detail: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.detail = detail
        self.headers = headers
        super().__init__(message)
