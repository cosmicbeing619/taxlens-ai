"""Data model and typed-error behaviour (Contract 1, entities.md)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from u1_extraction.errors import (
    ExtractionRefused,
    ModelUnavailable,
    ModelUnavailableReason,
    PersistenceError,
    RefusalCode,
)
from u1_extraction.models import (
    Confidence,
    ExtractionResult,
    FilingStatus,
    ParsedTable,
    SlabSet,
    TaxBracket,
    TaxDocument,
)


def bracket(**overrides: object) -> TaxBracket:
    values: dict[str, object] = {
        "bracket_id": "b0",
        "rate_pct": 10.0,
        "min_income": 0.0,
        "max_income": 11600.0,
        "source_page": 1,
        "source_table_id": "doc:p1:t0",
    }
    values.update(overrides)
    return TaxBracket.model_validate(values)


def document(**overrides: object) -> TaxDocument:
    values: dict[str, object] = {
        "document_id": "doc",
        "filename": "rev-proc-2025-32.pdf",
        "tax_year": 2025,
        "page_count": 4,
        "table_count": 2,
        "uploaded_at": datetime(2026, 1, 2, tzinfo=UTC),
    }
    values.update(overrides)
    return TaxDocument.model_validate(values)


def test_filing_status_membership_and_values() -> None:
    assert {status.value for status in FilingStatus} == {
        "single",
        "married_joint",
        "married_separate",
        "head_of_household",
    }
    assert FilingStatus("head_of_household") is FilingStatus.HEAD_OF_HOUSEHOLD


def test_tax_bracket_allows_unbounded_final_bracket() -> None:
    assert bracket(max_income=None).max_income is None


def test_tax_bracket_rejects_max_not_above_min() -> None:
    with pytest.raises(ValidationError, match="greater than min_income"):
        bracket(min_income=100.0, max_income=100.0)


def test_tax_bracket_rejects_rate_outside_bounds() -> None:
    with pytest.raises(ValidationError):
        bracket(rate_pct=100.5)
    with pytest.raises(ValidationError):
        bracket(rate_pct=-0.1)


def test_tax_document_enforces_entity_bounds() -> None:
    with pytest.raises(ValidationError):
        document(page_count=0)
    with pytest.raises(ValidationError):
        document(page_count=51)
    with pytest.raises(ValidationError):
        document(tax_year=1899)


def test_slab_set_defaults_currency_and_rejects_negative_deduction() -> None:
    slab_set = SlabSet.model_validate(
        {
            "slab_set_id": "doc:2025:single",
            "tax_year": 2025,
            "filing_status": FilingStatus.SINGLE,
            "document_id": "doc",
            "standard_deduction": 14600.0,
            "deduction_source_page": 2,
            "brackets": [bracket()],
        }
    )
    assert slab_set.currency == "USD"
    with pytest.raises(ValidationError):
        SlabSet.model_validate(
            {
                "slab_set_id": "doc:2025:single",
                "tax_year": 2025,
                "filing_status": FilingStatus.SINGLE,
                "document_id": "doc",
                "standard_deduction": -1.0,
                "deduction_source_page": 2,
                "brackets": [],
            }
        )


def test_extraction_result_defaults_warnings_and_requires_confidence() -> None:
    result = ExtractionResult(
        result_id="r1",
        document_id="doc",
        slab_sets=[],
        confidence=Confidence.FULL,
    )
    assert result.warnings == []
    with pytest.raises(ValidationError):
        ExtractionResult.model_validate(
            {"result_id": "r1", "document_id": "doc", "slab_sets": [], "confidence": "maybe"}
        )


def test_parsed_table_defaults() -> None:
    table = ParsedTable(
        table_id="doc:p1:t0",
        document_id="doc",
        page_number=1,
        table_index=0,
        markdown_text="| a |\n| --- |",
        row_count=1,
    )
    assert table.is_slab_candidate is False
    assert table.detected_status_headings == []


def test_extraction_refused_carries_code_rule_and_message() -> None:
    refusal = ExtractionRefused(
        RefusalCode.INVARIANT_VIOLATION,
        "the final bracket is bounded",
        rule="final bracket unbounded",
    )
    assert refusal.reason_code is RefusalCode.INVARIANT_VIOLATION
    assert refusal.rule == "final bracket unbounded"
    assert refusal.message == "the final bracket is bounded"
    assert "final bracket unbounded" in str(refusal)
    assert refusal.reason_code == "invariant_violation"


def test_extraction_refused_rejects_an_unknown_code() -> None:
    with pytest.raises(ValueError):
        ExtractionRefused("mystery", "boom")


def test_model_unavailable_and_persistence_error_payloads() -> None:
    error = ModelUnavailable(ModelUnavailableReason.TIMEOUT, "the model did not answer")
    assert error.reason_code is ModelUnavailableReason.TIMEOUT
    assert error.message == "the model did not answer"
    assert error.reason_code.value == "timeout"

    persistence = PersistenceError("disk full")
    assert persistence.message == "disk full"
    assert str(persistence) == "disk full"
