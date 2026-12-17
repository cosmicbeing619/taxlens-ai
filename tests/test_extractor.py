"""Extraction: prompt, schema, repair retry, invariants, confidence, persistence."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from typing import Any

import pytest

from u1_extraction.errors import (
    ExtractionRefused,
    ModelUnavailable,
    ModelUnavailableReason,
    PersistenceError,
)
from u1_extraction.extractor import (
    RESPONSE_FORMAT,
    SlabExtractor,
    build_messages,
)
from u1_extraction.models import Confidence, FilingStatus, SlabSet
from u1_extraction.parser import PageContent, ParseResult, PdfPreParser

from .helpers import (
    SAMPLE_BRACKET_GRID,
    SAMPLE_DEDUCTION_GRID,
    VALID_REPLY,
    FakeModelClient,
    MemoryPersistence,
    model_reply,
    page_reader_for,
    sample_pages,
)


def parsed(pages: list[PageContent] | None = None) -> ParseResult:
    return PdfPreParser(page_reader=page_reader_for(pages or sample_pages())).parse(
        "rev-proc.pdf", "doc", uploaded_at=datetime(2026, 1, 2, tzinfo=UTC)
    )


def parsed_single() -> ParseResult:
    """Sample pages whose bracket grid carries a TABLE heading for Single."""
    pages = [
        PageContent(
            page_number=1,
            tables=(SAMPLE_BRACKET_GRID,),
            text="Tax year 2025\nTABLE 1 - Section 1(j)(2)(A) - Single\n",
        ),
        PageContent(page_number=2, tables=(SAMPLE_DEDUCTION_GRID,), text=""),
    ]
    return parsed(pages)


def reply_with(**changes: Any) -> dict[str, Any]:
    payload = copy.deepcopy(VALID_REPLY)
    payload["slab_sets"][0].update(changes)
    return model_reply(payload)


def single_brackets(*brackets: dict[str, Any]) -> dict[str, Any]:
    return {
        "slab_sets": [
            {"filing_status": "single", "standard_deduction": 14600, "brackets": list(brackets)}
        ]
    }


def test_happy_path_persists_and_returns_full_confidence(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(
        parsed(), result_id="result-1"
    )
    assert result.result_id == "result-1"
    assert result.document_id == "doc"
    assert result.confidence is Confidence.FULL
    assert result.warnings == []
    assert {slab.filing_status for slab in result.slab_sets} == {
        FilingStatus.SINGLE,
        FilingStatus.MARRIED_JOINT,
    }
    single = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert single is not None
    assert single.standard_deduction == 14600
    assert single.deduction_source_page == 1
    assert single.brackets[-1].max_income is None
    assert all(bracket.source_page == 1 for bracket in single.brackets)
    assert all(bracket.source_table_id for bracket in single.brackets)
    assert memory_persistence.documents["doc"].filename == "rev-proc.pdf"


def test_prompt_carries_tables_and_schema_only(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    call = fake_model_client.calls[0]
    prompt = json.dumps(call["messages"])
    assert "If Taxable Income Is" in prompt
    assert "slab_sets" in prompt
    # The document's own year travels with the tables; page prose and the
    # filename do not (BR1.10).
    assert "Tax year 2025" in prompt
    assert "rev-proc.pdf" not in prompt
    assert call["tools"] is None
    assert call["response_format"] == RESPONSE_FORMAT
    assert call["response_format"]["json_schema"]["name"] == "slab_sets"


def test_prompt_merges_a_status_split_across_pages() -> None:
    mfj_head = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $24,800", "10% of the taxable income"],
        ["Over $24,800 but not over $100,800", "2,480 plus 12% of the excess"],
    ]
    mfj_tail = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $100,800 but not over $211,400", "11,600 plus 22% of the excess"],
        ["Over $211,400", "35,932 plus 24% of the excess"],
    ]
    hoh = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $17,700", "10% of the taxable income"],
        ["Over $17,700", "1,770 plus 12% of the excess"],
    ]
    estates = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $3,300", "10% of the taxable income"],
        ["Over $3,300", "330 plus 24% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(mfj_head,),
            text=(
                "For taxable years beginning in 2026\n"
                "TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns"
            ),
        ),
        PageContent(page_number=2, tables=(mfj_tail,), text=""),
        PageContent(
            page_number=3,
            tables=(hoh,),
            text="TABLE 2 - Section 1(j)(2)(B) - Heads of Households",
        ),
        PageContent(
            page_number=4,
            tables=(estates,),
            text="TABLE 5 - Section 1(j)(2)(E) - Estates and Trusts",
        ),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    prompt = build_messages(parsed)[1]["content"]
    assert "RATE TABLE 1: married joint (tax year 2026)" in prompt
    assert "RATE TABLE 2: head of household (tax year 2026)" in prompt
    assert "RATE TABLE 3" not in prompt
    # Both fragments of the joint table are present, in order, with no repeat.
    assert prompt.count("0 | 24800 | 10") == 1
    assert "24800 | 100800 | 12" in prompt
    assert "100800 | 211400 | 22" in prompt
    # The estates-and-trusts table is not a filing status and is left out.
    assert "3300" not in prompt


def test_prompt_merges_one_block_per_status_when_a_status_reappears() -> None:
    single_head = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $11,600", "10% of the taxable income"],
    ]
    joint = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $23,200", "10% of the taxable income"],
    ]
    single_tail = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $11,600", "1,160 plus 12% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(single_head,),
            text=(
                "For taxable years beginning in 2026\n"
                "TABLE 3 - Section 1(j)(2)(C) - Unmarried Individuals (other than "
                "Surviving Spouses and Heads of Households)"
            ),
        ),
        PageContent(
            page_number=2,
            tables=(joint,),
            text="TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns",
        ),
        PageContent(
            page_number=3,
            tables=(single_tail,),
            text="TABLE 3 - Section 1(j)(2)(C) - Unmarried Individuals",
        ),
    ]
    parsed_result = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    prompt = build_messages(parsed_result)[1]["content"]
    assert prompt.count("RATE TABLE 1: single (tax year 2026)") == 1
    assert prompt.count("RATE TABLE 2: married joint (tax year 2026)") == 1
    assert "RATE TABLE 3" not in prompt
    # Both single fragments are in the one single block, in document order.
    assert "0 | 11600 | 10" in prompt
    assert "11600 |  | 12" in prompt


def test_rows_after_the_unbounded_bracket_are_not_merged_into_the_slab_set(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    """A second table restarting at 0 after a status's unbounded final
    bracket (an estates-and-trusts table misgrouped under that status) must
    not enter the prompt or the reconciled brackets, where it would refuse
    the document as non-contiguous."""
    complete = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $11,600", "10% of the taxable income"],
        ["Over $11,600 but not over $47,150", "1,160 plus 12% of the excess"],
        ["Over $47,150", "5,426 plus 22% of the excess"],
    ]
    restart = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $3,100", "10% of the taxable income"],
        ["Over $3,100", "310 plus 24% of the excess"],
    ]
    heading = "TABLE 4 - Section 1(j)(2)(D) - Married Individuals Filing " "Separate Returns\n"
    pages = [
        PageContent(
            page_number=1,
            tables=(complete, restart),
            text=(
                "For taxable years beginning in 2024\n"
                + heading
                + "Not over $11,600 10% of the taxable income\n"
                + heading
                + "Not over $3,100 10% of the taxable income\n"
            ),
        )
    ]
    parsed_result = parsed(pages)
    prompt = build_messages(parsed_result)[1]["content"]
    assert "RATE TABLE 1: married separate (tax year 2024)" in prompt
    assert "| 47150 |  | 22 |" in prompt
    assert "3100" not in prompt

    fake_model_client.replies = [
        model_reply(
            {
                "slab_sets": [
                    {
                        "filing_status": "married_separate",
                        "standard_deduction": 14600,
                        "brackets": [
                            {"rate_pct": 10, "min_income": 0, "max_income": 11600},
                            {"rate_pct": 12, "min_income": 11600, "max_income": 47150},
                            {"rate_pct": 22, "min_income": 47150, "max_income": None},
                        ],
                    }
                ]
            }
        )
    ]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_result)
    assert len(result.slab_sets) == 1
    assert [bracket.rate_pct for bracket in result.slab_sets[0].brackets] == [10, 12, 22]


def test_build_messages_is_deterministic() -> None:
    first = build_messages(parsed())
    second = build_messages(parsed())
    assert first == second
    assert [message["role"] for message in first] == ["system", "user"]


def test_non_contiguous_brackets_are_reconciled_to_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    bad = model_reply(single_brackets({"rate_pct": 10, "min_income": 100, "max_income": 200}))
    fake_model_client.replies = [bad]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    single = result.slab_sets[0]
    assert [(b.rate_pct, b.min_income, b.max_income) for b in single.brackets] == [
        (10.0, 0.0, 11600.0),
        (12.0, 11600.0, 47150.0),
        (22.0, 47150.0, None),
    ]
    assert any("taken from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL
    assert memory_persistence.slab_sets != {}


def test_deduction_prefers_the_documents_year_section(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    older = [
        ["Filing Status", "Standard Deduction"],
        ["Single", "$15,750"],
    ]
    newer = [
        ["Filing Status", "Standard Deduction"],
        ["Single", "$16,100"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(
                [
                    ["If Taxable Income Is:", "The Tax Is:"],
                    ["Over $0 but not over $12,400", "10%"],
                    ["Over $12,400", "12%"],
                ],
            ),
            text="For taxable years beginning in 2026",
        ),
        PageContent(
            page_number=2,
            tables=(older,),
            text="For taxable years beginning in 2025\nStandard Deduction",
        ),
        PageContent(
            page_number=3,
            tables=(newer,),
            text="For taxable years beginning in 2026\nStandard Deduction",
        ),
    ]
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    assert result.slab_sets[0].tax_year == 2026
    single = next(slab for slab in result.slab_sets if slab.filing_status is FilingStatus.SINGLE)
    assert single.standard_deduction == 16100
    assert single.deduction_source_page == 3


def _deduction_order_pages(
    trailing_text: str | None = None, trailing_amount: str = "$16,100"
) -> list[PageContent]:
    """A 2026 bracket page, an explicit 2025 single deduction, then a trailing one."""
    older = [
        ["Filing Status", "Standard Deduction"],
        ["Single", "$15,750"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(
                [
                    ["If Taxable Income Is:", "The Tax Is:"],
                    ["Over $0 but not over $12,400", "10%"],
                    ["Over $12,400", "12%"],
                ],
            ),
            text="For taxable years beginning in 2026",
        ),
        PageContent(
            page_number=2,
            tables=(older,),
            text="For taxable years beginning in 2025\nStandard Deduction",
        ),
    ]
    if trailing_text is not None:
        trailing = [
            ["Filing Status", "Standard Deduction"],
            ["Single", trailing_amount],
        ]
        pages.append(PageContent(page_number=3, tables=(trailing,), text=trailing_text))
    return pages


def test_other_year_deduction_before_year_less_is_excluded_from_prompt_and_persisted(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    pages = _deduction_order_pages(trailing_text="Standard Deduction")
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    prompt = json.dumps(fake_model_client.calls[0]["messages"])
    assert "STANDARD DEDUCTIONS (tax year 2026):" in prompt
    assert "- single: 16100" in prompt
    assert "15750" not in prompt
    single = next(slab for slab in result.slab_sets if slab.filing_status is FilingStatus.SINGLE)
    assert single.standard_deduction == 16100
    assert single.deduction_source_page == 3
    persisted = memory_persistence.get_slabs(2026, FilingStatus.SINGLE)
    assert persisted is not None
    assert persisted.standard_deduction == 16100


def test_other_year_deduction_before_document_year_is_excluded_from_prompt_and_persisted(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    pages = _deduction_order_pages(
        trailing_text="For taxable years beginning in 2026\nStandard Deduction"
    )
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    prompt = json.dumps(fake_model_client.calls[0]["messages"])
    assert "STANDARD DEDUCTIONS (tax year 2026):" in prompt
    assert "- single: 16100" in prompt
    assert "15750" not in prompt
    single = next(slab for slab in result.slab_sets if slab.filing_status is FilingStatus.SINGLE)
    assert single.standard_deduction == 16100
    assert single.deduction_source_page == 3
    persisted = memory_persistence.get_slabs(2026, FilingStatus.SINGLE)
    assert persisted is not None
    assert persisted.standard_deduction == 16100


def test_explicit_other_year_only_deduction_falls_back_to_the_model_amount(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    pages = _deduction_order_pages()
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    prompt = json.dumps(fake_model_client.calls[0]["messages"])
    assert "STANDARD DEDUCTIONS (tax year 2026)" not in prompt
    assert "- single:" not in prompt
    assert "15750" not in prompt
    single = next(slab for slab in result.slab_sets if slab.filing_status is FilingStatus.SINGLE)
    assert single.standard_deduction == 14600
    assert single.deduction_source_page == 1
    persisted = memory_persistence.get_slabs(2026, FilingStatus.SINGLE)
    assert persisted is not None
    assert persisted.standard_deduction == 14600


def test_missing_internal_bounds_are_filled_from_the_next_bracket(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = {
        "slab_sets": [
            {
                "filing_status": "single",
                "standard_deduction": 14600,
                "brackets": [
                    {"rate_pct": 10, "min_income": 0, "max_income": None},
                    {"rate_pct": 12, "min_income": 11600, "max_income": None},
                    {"rate_pct": 22, "min_income": 47150, "max_income": None},
                ],
            }
        ]
    }
    fake_model_client.replies = [model_reply(payload)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    single = result.slab_sets[0]
    assert [bracket.max_income for bracket in single.brackets] == [11600, 47150, None]
    assert any("taken from the next bracket" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL


def test_wrong_model_bracket_values_are_reconciled_to_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = {
        "slab_sets": [
            {
                "filing_status": "single",
                "standard_deduction": 14600,
                "brackets": [
                    {"rate_pct": 10, "min_income": 0, "max_income": 999},
                    {"rate_pct": 12, "min_income": 50, "max_income": 60},
                    {"rate_pct": 22, "min_income": 70, "max_income": None},
                ],
            }
        ]
    }
    fake_model_client.replies = [model_reply(payload)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    single = result.slab_sets[0]
    assert [(b.rate_pct, b.min_income, b.max_income) for b in single.brackets] == [
        (10.0, 0.0, 11600.0),
        (12.0, 11600.0, 47150.0),
        (22.0, 47150.0, None),
    ]
    assert any("taken from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL
    assert len(fake_model_client.calls) == 1


def test_missing_bracket_fields_are_reconciled_before_completeness(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = single_brackets(
        {"rate_pct": 10, "min_income": 0, "max_income": 11600},
        {"rate_pct": None, "min_income": 11600, "max_income": 47150},
        {"rate_pct": 22, "min_income": None, "max_income": None},
    )
    fake_model_client.replies = [model_reply(payload)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    brackets = result.slab_sets[0].brackets
    assert [bracket.rate_pct for bracket in brackets] == [10.0, 12.0, 22.0]
    assert [bracket.min_income for bracket in brackets] == [0.0, 11600.0, 47150.0]
    assert result.confidence is Confidence.PARTIAL
    assert len(fake_model_client.calls) == 1


def test_empty_brackets_list_is_reconciled_to_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply(single_brackets())]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    assert [bracket.rate_pct for bracket in result.slab_sets[0].brackets] == [10.0, 12.0, 22.0]
    assert result.confidence is Confidence.PARTIAL


def test_missing_status_is_synthesized_from_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    mj_grid = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $0 but not over $23,200", "10% of the amount over $0"],
        ["Over $23,200 but not over $94,300", "12% of the amount over $23,200"],
        ["Over $94,300", "22% of the amount over $94,300"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(SAMPLE_BRACKET_GRID,),
            text="Tax year 2025\nTABLE 1 - Section 1(j)(2)(A) - Single\n",
        ),
        PageContent(
            page_number=2,
            tables=(mj_grid,),
            text="TABLE 2 - Section 1(j)(2)(B) - Married Filing Jointly\n",
        ),
        PageContent(page_number=3, tables=(SAMPLE_DEDUCTION_GRID,), text=""),
    ]
    fake_model_client.replies = [
        model_reply(
            single_brackets(
                {"rate_pct": 10, "min_income": 0, "max_income": 11600},
                {"rate_pct": 12, "min_income": 11600, "max_income": 47150},
                {"rate_pct": 22, "min_income": 47150, "max_income": None},
            )
        )
    ]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    by_status = {slab.filing_status: slab for slab in result.slab_sets}
    assert set(by_status) == {FilingStatus.SINGLE, FilingStatus.MARRIED_JOINT}
    mj = by_status[FilingStatus.MARRIED_JOINT]
    assert mj.standard_deduction == 29200.0
    assert [(b.rate_pct, b.min_income, b.max_income) for b in mj.brackets] == [
        (10.0, 0.0, 23200.0),
        (12.0, 23200.0, 94300.0),
        (22.0, 94300.0, None),
    ]
    assert any("were built from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL


def test_model_unavailable_falls_back_to_parser_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.errors = [
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "slow"),
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "still slow"),
    ]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    single = result.slab_sets[0]
    assert single.standard_deduction == 14600.0
    assert [bracket.rate_pct for bracket in single.brackets] == [10.0, 12.0, 22.0]
    assert any("were built from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL
    assert memory_persistence.slab_sets != {}


def test_bounded_final_bracket_is_reconciled_to_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    bad = model_reply(
        single_brackets(
            {"rate_pct": 10, "min_income": 0, "max_income": 10000},
            {"rate_pct": 12, "min_income": 10000, "max_income": 50000},
        )
    )
    # The document's rows replace the model's two brackets at once: the
    # document is accepted as partial, with no repair call needed.
    fake_model_client.replies = [bad]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    assert len(fake_model_client.calls) == 1
    brackets = result.slab_sets[0].brackets
    assert [bracket.rate_pct for bracket in brackets] == [10.0, 12.0, 22.0]
    assert brackets[-1].max_income is None
    assert any("taken from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL


def test_invariant_repair_retry_recovers(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = single_brackets(
        {"rate_pct": 10, "min_income": 0, "max_income": 11600},
        {"rate_pct": 12, "min_income": 11600, "max_income": 47150},
        {"rate_pct": 22, "min_income": 47150, "max_income": None},
    )
    payload["slab_sets"].append(copy.deepcopy(payload["slab_sets"][0]))
    bad = model_reply(payload)
    fake_model_client.replies = [bad, model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert result.slab_sets
    assert len(fake_model_client.calls) == 2


def test_descending_rates_are_reconciled_to_document_rows(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    bad = model_reply(
        single_brackets(
            {"rate_pct": 22, "min_income": 0, "max_income": 10000},
            {"rate_pct": 12, "min_income": 10000, "max_income": None},
        )
    )
    fake_model_client.replies = [bad]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed_single())
    brackets = result.slab_sets[0].brackets
    assert [bracket.rate_pct for bracket in brackets] == [10.0, 12.0, 22.0]
    assert [bracket.min_income for bracket in brackets] == [0.0, 11600.0, 47150.0]
    assert any("taken from the document tables" in warning for warning in result.warnings)
    assert result.confidence is Confidence.PARTIAL


def test_negative_deduction_refuses(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = single_brackets({"rate_pct": 10, "min_income": 0, "max_income": None})
    payload["slab_sets"][0]["standard_deduction"] = -5
    bad = model_reply(payload)
    fake_model_client.replies = [bad, bad]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == "standard deduction"


def test_duplicate_filing_status_refuses(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    payload = copy.deepcopy(VALID_REPLY)
    payload["slab_sets"].append(copy.deepcopy(payload["slab_sets"][0]))
    bad = model_reply(payload)
    fake_model_client.replies = [bad, bad]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == "duplicate filing status"


@pytest.mark.parametrize(
    ("change", "rule"),
    [
        ({"filing_status": None}, "filing_status"),
        ({"standard_deduction": None}, "standard_deduction"),
        ({"brackets": []}, "rate_pct"),
        ({"brackets": [{"rate_pct": None, "min_income": 0, "max_income": None}]}, "rate_pct"),
        ({"brackets": [{"rate_pct": 10, "min_income": None, "max_income": None}]}, "min_income"),
    ],
)
def test_incomplete_slab_set_refuses_naming_the_field(
    fake_model_client: FakeModelClient,
    memory_persistence: MemoryPersistence,
    change: dict[str, Any],
    rule: str,
) -> None:
    fake_model_client.replies = [reply_with(**change)]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == rule
    assert memory_persistence.slab_sets == {}


def test_schema_invalid_reply_is_repaired_once(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply("this is not json"), model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert len(fake_model_client.calls) == 2
    repair_prompt = json.dumps(fake_model_client.calls[1]["messages"])
    assert "Your reply was invalid" in repair_prompt
    assert "not valid JSON" in repair_prompt
    assert len(result.slab_sets) == 2


def test_schema_invalid_twice_refuses_with_schema_rule(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply("nope"), model_reply({"slab_sets": "not-a-list"})]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == "schema"
    assert len(fake_model_client.calls) == 2
    assert memory_persistence.slab_sets == {}


def test_budget_exhausted_empty_reply_names_the_output_budget(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    exhausted = {
        "choices": [
            {"message": {"content": "", "reasoning": "thinking..."}, "finish_reason": "length"}
        ]
    }
    fake_model_client.replies = [exhausted, exhausted]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == "schema"
    assert "LOCAL_LLM_MAX_TOKENS" in raised.value.message
    assert memory_persistence.slab_sets == {}


def test_empty_reply_without_a_finish_reason_is_reported_as_empty(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    empty = {"choices": [{"message": {"content": None}}]}
    fake_model_client.replies = [empty, empty]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert "empty reply" in raised.value.message


def test_truncated_reply_names_the_output_budget(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    truncated = {
        "choices": [
            {
                "message": {"content": '{"slab_sets": [{"filing_status": "single"'},
                "finish_reason": "length",
            }
        ]
    }
    fake_model_client.replies = [truncated, truncated]
    with pytest.raises(ExtractionRefused) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.rule == "schema"
    assert "LOCAL_LLM_MAX_TOKENS" in raised.value.message
    assert "not valid JSON" not in raised.value.message
    assert len(fake_model_client.calls) == 2


def test_model_timeout_retries_once_then_succeeds(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.errors = [ModelUnavailable(ModelUnavailableReason.TIMEOUT, "slow")]
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert len(fake_model_client.calls) == 2


def test_model_timeout_twice_raises_model_unavailable(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.errors = [
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "slow"),
        ModelUnavailable(ModelUnavailableReason.TIMEOUT, "still slow"),
    ]
    with pytest.raises(ModelUnavailable) as raised:
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert raised.value.reason_code is ModelUnavailableReason.TIMEOUT
    assert len(fake_model_client.calls) == 2


def test_missing_model_is_not_retried(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.errors = [
        ModelUnavailable(ModelUnavailableReason.MISSING_MODEL, "pull the model first")
    ]
    with pytest.raises(ModelUnavailable):
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert len(fake_model_client.calls) == 1


def test_persistence_error_propagates(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    memory_persistence.fail_on_save = True
    with pytest.raises(PersistenceError, match="told to fail"):
        SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert memory_persistence.slab_sets == {}


def test_confidence_partial_when_a_detected_status_has_no_set(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    pages = sample_pages(text="Tax year 2025\nSingle\nMarried Filing Jointly\nHead of household\n")
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    assert result.confidence is Confidence.PARTIAL
    assert result.warnings == []


def test_confidence_partial_when_rows_were_dropped(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    grid = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $0 but not over $10,000", "10%"],
        ["mystery row", "20%"],
    ]
    pages = [PageContent(page_number=1, tables=(grid,), text="Tax year 2025")]
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed(pages))
    assert result.confidence is Confidence.PARTIAL
    assert result.warnings == ["1 unparseable candidate row(s) dropped"]


def test_deduction_mismatch_prefers_the_document(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [reply_with(standard_deduction=99900)]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert result.confidence is Confidence.PARTIAL
    assert any("standard deduction" in warning for warning in result.warnings)
    persisted = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert persisted is not None
    assert persisted.standard_deduction == 14600


def test_new_extraction_replaces_the_older_slab_set(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    older = SlabSet(
        slab_set_id="old",
        tax_year=2025,
        filing_status=FilingStatus.SINGLE,
        document_id="doc",
        standard_deduction=1,
        deduction_source_page=1,
        brackets=[],
    )
    memory_persistence.save_slab_set(older)
    fake_model_client.replies = [model_reply(VALID_REPLY)]
    SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    replaced = memory_persistence.get_slabs(2025, FilingStatus.SINGLE)
    assert replaced is not None
    assert replaced.slab_set_id != "old"
    singles = [
        slab
        for slab in memory_persistence.list_slab_sets()
        if (slab.tax_year, slab.filing_status) == (2025, FilingStatus.SINGLE)
    ]
    assert len(singles) == 1


def test_a_bare_payload_reply_is_accepted(
    fake_model_client: FakeModelClient, memory_persistence: MemoryPersistence
) -> None:
    fake_model_client.replies = [VALID_REPLY]
    result = SlabExtractor(fake_model_client, memory_persistence).extract(parsed())
    assert len(result.slab_sets) == 2
