"""End-to-end US1.1 and US2.1 flows with the fake model and in-memory port."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

import pytest

from u1_extraction.errors import ExtractionRefused, ModelUnavailable, ModelUnavailableReason
from u1_extraction.extractor import SlabExtractor
from u1_extraction.models import Confidence, FilingStatus, SlabSet
from u1_extraction.parser import PageContent, PdfPreParser

from .helpers import (
    VALID_REPLY,
    FakeModelClient,
    MemoryPersistence,
    model_reply,
    page_reader_for,
    sample_pages,
    tiny_pdf,
)


def parsed_document(pages: list[PageContent] | None = None) -> Any:
    return PdfPreParser(page_reader=page_reader_for(pages or sample_pages())).parse(
        "rev-proc.pdf", "doc", uploaded_at=datetime(2026, 1, 2, tzinfo=UTC)
    )


def test_us11_and_us21_end_to_end(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    parsed = parsed_document()
    assert parsed.document.tax_year == 2025
    assert parsed.document.page_count == 1
    assert parsed.document.table_count == 2

    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed)

    assert result.confidence is Confidence.FULL
    assert {slab.filing_status for slab in result.slab_sets} == {
        FilingStatus.SINGLE,
        FilingStatus.MARRIED_JOINT,
    }
    for slab in memory_persistence.list_slab_sets():
        assert slab.document_id == "doc"
        assert slab.tax_year == 2025
        assert slab.brackets
        for bracket in slab.brackets:
            assert bracket.source_page == 1
            assert bracket.source_table_id.startswith("doc:p1:")


def test_us11_refusal_never_calls_the_model_or_persists(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    empty_page = [PageContent(page_number=1, tables=(), text="Tax year 2025")]
    with pytest.raises(ExtractionRefused) as raised:
        parsed_document(empty_page)
    assert raised.value.reason_code.value == "no_tables"
    assert fake_model_client.calls == []
    assert memory_persistence.slab_sets == {}
    assert memory_persistence.documents == {}


def test_us11_partial_confidence_when_candidate_pages_are_capped(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    pages = []
    for page_number in range(1, 9):
        pages.append(
            PageContent(
                page_number=page_number,
                tables=(
                    [
                        ["If Taxable Income Is:", "The Tax Is:"],
                        [
                            f"Over ${page_number * 1000} but not over ${page_number * 1000 + 999}",
                            "10% of the amount over 0",
                        ],
                    ],
                ),
                text="Tax year 2025",
            )
        )
    parsed = parsed_document(pages)
    assert parsed.warnings and "candidate page cap" in parsed.warnings[0]

    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed)
    assert result.confidence is Confidence.PARTIAL
    assert result.warnings == parsed.warnings


def test_us21_a_second_extraction_replaces_the_first(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    parsed = parsed_document()
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    SlabExtractor(fake_model_client, memory_persistence).extract(parsed)
    first = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert first is not None

    changed = copy.deepcopy(VALID_REPLY)
    changed["slab_sets"][0]["brackets"][0]["max_income"] = 12000
    changed["slab_sets"][0]["brackets"][1]["min_income"] = 12000
    fake_model_client.replies = [model_reply(changed)]
    SlabExtractor(fake_model_client, memory_persistence).extract(parsed)

    second = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert second is not None
    assert second.brackets[0].max_income == 12000
    assert second.slab_set_id == first.slab_set_id
    assert len(memory_persistence.list_slab_sets()) == 2


def test_us21_a_refusal_keeps_the_previous_set(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    older = SlabSet(
        slab_set_id="older",
        tax_year=2025,
        filing_status=FilingStatus.SINGLE,
        document_id="doc",
        standard_deduction=1,
        deduction_source_page=1,
        brackets=[],
    )
    memory_persistence.save_slab_set(older)
    single_set = {
        "filing_status": "single",
        "standard_deduction": 14600,
        "brackets": [
            {"rate_pct": 10, "min_income": 0, "max_income": 11600},
            {"rate_pct": 12, "min_income": 11600, "max_income": 47150},
            {"rate_pct": 22, "min_income": 47150, "max_income": None},
        ],
    }
    duplicate = {"slab_sets": [copy.deepcopy(single_set), copy.deepcopy(single_set)]}
    bad = model_reply(duplicate)
    fake_model_client.replies = [bad, bad]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed_document())
    assert raised.value.rule == "duplicate filing status"
    kept = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert kept is not None
    assert kept.slab_set_id == "older"


def test_model_unavailable_leaves_nothing_persisted(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.errors = [
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "slow"),
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "still slow"),
    ]
    with pytest.raises(ModelUnavailable):
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed_document())
    assert memory_persistence.documents == {}
    assert memory_persistence.slab_sets == {}


def test_a_real_pdf_runs_the_whole_pipeline(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    parsed = PdfPreParser().parse(tiny_pdf(), "tiny")
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed)
    assert result.document_id == "tiny"
    assert result.confidence is Confidence.FULL
    assert memory_persistence.get_slabs(2025, FilingStatus.SINGLE) is not None
    assert memory_persistence.get_slabs(2025, FilingStatus.MARRIED_JOINT) is not None
