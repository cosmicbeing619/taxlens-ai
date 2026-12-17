"""Shared doubles and sample data for the U2 suite.

No test touches a live model server or the network: the model is a fake
implementing U1's ``ModelClientPort`` and the extraction pipeline is a fake
returning a known outcome or a typed refusal.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any

from u1_extraction.errors import ModelUnavailable, ModelUnavailableReason
from u1_extraction.models import Confidence, FilingStatus, SlabSet, TaxBracket
from u2_api.main import ExtractionOutcome
from u2_api.retrieval import IndexSection

#: The mockup's uploaded-year single brackets (the golden case).
MOCKUP_RATES = [10, 12, 22, 24, 32, 35, 37]
MOCKUP_CAPS: list[float | None] = [12000, 51000, 115000, 220000, 280000, 375000, None]
MOCKUP_PRIOR_CAPS: list[float | None] = [11675, 49625, 111900, 214000, 272400, 364900, None]


def make_slab_set(
    *,
    tax_year: int = 2025,
    filing_status: FilingStatus = FilingStatus.SINGLE,
    deduction: float = 10000.0,
    brackets: Sequence[tuple[float, float, float | None]] | None = None,
    slab_set_id: str | None = None,
    document_id: str = "doc-1",
    deduction_page: int = 1,
) -> SlabSet:
    """Build a valid SlabSet; default: two brackets, 10% then 20%."""
    rows = list(brackets) if brackets is not None else [(10.0, 0.0, 20000.0), (20.0, 20000.0, None)]
    identifier = slab_set_id or f"{document_id}:{tax_year}:{filing_status.value}"
    return SlabSet(
        slab_set_id=identifier,
        tax_year=tax_year,
        filing_status=filing_status,
        currency="USD",
        document_id=document_id,
        standard_deduction=deduction,
        deduction_source_page=deduction_page,
        brackets=[
            TaxBracket(
                bracket_id=f"{identifier}:b{index}",
                rate_pct=rate,
                min_income=lower,
                max_income=upper,
                source_page=1,
                source_table_id=f"{identifier}:t{index}",
            )
            for index, (rate, lower, upper) in enumerate(rows)
        ],
    )


def mockup_slab_set() -> SlabSet:
    """The mockup's uploaded-year set: $120,000 -> $17,760 (14.8%, 22%)."""
    return make_slab_set(
        deduction=15000.0,
        brackets=[
            (rate, MOCKUP_CAPS[i - 1] if i else 0.0, MOCKUP_CAPS[i])
            for i, rate in enumerate(MOCKUP_RATES)
        ],
        slab_set_id="doc-2025:single",
    )


def mockup_prior_set() -> SlabSet:
    """The mockup's prior-year set, for YoY deltas."""
    return make_slab_set(
        tax_year=2024,
        deduction=14600.0,
        brackets=[
            (rate, MOCKUP_PRIOR_CAPS[i - 1] if i else 0.0, MOCKUP_PRIOR_CAPS[i])
            for i, rate in enumerate(MOCKUP_RATES)
        ],
        slab_set_id="doc-2024:single",
    )


# ---------------------------------------------------------------------------
# Model fake
# ---------------------------------------------------------------------------


def text_reply(content: str) -> dict[str, Any]:
    """An OpenAI-compatible reply carrying text."""
    return {"choices": [{"message": {"content": content}}]}


def tool_reply(
    arguments: dict[str, Any] | str,
    *,
    name: str = "calculate_tax",
    call_id: str = "call-1",
    content: str | None = None,
) -> dict[str, Any]:
    """An OpenAI-compatible reply requesting one tool call."""
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return {
        "choices": [
            {
                "message": {
                    "content": content,
                    "tool_calls": [
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {"name": name, "arguments": raw},
                        }
                    ],
                }
            }
        ]
    }


class FakeModelClient:
    """Implements U1's ``ModelClientPort`` from queued replies and vectors."""

    def __init__(self) -> None:
        self.replies: list[dict[str, Any]] = []
        self.errors: list[BaseException] = []
        self.embed_error: BaseException | None = None
        self.embed_fn: Callable[[str], list[float]] | None = None
        self.embedding_model = "fake-embedding-model"
        self.chat_calls: list[dict[str, Any]] = []
        self.embed_calls: list[list[str]] = []

    def chat(
        self,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        self.chat_calls.append(
            {"messages": messages, "response_format": response_format, "tools": tools}
        )
        if self.errors:
            raise self.errors.pop(0)
        if not self.replies:
            raise AssertionError("FakeModelClient has no reply queued")
        return self.replies.pop(0)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.embed_calls.append(list(texts))
        if self.embed_error is not None:
            raise self.embed_error
        if self.embed_fn is not None:
            return [self.embed_fn(text) for text in texts]
        return [[0.0, 0.0, 0.0, 1.0] for _ in texts]


# ---------------------------------------------------------------------------
# Extraction pipeline fake
# ---------------------------------------------------------------------------


def default_outcome(slab_set: SlabSet) -> ExtractionOutcome:
    """A successful upload: one slab set plus rule text to index."""
    return ExtractionOutcome(
        document_id=slab_set.document_id,
        confidence=Confidence.FULL,
        warnings=[],
        slab_sets=[slab_set],
        sections=[
            IndexSection(
                page=1,
                section_title="Single filers",
                text=(
                    "For single filers the standard deduction is $10,000. "
                    "The 10% bracket applies up to $20,000 of taxable income."
                ),
            )
        ],
    )


class FakePipeline:
    """Stands in for U1's parse/extract stages behind the pipeline port."""

    def __init__(
        self,
        outcome: ExtractionOutcome | None = None,
        error: BaseException | None = None,
    ) -> None:
        self.outcome = outcome
        self.error = error
        self.calls: list[tuple[bytes, str, str]] = []

    def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome:
        self.calls.append((data, filename, document_id))
        if self.error is not None:
            raise self.error
        if self.outcome is None:
            raise AssertionError("FakePipeline has no outcome configured")
        return self.outcome


def unavailable(
    reason: ModelUnavailableReason = ModelUnavailableReason.UNREACHABLE,
) -> ModelUnavailable:
    """A typed model error for the error-path tests."""
    return ModelUnavailable(reason, f"the model is {reason.value}")
