"""Models: required fields, enums, Decimal enforcement and the error envelope."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from u1_extraction.models import FilingStatus
from u2_api.errors import ApiErrorCode
from u2_api.models import (
    ApiError,
    CalculationResult,
    ChatRequest,
    Citation,
    ConversationTurn,
    DocumentChunk,
    EmbeddingRecord,
    HistoryItem,
    SimulateRequest,
    TaxBucket,
    ToolCall,
    TurnRole,
    YoYDiff,
)


def bucket(**overrides: object) -> TaxBucket:
    values: dict[str, object] = {
        "calc_id": "calc-1",
        "rate_pct": Decimal("10"),
        "lower": Decimal("0"),
        "upper": Decimal("20000"),
        "in_bucket": Decimal("20000"),
        "owed": Decimal("2000"),
    }
    values.update(overrides)
    return TaxBucket(**values)


def test_money_fields_keep_exact_decimals() -> None:
    result = CalculationResult(
        calc_id="calc-1",
        income=Decimal("120000.00"),
        filing_status=FilingStatus.SINGLE,
        tax_year=2025,
        deduction=Decimal("15000"),
        taxable_income=Decimal("105000"),
        tax=Decimal("17760"),
        effective_rate=Decimal("14.8"),
        marginal_rate=Decimal("22"),
        buckets=[bucket()],
    )
    assert result.tax == Decimal("17760")
    assert result.filing_status is FilingStatus.SINGLE


@pytest.mark.parametrize("field", ["lower", "in_bucket", "owed"])
def test_float_money_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError, match="float"):
        bucket(**{field: 100.0})


def test_negative_money_is_rejected() -> None:
    with pytest.raises(ValidationError):
        bucket(in_bucket=Decimal("-1"))


def test_rate_bounds_are_enforced() -> None:
    with pytest.raises(ValidationError):
        bucket(rate_pct=Decimal("100.5"))


def test_boolean_is_not_money() -> None:
    with pytest.raises(ValidationError):
        bucket(owed=True)


def test_simulate_request_converts_json_float_once() -> None:
    request = SimulateRequest(income=120000.5, filing_status="single")
    assert request.income == Decimal("120000.5")
    assert isinstance(request.income, Decimal)
    assert request.tax_year is None


@pytest.mark.parametrize("income", [-1, 500001])
def test_simulate_request_bounds(income: int) -> None:
    with pytest.raises(ValidationError):
        SimulateRequest(income=income, filing_status="single")


def test_chat_request_allows_four_history_items() -> None:
    request = ChatRequest(
        message="and the year before?",
        history=[HistoryItem(role=TurnRole.USER, content=f"turn {i}") for i in range(4)],
    )
    assert len(request.history) == 4


def test_chat_request_rejects_a_fifth_history_item() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(
            message="too much context",
            history=[HistoryItem(role=TurnRole.USER, content=f"turn {i}") for i in range(5)],
        )


def test_document_chunk_text_is_bounded() -> None:
    with pytest.raises(ValidationError):
        DocumentChunk(
            chunk_id="c1",
            document_id="d1",
            tax_year=2025,
            page=1,
            text="x" * 1201,
        )
    with pytest.raises(ValidationError):
        DocumentChunk(chunk_id="c1", document_id="d1", tax_year=2025, page=0, text="x")


def test_embedding_dimensions_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        EmbeddingRecord(embedding_id="e1", chunk_id="c1", model_name="m", dimensions=0)


def test_conversation_turn_role_and_required_time() -> None:
    turn = ConversationTurn(
        turn_id="t1",
        role=TurnRole.ASSISTANT,
        content="hello",
        created_at=datetime.now(UTC),
        tool_calls=[ToolCall(turn_id="t1", name="calculate_tax", args={"income": 1}, result={})],
    )
    assert turn.role is TurnRole.ASSISTANT
    assert turn.tool_calls[0].name == "calculate_tax"
    with pytest.raises(ValidationError):
        ConversationTurn(turn_id="t2", role="assistant", content="missing time")


def test_yoy_diff_requires_two_distinct_years() -> None:
    with pytest.raises(ValidationError, match="differ"):
        YoYDiff(
            diff_id="d1",
            prior_year=2025,
            uploaded_year=2025,
            filing_status=FilingStatus.SINGLE,
            deduction_delta=Decimal("0"),
        )


def test_citation_page_is_one_based() -> None:
    with pytest.raises(ValidationError):
        Citation(citation_id="c1", turn_id="t1", doc_year=2025, page=0)


def test_api_error_envelope_drops_absent_detail() -> None:
    error = ApiError(code=ApiErrorCode.VALIDATION_ERROR, message="bad request")
    assert error.model_dump(mode="json", exclude_none=True) == {
        "code": "VALIDATION_ERROR",
        "message": "bad request",
    }
    with_detail = ApiError(code=ApiErrorCode.NOT_FOUND, message="missing", detail="tax year 2024")
    assert with_detail.model_dump(mode="json")["code"] == "NOT_FOUND"


def test_error_codes_are_the_contract_values() -> None:
    assert {code.value for code in ApiErrorCode} == {
        "SESSION_ENDED",
        "MODEL_UNAVAILABLE",
        "MODEL_TIMEOUT",
        "PERSISTENCE_ERROR",
        "VALIDATION_ERROR",
        "NOT_FOUND",
        "TOO_MANY_REQUESTS",
        "PAYLOAD_TOO_LARGE",
        "CONFLICT",
        "EXTRACTION_REFUSED",
    }
