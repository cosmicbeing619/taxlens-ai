"""Entities and DTOs of U2 (source: entities.md + Contract 2).

Money is always :class:`decimal.Decimal` inside the domain: the ``Money``
annotation refuses a ``float`` outright (BR2.1), while request DTOs accept a
JSON number at the HTTP boundary and convert it once with
``Decimal(str(value))``. ``FilingStatus``, ``SlabSet`` and the other shared
types are U1's (Contract 1) and are imported, never redefined.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    model_validator,
)

from u1_extraction.models import (
    MAX_TAX_YEAR,
    MIN_TAX_YEAR,
    Confidence,
    FilingStatus,
    SlabSet,
)

from .errors import ApiErrorCode

#: The most a chunk may hold (entities.md's chunk bound).
MAX_CHUNK_CHARS = 1200


def _decimal_no_float(value: object) -> Decimal:
    """Convert int/str/Decimal, refusing ``float`` (BR2.1)."""
    if isinstance(value, bool):
        raise ValueError("a boolean is not a money value")
    if isinstance(value, float):
        raise ValueError(
            "floats are not allowed in money fields; pass Decimal, int or a numeric string"
        )
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        return Decimal(value)
    raise ValueError(f"unsupported money type {type(value).__name__}")


def _decimal_from_boundary(value: object) -> Decimal:
    """Convert a JSON number at the HTTP boundary, once, without float math."""
    if isinstance(value, bool):
        raise ValueError("a boolean is not a money value")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float, str)):
        return Decimal(str(value))
    raise ValueError(f"unsupported money type {type(value).__name__}")


#: A domain money value: Decimal, int or numeric string; never a float.
Money = Annotated[Decimal, BeforeValidator(_decimal_no_float)]
#: A money value arriving from JSON, where 120000.0 is a float by nature.
InputMoney = Annotated[Decimal, BeforeValidator(_decimal_from_boundary)]
#: A money value leaving as JSON: a number, the one display conversion (BR2.1).
DisplayMoney = Annotated[
    Decimal, PlainSerializer(lambda value: float(value), return_type=float, when_used="json")
]


class _Model(BaseModel):
    """Base for every model: additive v1 changes stay compatible."""

    model_config = ConfigDict(extra="ignore")


class TurnRole(StrEnum):
    """Who authored a conversation turn."""

    USER = "user"
    ASSISTANT = "assistant"


# ---------------------------------------------------------------------------
# Domain entities
# ---------------------------------------------------------------------------


class TaxBucket(_Model):
    """The part of the taxable income that falls inside one bracket."""

    calc_id: str = Field(min_length=1)
    rate_pct: Money = Field(ge=0, le=100)
    lower: Money = Field(ge=0)
    upper: Money | None = None
    in_bucket: Money = Field(ge=0)
    owed: Money = Field(ge=0)


class CalculationResult(_Model):
    """One deterministic tax computation for an income, status and year."""

    calc_id: str = Field(min_length=1)
    income: Money = Field(ge=0)
    filing_status: FilingStatus
    tax_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    deduction: Money = Field(ge=0)
    taxable_income: Money = Field(ge=0)
    tax: Money = Field(ge=0)
    effective_rate: Money = Field(ge=0, le=100)
    marginal_rate: Money = Field(ge=0, le=100)
    buckets: list[TaxBucket] = Field(default_factory=list)


class BracketDelta(_Model):
    """One rate's threshold movement between the two years."""

    diff_id: str = Field(min_length=1)
    rate_pct: Money = Field(ge=0, le=100)
    threshold_delta: Decimal


class YoYDiff(_Model):
    """Threshold and deduction deltas between exactly two years."""

    diff_id: str = Field(min_length=1)
    prior_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    uploaded_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    filing_status: FilingStatus
    deduction_delta: Decimal
    brackets: list[BracketDelta] = Field(default_factory=list)

    @model_validator(mode="after")
    def _two_distinct_years(self) -> YoYDiff:
        if self.prior_year == self.uploaded_year:
            raise ValueError("prior_year and uploaded_year must differ")
        return self


class DocumentChunk(_Model):
    """A retrievable piece of rule or footnote text with provenance."""

    chunk_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    tax_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    page: int = Field(ge=1)
    section_title: str | None = None
    text: str = Field(min_length=1, max_length=MAX_CHUNK_CHARS)


class EmbeddingRecord(_Model):
    """The vector for one chunk from the configured local embedding model."""

    embedding_id: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    dimensions: int = Field(ge=1)


