"""PDF pre-parsing: candidates, normalization, cap, headings and refusals."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pdfplumber
import pytest
from pdfminer.pdfdocument import PDFPasswordIncorrect

from u1_extraction.errors import ExtractionRefused, RefusalCode
from u1_extraction.models import FilingStatus
from u1_extraction.parser import (
    MAX_CANDIDATE_PAGES,
    SAMPLE_ASSET_DIR,
    PageContent,
    PdfPreParser,
    _page_tables,
    _text_tables,
    detect_status_headings,
    detect_tax_year,
    is_slab_candidate,
    normalize_cell,
    normalize_row,
    normalize_table,
    parse_money_values,
    parse_percent,
    read_pdf_pages,
    resolve_sample_asset,
    table_to_markdown,
)

from .helpers import (
    SAMPLE_BRACKET_GRID,
    SAMPLE_DEDUCTION_GRID,
    page_reader_for,
    sample_pages,
)


def candidate_grid(min_income: int) -> list[list[str]]:
    return [
        ["If Taxable Income Is:", "The Tax Is:"],
        [f"Over ${min_income} but not over ${min_income + 1000}", "10% of the amount over 0"],
    ]


def test_read_pdf_pages_through_pdfplumber(tiny_pdf_file: io.BytesIO) -> None:
    content = read_pdf_pages(tiny_pdf_file)
    assert len(content.pages) == 1
    page = content.pages[0]
    assert page.page_number == 1
    assert page.tables[0] == [["Rate", "Income"], ["10%", "Over $0"]]
    assert "Tax year 2025" in page.text


def test_parse_a_real_pdf_end_to_end(tiny_pdf_file: io.BytesIO) -> None:
    parsed = PdfPreParser().parse(tiny_pdf_file, "tiny")
    assert parsed.document.page_count == 1
    assert parsed.document.table_count == 1
    assert parsed.document.tax_year == 2025
    assert len(parsed.candidate_tables) == 1
    rows = parsed.normalized_tables[parsed.candidate_tables[0].table_id]
    assert [(row.rate_pct, row.min_income, row.max_income) for row in rows] == [(10.0, 0.0, None)]


def test_corrupt_pdf_is_refused() -> None:
    with pytest.raises(ExtractionRefused) as raised:
        read_pdf_pages(io.BytesIO(b"this is not a pdf"))
    assert raised.value.reason_code is RefusalCode.CORRUPT_PDF
    assert "valid PDF" in raised.value.message


def test_encrypted_pdf_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    def locked_open(*args: object, **kwargs: object) -> object:
        raise PDFPasswordIncorrect("password required")

    monkeypatch.setattr(pdfplumber, "open", locked_open)
    with pytest.raises(ExtractionRefused) as raised:
        read_pdf_pages("ignored.pdf")
    assert raised.value.reason_code is RefusalCode.ENCRYPTED_PDF


def test_no_tables_is_refused(make_page_reader: Any) -> None:
    reader = make_page_reader([PageContent(page_number=1, tables=(), text="Tax year 2025")])
    with pytest.raises(ExtractionRefused) as raised:
        PdfPreParser(page_reader=reader).parse("doc.pdf", "doc")
    assert raised.value.reason_code is RefusalCode.NO_TABLES
    assert "no tables" in raised.value.message


def test_no_slab_candidate_is_refused(make_page_reader: Any) -> None:
    reader = make_page_reader(
        [PageContent(page_number=1, tables=(["Name", "Value"], ["alpha", "beta"]), text="")]
    )
    with pytest.raises(ExtractionRefused) as raised:
        PdfPreParser(page_reader=reader).parse("doc.pdf", "doc")
    assert raised.value.reason_code is RefusalCode.NO_TABLES
    assert "no slab tables recognized" in raised.value.message


def test_unknown_year_is_refused(make_page_reader: Any) -> None:
    reader = make_page_reader([PageContent(page_number=1, tables=(candidate_grid(0),), text="")])
    with pytest.raises(ExtractionRefused) as raised:
        PdfPreParser(page_reader=reader).parse("doc.pdf", "doc")
    assert raised.value.reason_code is RefusalCode.UNKNOWN_YEAR


def test_tax_year_falls_back_to_metadata(make_page_reader: Any) -> None:
    reader = make_page_reader(
        [PageContent(page_number=1, tables=(candidate_grid(0),), text="")],
        metadata_text="CreationDate 2024",
    )
    parsed = PdfPreParser(page_reader=reader).parse("doc.pdf", "doc")
    assert parsed.document.tax_year == 2024


def test_more_than_six_candidate_pages_prioritizes_status_and_deduction(
    make_page_reader: Any,
) -> None:
    pages = []
    for page_number in range(1, 9):
        tables = [candidate_grid(page_number * 1000)]
        text = "Tax year 2025"
        if page_number in (7, 8):
            text += "\nSingle"
        if page_number == 7:
            tables.append(SAMPLE_DEDUCTION_GRID)
        pages.append(PageContent(page_number=page_number, tables=tuple(tables), text=text))
    parsed = PdfPreParser(page_reader=make_page_reader(pages)).parse("doc.pdf", "doc")
    assert {table.page_number for table in parsed.candidate_tables} == {1, 2, 3, 4, 7, 8}
    assert MAX_CANDIDATE_PAGES == 6
    assert "dropped pages [5, 6]" in parsed.warnings[0]


def test_unparseable_rows_are_dropped_with_one_warning(make_page_reader: Any) -> None:
    grid = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $0 but not over $10,000", "10%"],
        ["mystery row", "20%"],
    ]
    reader = make_page_reader([PageContent(page_number=1, tables=(grid,), text="Tax year 2025")])
    parsed = PdfPreParser(page_reader=reader).parse("doc.pdf", "doc")
    assert parsed.dropped_rows == 1
    assert parsed.warnings == ["1 unparseable candidate row(s) dropped"]
    table_id = parsed.candidate_tables[0].table_id
    assert len(parsed.normalized_tables[table_id]) == 1


def test_status_headings_are_detected() -> None:
    headings = detect_status_headings(
        "Single\nMarried Filing Jointly\nHead of household:",
        [],
    )
    assert set(headings) == {
        FilingStatus.SINGLE,
        FilingStatus.MARRIED_JOINT,
        FilingStatus.HEAD_OF_HOUSEHOLD,
    }


def test_split_rate_tables_inherit_their_status_across_pages() -> None:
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
                "TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns\n"
                "and Surviving Spouses"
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
    assert parsed.table_status == {
        "doc:p1:t0": FilingStatus.MARRIED_JOINT,
        "doc:p2:t0": FilingStatus.MARRIED_JOINT,
        "doc:p3:t0": FilingStatus.HEAD_OF_HOUSEHOLD,
    }


def test_estates_table_before_trailing_non_candidate_table_stays_unmapped() -> None:
    """Rev. Proc. 2023-34 p.7 shape: continuation row, TABLE 5, then the
    non-candidate maximum-capital-gain table on the same page. Counting the
    trailing table as the heading's table used to shift the estates-and-
    trusts candidate into the married-separate continuation slot."""
    ms_head = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $11,600", "10% of the taxable income"],
        ["Over $11,600 but not over $47,150", "1,160 plus 12% of the excess"],
    ]
    ms_tail = [["Over $365,600", "$98,334.75 plus 37% of the excess over $365,600"]]
    estates = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $3,100", "10% of the taxable income"],
        ["Over $3,100 but not over $11,150", "310 plus 24% of the excess"],
        ["Over $11,150", "2,242 plus 35% of the excess"],
    ]
    capital_gains = [
        ["Filing Status", "Maximum Zero Rate Amount"],
        ["Single", "$47,150"],
        ["Married Filing Jointly", "$94,300"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(ms_head,),
            text=(
                "For taxable years beginning in 2024\n"
                "TABLE 4 - Section 1(j)(2)(D) - Married Individuals Filing Separate Returns\n"
                "Not over $11,600 10% of the taxable income\n"
            ),
        ),
        PageContent(
            page_number=2,
            tables=(ms_tail, estates, capital_gains),
            text=(
                "Over $365,600 $98,334.75 plus 37% of the excess over $365,600\n"
                "TABLE 5 - Section 1(j)(2)(E) - Estates and Trusts\n"
                "Not over $3,100 10% of the taxable income\n"
            ),
        ),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert parsed.table_status == {
        "doc:p1:t0": FilingStatus.MARRIED_SEPARATE,
        "doc:p2:t0": FilingStatus.MARRIED_SEPARATE,
    }
    # The estates table is a slab candidate; it is simply not a filing status.
    assert "doc:p2:t1" in {table.table_id for table in parsed.candidate_tables}


def test_estates_table_first_on_page_with_trailing_non_candidate_stays_unmapped() -> None:
    """Rev. Proc. 2024-40 p.7 shape: the estates-and-trusts table opens the
    page under TABLE 5 and a non-candidate table trails it; the trailing
    table must not push the estates table into the prior status."""
    ms_complete = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $11,925", "10% of the taxable income"],
        ["Over $375,800", "98,000 plus 37% of the excess"],
    ]
    estates = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $3,150", "10% of the taxable income"],
        ["Over $3,150 but not over $11,450", "315 plus 24% of the excess"],
        ["Over $11,450", "2,262 plus 35% of the excess"],
    ]
    capital_gains = [
        ["Filing Status", "Maximum Zero Rate Amount"],
        ["Single", "$48,475"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(ms_complete,),
            text=(
                "For taxable years beginning in 2025\n"
                "TABLE 4 - Section 1(j)(2)(D) - Married Individuals Filing Separate Returns\n"
                "Not over $11,925 10% of the taxable income\n"
            ),
        ),
        PageContent(
            page_number=2,
            tables=(estates, capital_gains),
            text=(
                "TABLE 5 - Section 1(j)(2)(E) - Estates and Trusts\n"
                "Not over $3,150 10% of the taxable income\n"
            ),
        ),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert parsed.table_status == {"doc:p1:t0": FilingStatus.MARRIED_SEPARATE}


def test_rate_table_heading_on_a_tableless_page_applies_to_the_next_table() -> None:
    grid = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $24,800", "10% of the taxable income"],
        ["Over $24,800", "2,480 plus 12% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(),
            text=(
                "For taxable years beginning in 2026\n"
                "TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns"
            ),
        ),
        PageContent(page_number=2, tables=(grid,), text=""),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert parsed.table_status == {"doc:p2:t0": FilingStatus.MARRIED_JOINT}


WRAPPED_2023_PAGE = """\
If Taxable Income Is: The Tax Is:
Not over $22,000 10% of the taxable income
Over $22,000 but $2,200 plus 12% of
not over $89,450 the excess over $22,000
Over $89,450 but $10,294 plus 22% of
not over $190,750 the excess over $89,450
Over $190,750 $32,580 plus 24% of
the excess over $190,750
TABLE 2 - Section 1(j)(2)(B) - Heads of Households
If Taxable Income Is: The Tax Is:
Not over $15,700 10% of the taxable income
Over $15,700 but $1,570 plus 12% of
not over $59,850 the excess over $15,700
Over $59,850 $6,868 plus 22% of
the excess over $59,850
"""


def test_text_tables_rebuild_wrapped_bracket_rows() -> None:
    segments = _text_tables(WRAPPED_2023_PAGE)
    assert len(segments) == 2
    first, dropped_first = normalize_table(segments[0])
    second, dropped_second = normalize_table(segments[1])
    assert (dropped_first, dropped_second) == (0, 0)
    assert [(row.rate_pct, row.min_income, row.max_income) for row in first] == [
        (10.0, 0.0, 22000.0),
        (12.0, 22000.0, 89450.0),
        (22.0, 89450.0, 190750.0),
        (24.0, 190750.0, None),
    ]
    assert [(row.rate_pct, row.min_income, row.max_income) for row in second] == [
        (10.0, 0.0, 15700.0),
        (12.0, 15700.0, 59850.0),
        (22.0, 59850.0, None),
    ]


def test_page_tables_fall_back_to_text_when_cells_slice_numbers() -> None:
    sliced = [
        ["If Taxabl", "e Income Is:", "The Tax Is:", ""],
        ["Not over", "$22,000", "10% of the taxab", "le incom"],
        ["Over $22", ",000 but", "$2,200 plus 12%", "of"],
        ["not over", "$89,450", "the excess over", "$22,000"],
        ["Over $89", ",450 but", "$10,294 plus 22", "% of"],
        ["not over", "$190,750", "the excess over", "$89,450"],
        ["Over $19", "0,750 but", "$32,580 plus 24%", "of"],
    ]

    class FakePage:
        def extract_tables(self, table_settings: Any = None) -> Any:
            return [sliced]

        def extract_text(self) -> str:
            return WRAPPED_2023_PAGE

    tables = _page_tables(FakePage())
    assert len(tables) == 2
    rows, dropped = normalize_table(tables[0])
    assert dropped == 0
    assert [row.min_income for row in rows] == [0.0, 22000.0, 89450.0, 190750.0]


def test_foot_heading_on_a_page_with_tables_carries_to_the_next_page() -> None:
    unrelated = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $3,300", "10% of the taxable income"],
        ["Over $3,300", "330 plus 24% of the excess"],
    ]
    mj_rows = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $22,000", "10% of the taxable income"],
        ["Over $22,000", "2,200 plus 12% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(unrelated,),
            text=(
                "For taxable years beginning in 2023\n"
                "Not over $3,300 10% of the taxable income\n"
                "TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns\n"
                "If Taxable Income Is: The Tax Is:"
            ),
        ),
        PageContent(page_number=2, tables=(mj_rows,), text=""),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert parsed.table_status == {"doc:p2:t0": FilingStatus.MARRIED_JOINT}


def test_parse_result_carries_every_page_text() -> None:
    parsed_doc = PdfPreParser(page_reader=page_reader_for(sample_pages())).parse(
        "rev-proc.pdf", "doc"
    )
    assert set(parsed_doc.page_texts) == {1}
    assert "Tax year 2025" in parsed_doc.page_texts[1]


def test_wrapped_page_text_single_deduction_is_detected() -> None:
    grid = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $22,000", "10% of the taxable income"],
        ["Over $22,000", "2,200 plus 12% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(grid,),
            text=(
                "For taxable years beginning in 2023, the standard deduction amounts are:\n"
                "Married Individuals Filing Joint Returns $27,700\n"
                "and Surviving Spouses\n"
                "Heads of Households $20,800\n"
                "Unmarried Individuals (other than Surviving Spouses $13,850\n"
                "and Heads of Households)\n"
                "Married Individuals Filing Separate $13,850\n"
                "Returns\n"
            ),
        )
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    by_status = {source.filing_status: source.amount for source in parsed.deductions}
    assert by_status[FilingStatus.SINGLE] == 13850.0
    assert by_status[FilingStatus.MARRIED_JOINT] == 27700.0
    assert by_status[FilingStatus.HEAD_OF_HOUSEHOLD] == 20800.0
    assert by_status[FilingStatus.MARRIED_SEPARATE] == 13850.0


def test_excess_table_headings_carry_the_last_heading_to_the_next_page() -> None:
    mfj_head = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Not over $24,800", "10% of the taxable income"],
        ["Over $24,800", "2,480 plus 12% of the excess"],
    ]
    hoh_tail = [
        ["If Taxable Income Is:", "The Tax Is:"],
        ["Over $100,800 but not over $211,400", "11,600 plus 22% of the excess"],
        ["Over $211,400", "35,932 plus 24% of the excess"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(mfj_head,),
            text=(
                "For taxable years beginning in 2026\n"
                "TABLE 1 - Section 1(j)(2)(A) - Married Individuals Filing Joint Returns\n"
                "TABLE 2 - Section 1(j)(2)(B) - Heads of Households"
            ),
        ),
        PageContent(page_number=2, tables=(hoh_tail,), text=""),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    # Two headings but one table on page 1: the table takes the first heading,
    # and the last heading carries forward to the next page's table.
    assert parsed.table_status == {
        "doc:p1:t0": FilingStatus.MARRIED_JOINT,
        "doc:p2:t0": FilingStatus.HEAD_OF_HOUSEHOLD,
    }


def test_deductions_are_detected_from_tables() -> None:
    parsed = PdfPreParser(page_reader=page_reader_for(sample_pages())).parse("doc.pdf", "doc")
    amounts = {(source.filing_status, source.amount) for source in parsed.deductions}
    assert (FilingStatus.SINGLE, 14600.0) in amounts
    assert (FilingStatus.MARRIED_JOINT, 29200.0) in amounts
    assert all(source.page_number == 1 for source in parsed.deductions)


def test_deduction_rows_need_standard_deduction_context() -> None:
    pages = [
        PageContent(
            page_number=1,
            tables=(SAMPLE_BRACKET_GRID, SAMPLE_DEDUCTION_GRID),
            text="Tax year 2025",
        ),
        PageContent(
            page_number=2,
            tables=(),
            text=(
                "Earned income credit phase-out\n"
                "Married Filing Jointly $31,160\n"
                "Single $18,140\n"
            ),
        ),
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert {(source.filing_status, source.amount) for source in parsed.deductions} == {
        (FilingStatus.SINGLE, 14600.0),
        (FilingStatus.MARRIED_JOINT, 29200.0),
    }


def test_irs_statutory_phrasings_are_recognised() -> None:
    grid = [
        ["Filing Status", "Standard", "Deduction"],
        ["Married Individuals Filing Joint Returns and Surviving Spouses", "$31,500"],
        ["Heads of Households", "$23,625"],
        [
            "Unmarried Individuals (other than Surviving Spouses and Heads of Households)",
            "$15,750",
        ],
        ["Married Individuals Filing Separate Returns", "$15,750"],
    ]
    pages = [
        PageContent(
            page_number=1,
            tables=(SAMPLE_BRACKET_GRID, grid),
            text="Tax year 2025",
        )
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert {(source.filing_status, source.amount) for source in parsed.deductions} == {
        (FilingStatus.MARRIED_JOINT, 31500.0),
        (FilingStatus.HEAD_OF_HOUSEHOLD, 23625.0),
        (FilingStatus.SINGLE, 15750.0),
        (FilingStatus.MARRIED_SEPARATE, 15750.0),
    }


def test_deduction_sources_carry_the_page_year() -> None:
    pages = [
        PageContent(
            page_number=1,
            tables=(SAMPLE_BRACKET_GRID, SAMPLE_DEDUCTION_GRID),
            text="For taxable years beginning in 2025",
        )
    ]
    parsed = PdfPreParser(page_reader=page_reader_for(pages)).parse("doc.pdf", "doc")
    assert parsed.document.tax_year == 2025
    assert all(source.tax_year == 2025 for source in parsed.deductions)


def test_normalization_of_percents_and_money() -> None:
    assert parse_percent("12.5% of the amount") == 12.5
    assert parse_percent("no rate") is None
    assert parse_money_values("$1,160 plus $47,150") == [1160.0, 47150.0]


def test_normalize_row_variants() -> None:
    ranged = normalize_row(["10%", "Over $0 but not over $11,600"])
    assert (ranged.rate_pct, ranged.min_income, ranged.max_income) == (10.0, 0.0, 11600.0)
    not_over = normalize_row(["10%", "Not over $11,600"])
    assert (not_over.rate_pct, not_over.min_income, not_over.max_income) == (10.0, 0.0, 11600.0)
    open_ended = normalize_row(["22%", "Over $47,150"])
    assert (open_ended.min_income, open_ended.max_income) == (47150.0, None)
    empty_max = normalize_row(["10%", "Over $11,600 but not over"])
    assert (empty_max.min_income, empty_max.max_income) == (11600.0, None)
    assert normalize_row(["no percent", "Over $10"]) is None


def test_normalize_table_counts_dropped_rows() -> None:
    rows, dropped = normalize_table(
        [
            ["10%", "Over $0 but not over $100"],
            ["20%"],
            ["header without a rate"],
        ]
    )
    assert len(rows) == 1
    assert dropped == 1


def test_candidate_recognition_uses_cell_patterns_not_headers() -> None:
    assert is_slab_candidate(SAMPLE_BRACKET_GRID)
    assert not is_slab_candidate([["Name", "Value"], ["alpha", "beta"]])


def test_markdown_conversion_escapes_pipes_and_newlines() -> None:
    markdown = table_to_markdown([["a|b", "line\nbreak"], ["1", "2"]])
    assert markdown.splitlines()[0] == "| a\\|b | line break |"
    assert markdown.splitlines()[1] == "| --- | --- |"


def test_normalize_cell_strips_currency_commas_and_percent() -> None:
    assert normalize_cell("$1,160 plus 12% of the amount over $11,600") == (
        "1160 plus 12 of the amount over 11600"
    )


def test_detect_tax_year_prefers_tax_year_then_rev_proc_then_metadata() -> None:
    assert detect_tax_year(["Tax year 2025"], [], "") == 2025
    assert detect_tax_year(["Rev. Proc. 2024-40"], [], "2026") == 2024
    assert detect_tax_year(["no year"], [], "published 2023") == 2023
    assert detect_tax_year(["no year"], [], "") is None


def test_detect_tax_year_prefers_an_explicit_statement() -> None:
    assert detect_tax_year([], ["Modification of Rev. Proc. 2024-40"]) == 2024
    assert (
        detect_tax_year(
            [], ["Modification of Rev. Proc. 2024-40", "For taxable years beginning in 2026"]
        )
        == 2026
    )


def test_sample_asset_resolution(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # Resolution is pure path logic; point the asset directory at a temporary
    # one so the test does not depend on the bundled downloads being present.
    monkeypatch.setattr("u1_extraction.parser.SAMPLE_ASSET_DIR", tmp_path)
    with pytest.raises(ExtractionRefused) as raised:
        resolve_sample_asset("2024-40")
    assert raised.value.reason_code is RefusalCode.CORRUPT_PDF
    assert str(tmp_path) in raised.value.message

    (tmp_path / "rev-proc-2024-40.pdf").write_bytes(b"%PDF-1.6 sample")
    assert resolve_sample_asset("2024-40") == tmp_path / "rev-proc-2024-40.pdf"
    assert resolve_sample_asset("rev-proc-2024-40.pdf").name == "rev-proc-2024-40.pdf"

    monkeypatch.setattr("u1_extraction.parser.SAMPLE_DOCUMENTS", {"demo": "README.md"})
    monkeypatch.setattr("u1_extraction.parser.SAMPLE_ASSET_DIR", SAMPLE_ASSET_DIR)
    assert resolve_sample_asset("demo") == SAMPLE_ASSET_DIR / "README.md"


def test_filename_and_counts_come_from_the_source(make_page_reader: Any) -> None:
    pages = [
        PageContent(page_number=1, tables=(candidate_grid(0),), text="Tax year 2025"),
        PageContent(page_number=2, tables=(SAMPLE_DEDUCTION_GRID,), text=""),
    ]
    parsed = PdfPreParser(page_reader=make_page_reader(pages)).parse(
        Path("docs/rev-proc.pdf"), "doc"
    )
    assert parsed.document.filename == "rev-proc.pdf"
    assert parsed.document.page_count == 2
    assert parsed.document.table_count == 2
