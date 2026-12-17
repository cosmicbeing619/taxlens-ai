"""Shared domain models (Contract 1).

U2 imports these models and never redefines them. All money values are
floats in US dollars; ``max_income`` is ``None`` only for the unbounded final
bracket. Every model ignores unknown fields so an additive v1 change stays
compatible with older consumers.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_TAX_YEAR = 1900
MAX_TAX_YEAR = 2100
MAX_PAGE_COUNT = 50


class FilingStatus(StrEnum):
    """The four US federal filing statuses, spelled as Contract 1 spells them."""

    SINGLE = "single"
    MARRIED_JOINT = "married_joint"
    MARRIED_SEPARATE = "married_separate"
    HEAD_OF_HOUSEHOLD = "head_of_household"


class Confidence(StrEnum):
    """Whether an extraction covered everything the document appeared to contain."""

    FULL = "full"
    PARTIAL = "partial"


class _ContractModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class TaxDocument(_ContractModel):
    """An ingested tax PDF and its provenance."""

    document_id: str = Field(min_length=1)
    filename: str = Field(min_length=1)
    tax_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    page_count: int = Field(ge=1, le=MAX_PAGE_COUNT)
    table_count: int = Field(ge=0)
    uploaded_at: datetime


class TaxBracket(_ContractModel):
    """One ordered tax bracket inside a slab set."""

    bracket_id: str = Field(min_length=1)
    rate_pct: float = Field(ge=0, le=100)
    min_income: float = Field(ge=0)
    max_income: float | None = None
    source_page: int = Field(ge=1)
    source_table_id: str = Field(min_length=1)

    @field_validator("max_income")
    @classmethod
    def _max_income_above_min(cls, value: float | None, info: object) -> float | None:
        """``max_income``, when present, is strictly greater than ``min_income``."""
        data = getattr(info, "data", {})
        min_income = data.get("min_income")
        if value is not None and min_income is not None and value <= min_income:
            msg = f"max_income ({value}) must be greater than min_income ({min_income})"
            raise ValueError(msg)
        return value


class SlabSet(_ContractModel):
    """The normalized tax slabs for one filing status of one tax year.

    Unique on ``(tax_year, filing_status)``: a newer extraction replaces the
    older one, so the single-set lookup stays unambiguous.
    """

    slab_set_id: str = Field(min_length=1)
    tax_year: int = Field(ge=MIN_TAX_YEAR, le=MAX_TAX_YEAR)
    filing_status: FilingStatus
    currency: str = Field(default="USD", min_length=3, max_length=3)
    document_id: str = Field(min_length=1)
    standard_deduction: float = Field(ge=0)
    deduction_source_page: int = Field(ge=1)
    brackets: list[TaxBracket] = Field(default_factory=list)


class ExtractionResult(_ContractModel):
    """The successful return of one extraction (Contract 1's shared type).

    A refusal is never a field here: it surfaces as the typed
    :class:`~u1_extraction.errors.ExtractionRefused` error.
    """

    result_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    slab_sets: list[SlabSet] = Field(default_factory=list)
    confidence: Confidence
    warnings: list[str] = Field(default_factory=list)


class ParsedTable(_ContractModel):
    """A table extracted deterministically from one page, as clean Markdown.

    A working entity of the parser: it is not persisted beyond the run.
    ``detected_status_headings`` holds the filing-status names recognized in
    the page's headings.
    """

    table_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    table_index: int = Field(ge=0)
    markdown_text: str
    row_count: int = Field(ge=0)
    is_slab_candidate: bool = False
    detected_status_headings: list[FilingStatus] = Field(default_factory=list)