class ToolCall(_Model):
    """One recorded model tool invocation."""

    turn_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    args: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)


class ConversationTurn(_Model):
    """One message in the copilot conversation."""

    turn_id: str = Field(min_length=1)
    role: TurnRole
    content: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    created_at: datetime


class Citation(_Model):
    """A pointer from an assistant claim to its source."""

    citation_id: str = Field(min_length=1)
    turn_id: str = Field(min_length=1)
    doc_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    page: int = Field(ge=1)
    target_row: str | None = None
    chunk_id: str | None = None


class ApiError(_Model):
    """The one error envelope every endpoint returns (BR2.11)."""

    code: ApiErrorCode
    message: str = Field(min_length=1)
    detail: str | None = None


# ---------------------------------------------------------------------------
# Contract 2 DTOs
# ---------------------------------------------------------------------------


class SimulateRequest(_Model):
    """POST /simulate body: an income, a status and an optional year."""

    income: InputMoney = Field(ge=0, le=500_000)
    filing_status: FilingStatus
    tax_year: int | None = Field(default=None, ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)


class BucketOut(_Model):
    """One bracket row of the simulate response."""

    rate_pct: DisplayMoney
    in_bucket: DisplayMoney
    owed: DisplayMoney


class SimulateResponse(_Model):
    """POST /simulate result (Contract 2 names)."""

    tax: DisplayMoney
    effective_rate: DisplayMoney
    marginal_rate: DisplayMoney
    taxable_income: DisplayMoney
    deduction: DisplayMoney
    buckets: list[BucketOut] = Field(default_factory=list)


class HistoryItem(_Model):
    """One seed turn a client may send with a chat request."""

    role: TurnRole
    content: str


class ChatRequest(_Model):
    """POST /chat body: the question plus at most four seed turns (BR2.10).

    The optional context fields carry the workspace's current selections
    (filing status, tax year, income) so questions that leave them
    implicit ("What if I earn $210,000?") can be answered from the
    calculator instead of abstaining.
    """

    message: str = Field(min_length=1)
    history: list[HistoryItem] = Field(default_factory=list, max_length=4)
    filing_status: FilingStatus | None = None
    tax_year: int | None = Field(default=None, ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    income: InputMoney | None = Field(default=None, ge=0, le=500_000)


class CitationOut(_Model):
    """One citation of a chat answer."""

    doc_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    page: int = Field(ge=1)
    target_row: str | None = None


class ToolCallOut(_Model):
    """One tool invocation the UI renders (NFR6.7)."""

    name: str
    args: dict[str, Any]
    result: dict[str, Any]


class ChatResponse(_Model):
    """POST /chat result."""

    answer: str
    citations: list[CitationOut] = Field(default_factory=list)
    tool_calls: list[ToolCallOut] = Field(default_factory=list)


class BracketDeltaOut(_Model):
    """One bracket row of the diff response."""

    rate_pct: DisplayMoney
    threshold_delta: DisplayMoney


class DiffResponse(_Model):
    """GET /diff result."""

    deduction_delta: DisplayMoney
    brackets: list[BracketDeltaOut] = Field(default_factory=list)


class SessionRegisterRequest(_Model):
    """POST /session/register|heartbeat body: the registering tab, if named."""

    tab_id: str | None = None


class SessionStatusResponse(_Model):
    """Session lifecycle acknowledgement (registration, pending wipe, reset)."""

    status: str
    pending_wipe: bool = False


class ExtractionAccepted(_Model):
    """POST /documents success body."""

    document_id: str
    confidence: Confidence
    warnings: list[str] = Field(default_factory=list)
    slab_sets: list[SlabSet] = Field(default_factory=list)


__all__ = [
    "MAX_CHUNK_CHARS",
    "ApiError",
    "BracketDelta",
    "BracketDeltaOut",
    "BucketOut",
    "CalculationResult",
    "ChatRequest",
    "ChatResponse",
    "Citation",
    "CitationOut",
    "ConversationTurn",
    "DiffResponse",
    "DisplayMoney",
    "DocumentChunk",
    "EmbeddingRecord",
    "ExtractionAccepted",
    "HistoryItem",
    "InputMoney",
    "Money",
    "SessionRegisterRequest",
    "SessionStatusResponse",
    "SimulateRequest",
    "SimulateResponse",
    "TaxBucket",
    "ToolCall",
    "ToolCallOut",
    "TurnRole",
    "YoYDiff",
]
