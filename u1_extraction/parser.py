"""Deterministic PDF pre-parser (BR1.1-BR1.3, BR1.7, BR1.9).

The parser turns a tax PDF into Markdown tables with provenance. It reads
pages through an injectable ``PageReader`` so tests can feed transcribed
Markdown page content while production uses pdfplumber.

Recognition follows the answered design question Q1: a table is a slab
candidate by its cell patterns (a percent value plus a dollar range), not by
header wording. Standard-deduction sections are recognized separately
(a dollar amount paired with a filing-status name).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, BinaryIO, cast

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect

from .errors import ExtractionRefused, RefusalCode
from .models import MAX_PAGE_COUNT, FilingStatus, ParsedTable, TaxDocument

logger = logging.getLogger(__name__)

#: Candidate page cap. The answered design question Q3 raised BR1.3's four to
#: six, prioritizing pages that carry filing-status headings and deductions.
MAX_CANDIDATE_PAGES = 6

#: Bundled sample documents ship beside this module (BR1.9).
SAMPLE_ASSET_DIR = Path(__file__).resolve().parent / "assets"
SAMPLE_DOCUMENTS: dict[str, str] = {
    "2024-40": "rev-proc-2024-40.pdf",
    "2025-32": "rev-proc-2025-32.pdf",
}

#: Filing-status labels, longest first so "married filing jointly" wins over
#: a bare "married".
STATUS_HEADINGS: tuple[tuple[str, FilingStatus], ...] = (
    ("head of household", FilingStatus.HEAD_OF_HOUSEHOLD),
    ("married filing jointly", FilingStatus.MARRIED_JOINT),
    ("married filing separately", FilingStatus.MARRIED_SEPARATE),
    ("single", FilingStatus.SINGLE),
)

#: The several ways a revenue procedure names each status. Tables use the long
#: statutory phrasing ("Unmarried Individuals (other than ...)"), so literal
#: heading labels alone mis-read the real standard-deduction table.
_STATUS_PATTERNS: tuple[tuple[re.Pattern[str], FilingStatus], ...] = (
    (
        re.compile(r"\bmarried\s+(?:individuals?\s+)?filing\s+(?:a\s+)?joint(?:ly)?\b"),
        FilingStatus.MARRIED_JOINT,
    ),
    (
        re.compile(r"\bmarried\s+(?:individuals?\s+)?filing\s+(?:a\s+)?separate(?:ly)?\b"),
        FilingStatus.MARRIED_SEPARATE,
    ),
    (re.compile(r"\bheads?\s+of\s+households?\b"), FilingStatus.HEAD_OF_HOUSEHOLD),
    (re.compile(r"\bunmarried\s+individuals?\b"), FilingStatus.SINGLE),
    (re.compile(r"\bsurviving\s+spouses?\b"), FilingStatus.MARRIED_JOINT),
    (re.compile(r"\bsingle\b"), FilingStatus.SINGLE),
)

#: A statement of the year the document governs. Preferred over a passing
#: reference to the procedure being amended.
#: A revenue procedure numbers each rate table and names its filing status in
#: the heading (``TABLE 1 - Section 1(j)(2)(A) - Married Individuals ...``).
_TABLE_HEADING_RE = re.compile(r"^\s*TABLE\s+\d+\b", re.IGNORECASE)

_EXPLICIT_YEAR_RE = re.compile(
    r"tax(?:able)?\s+years?\s+beginning\s+in\s+((?:19|20)\d{2})",
    re.IGNORECASE,
)

#: A deduction amount only counts when the surrounding table or page is about
#: the standard deduction; otherwise credit phase-outs and trust rate tables
#: are mistaken for it.
_DEDUCTION_CONTEXT_RE = re.compile(r"standard\s+deduction", re.IGNORECASE)

_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_MONEY_RE = re.compile(r"\$\s*([\d][\d,]*(?:\.\d+)?)")
_OVER_BUT_NOT_OVER_RE = re.compile(
    r"over\s*\$?\s*([\d][\d,]*(?:\.\d+)?)\s*(?:,|and)?\s*(?:but\s*)?not\s*over\s*\$?\s*([\d][\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)
_OVER_BUT_NOT_OVER_EMPTY_RE = re.compile(
    r"over\s*\$?\s*([\d][\d,]*(?:\.\d+)?)\D+?not\s*over\s*$",
    re.IGNORECASE,
)
_NOT_OVER_RE = re.compile(r"not\s*over\s*\$?\s*([\d][\d,]*(?:\.\d+)?)", re.IGNORECASE)
_OVER_RE = re.compile(r"over\s*\$?\s*([\d][\d,]*(?:\.\d+)?)", re.IGNORECASE)
_TAX_YEAR_RE = re.compile(r"(?:tax\s*year|for\s+the\s+year)\D{0,12}((?:19|20)\d{2})", re.I)
_REV_PROC_RE = re.compile(
    r"rev(?:enue)?\.?\s*proc(?:edure)?\.?\s*(?:no\.?\s*)?((?:19|20)\d{2})", re.I
)
_ANY_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")

TableGrid = list[list[str]]


@dataclass(frozen=True)
class PageContent:
    """One page: its tables as text grids, plus its text for headings and year."""

    page_number: int
    tables: tuple[TableGrid, ...] = ()
    text: str = ""


@dataclass(frozen=True)
class PdfContent:
    """Everything the reader returns: pages plus document metadata text."""

    pages: list[PageContent]
    metadata_text: str = ""


@dataclass(frozen=True)
class NormalizedRow:
    """One bracket row after deterministic normalization (BR1.2)."""

    rate_pct: float
    min_income: float
    max_income: float | None


@dataclass(frozen=True)
class DeductionSource:
    """A standard-deduction amount with its provenance."""

    filing_status: FilingStatus | None
    amount: float
    page_number: int
    table_id: str
    #: The year the page explicitly governs, when it states one. Lets the
    #: extractor prefer the section that matches the document's year.
    tax_year: int | None = None


@dataclass
class ParseResult:
    """The pre-parser's hand-off to the extractor."""

    document: TaxDocument
    candidate_tables: list[ParsedTable]
    normalized_tables: dict[str, list[NormalizedRow]] = field(default_factory=dict)
    normalized_markdown: dict[str, str] = field(default_factory=dict)
    deductions: list[DeductionSource] = field(default_factory=list)
    detected_statuses: list[FilingStatus] = field(default_factory=list)
    #: Filing status each candidate table belongs to, read from the document's
    #: own ``TABLE n`` headings. Tables split across a page break inherit the
    #: status their section started with, so their fragments can be re-joined.
    table_status: dict[str, FilingStatus] = field(default_factory=dict)
    #: Every page's extracted text by page number, for indexing the whole
    #: document (prose included), not only the candidate tables.
    page_texts: dict[int, str] = field(default_factory=dict)
    dropped_rows: int = 0
    warnings: list[str] = field(default_factory=list)


PageReader = Callable[[str | Path | BinaryIO], PdfContent]


# ---------------------------------------------------------------------------
# pdfplumber boundary
# ---------------------------------------------------------------------------


def _format_amount(value: float) -> str:
    """Render a dollar amount for a synthetic fallback row."""
    if float(value).is_integer():
        return f"${value:,.0f}"
    return f"${value:,.2f}".rstrip("0").rstrip(".")


def _text_tables(text: str) -> list[TableGrid]:
    """Rebuild bracket tables from wrapped two-column page text.

    Older revenue procedures print each bracket row across two physical
    lines (the income range in the left column, the tax computation in the
    right): "Over $22,000 but $2,200 plus 12% of" then "not over $89,450 the
    excess over $22,000". The text-strategy table extractor slices such
    pages mid-word at invented column boundaries ("$22" | ",000 but"), so
    when its grids normalize to non-increasing bracket starts the page is
    rebuilt here from the clean extracted text instead. Each segment
    between TABLE headings becomes one synthetic grid in the same phrasing
    `normalize_row` already understands.
    """
    segments: list[TableGrid] = []
    rows: list[list[str]] = []
    pending: tuple[float, float | None] | None = None

    def flush() -> None:
        nonlocal rows, pending
        if rows:
            segments.append([["If Taxable Income Is:", "The Tax Is:"]] + rows)
        rows = []
        pending = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if _TABLE_HEADING_RE.match(line):
            flush()
            continue
        if line.startswith("Not over $"):
            amounts = parse_money_values(line)
            rate = parse_percent(line)
            if amounts and rate is not None:
                rows.append(
                    [f"Not over {_format_amount(amounts[0])}", f"{rate:g}% of the taxable income"]
                )
            pending = None
            continue
        if pending is not None and line.startswith("not over $"):
            amounts = parse_money_values(line)
            minimum, rate = pending
            if amounts and rate is not None:
                rows.append(
                    [
                        f"Over {_format_amount(minimum)} but not over {_format_amount(amounts[0])}",
                        f"plus {rate:g}% of the excess over {_format_amount(minimum)}",
                    ]
                )
            pending = None
            continue
        if line.startswith("Over $"):
            amounts = parse_money_values(line)
            rate = parse_percent(line)
            if not amounts:
                continue
            if " but " in line:
                pending = (amounts[0], rate)
            elif rate is not None and "plus" in line:
                rows.append(
                    [
                        f"Over {_format_amount(amounts[0])}",
                        f"plus {rate:g}% of the excess over {_format_amount(amounts[0])}",
                    ]
                )
                pending = None
            continue
    flush()
    return segments


def _page_tables(page: Any) -> list[TableGrid]:
    """Extract a page's tables, falling back to text alignment when no rules exist."""
    raw = page.extract_tables() or []
    if not raw:
        raw = (
            page.extract_tables(
                table_settings={"vertical_strategy": "text", "horizontal_strategy": "text"}
            )
            or []
        )
    tables: list[TableGrid] = []
    for table in raw:
        rows = [[(cell or "").strip() for cell in row] for row in table]
        rows = [row for row in rows if any(row)]
        if rows:
            tables.append(rows)
    # Older procedures have no ruling lines: the text strategy slices
    # wrapped bracket rows mid-word, yielding bracket starts that decrease
    # (22, 89, 19...) instead of ascending ranges. Rebuild such a page from
    # its clean text lines rather than handing fragments to the model.
    for table in tables:
        normalized, _dropped = normalize_table(table)
        starts = [row.min_income for row in normalized]
        if any(later <= earlier for earlier, later in zip(starts, starts[1:], strict=False)):
            text_tables = _text_tables(page.extract_text() or "")
            if text_tables:
                return text_tables
            break
    return tables


def read_pdf_pages(source: str | Path | BinaryIO) -> PdfContent:
    """Read a PDF through pdfplumber, mapping failures to refusal codes (BR1.7)."""
    try:
        # pdfplumber accepts a path or any file-like object at runtime; its
        # annotation only names the concrete stream types it was written for.
        with pdfplumber.open(cast(Any, source)) as pdf:
            metadata_text = " ".join(str(value) for value in (pdf.metadata or {}).values())
            pages = [
                PageContent(
                    page_number=page_number,
                    tables=tuple(_page_tables(page)),
                    text=page.extract_text() or "",
                )
                for page_number, page in enumerate(pdf.pages, start=1)
            ]
    except PDFPasswordIncorrect as exc:
        raise ExtractionRefused(
            RefusalCode.ENCRYPTED_PDF,
            "the PDF is encrypted; remove its password or upload an unlocked copy",
        ) from exc
    except ExtractionRefused:
        raise
    except Exception as exc:  # pdfplumber/pdfminer raise several unrelated types
        raise ExtractionRefused(
            RefusalCode.CORRUPT_PDF,
            f"the PDF could not be read ({type(exc).__name__}); upload a valid PDF",
        ) from exc
    if not pages:
        raise ExtractionRefused(
            RefusalCode.CORRUPT_PDF,
            "the PDF has no pages; upload a non-empty PDF",
        )
    return PdfContent(pages=pages, metadata_text=metadata_text)


# ---------------------------------------------------------------------------
# Markdown and numeric normalization
# ---------------------------------------------------------------------------


def table_to_markdown(rows: Sequence[Sequence[str]]) -> str:
    """Render a text grid as a Markdown table, escaping pipes and newlines."""
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    padded = [list(row) + [""] * (width - len(row)) for row in rows]

    def cell(value: str) -> str:
        return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()

    header = "| " + " | ".join(cell(value) for value in padded[0]) + " |"
    separator = "| " + " | ".join("---" for _ in range(width)) + " |"
    body = ["| " + " | ".join(cell(value) for value in row) + " |" for row in padded[1:]]
    return "\n".join([header, separator, *body])


def normalize_cell(cell: str) -> str:
    """Strip ``$`` and ``,`` from money and ``%`` from percentages (BR1.2)."""

    def money(match: re.Match[str]) -> str:
        return match.group(1).replace(",", "")

    return _PERCENT_RE.sub(lambda match: match.group(1), _MONEY_RE.sub(money, cell)).strip()


def _to_number(raw: str) -> float:
    return float(raw.replace(",", ""))


def parse_percent(text: str) -> float | None:
    """Return the first percentage in ``text`` as a float, else ``None``."""
    match = _PERCENT_RE.search(text)
    return float(match.group(1)) if match else None


def parse_money_values(text: str) -> list[float]:
    """Return every ``$``-prefixed amount in ``text``, in order."""
    return [_to_number(match) for match in _MONEY_RE.findall(text)]


def normalize_row(cells: Sequence[str]) -> NormalizedRow | None:
    """Turn one row into a normalized bracket, or ``None`` when unparseable.

    A row is a bracket row when it holds a percent value. ``over X but not
    over Y`` becomes ``X..Y``, ``Not over X`` becomes ``0..X``, a bare
    ``over X`` is unbounded above, and an empty upper bound is unbounded.
    """
    text = " ".join(cells)
    rate = parse_percent(text)
    if rate is None:
        return None
    match = _OVER_BUT_NOT_OVER_RE.search(text)
    if match:
        return NormalizedRow(rate, _to_number(match.group(1)), _to_number(match.group(2)))
    match = _OVER_BUT_NOT_OVER_EMPTY_RE.search(text)
    if match:
        return NormalizedRow(rate, _to_number(match.group(1)), None)
    match = _NOT_OVER_RE.search(text)
    if match:
        return NormalizedRow(rate, 0.0, _to_number(match.group(1)))
    match = _OVER_RE.search(text)
    if match:
        return NormalizedRow(rate, _to_number(match.group(1)), None)
    amounts = parse_money_values(text)
    if len(amounts) >= 2:
        return NormalizedRow(rate, amounts[0], amounts[1])
    if len(amounts) == 1:
        return NormalizedRow(rate, 0.0, amounts[0])
    return None


def normalize_table(grid: Sequence[Sequence[str]]) -> tuple[list[NormalizedRow], int]:
    """Normalize every bracket row of a table; return rows and dropped count."""
    rows: list[NormalizedRow] = []
    dropped = 0
    for row in grid:
        text = " ".join(row)
        if parse_percent(text) is None:
            continue
        normalized = normalize_row(row)
        if normalized is None:
            dropped += 1
        else:
            rows.append(normalized)
    return rows, dropped


def is_slab_candidate(grid: Sequence[Sequence[str]]) -> bool:
    """True when a row holds a percent value plus a dollar range (BR1.1, Q1)."""
    for row in grid:
        text = " ".join(row)
        if parse_percent(text) is None:
            continue
        if _MONEY_RE.search(text) or _OVER_RE.search(text) or _NOT_OVER_RE.search(text):
            return True
    return False


# ---------------------------------------------------------------------------
# Headings, deductions and tax year
# ---------------------------------------------------------------------------


def _starts_with_label(value: str, label: str) -> bool:
    value = value.strip().lower()
    if value == label:
        return True
    remainder = value[len(label) :] if value.startswith(label) else ""
    return bool(remainder) and remainder[0] in " :(\t-"


def _statuses_in_text(text: str) -> list[FilingStatus]:
    """Statuses named in ``text``, in order of appearance, without repeats."""
    lowered = text.lower()
    matches: list[tuple[int, FilingStatus]] = []
    for pattern, status in _STATUS_PATTERNS:
        for found in pattern.finditer(lowered):
            matches.append((found.start(), status))
    matches.sort()
    ordered: list[FilingStatus] = []
    for _, status in matches:
        if not ordered or ordered[-1] != status:
            ordered.append(status)
    return ordered


def _deduction_sources_from_text(
    text: str, page_number: int, tax_year: int | None
) -> list[DeductionSource]:
    """Deduction amounts from a page's prose, segmented by status labels.

    Older procedures print the deduction table as wrapping prose lines
    whose amount can sit inside the label itself ("Unmarried Individuals
    (other than Surviving Spouses $13,850 and Heads of Households)"), so
    line-by-line matching misses rows. Anchors are the filing-status label
    patterns (not the surviving-spouses or bare "single" mentions, which
    occur inside labels); each anchor's amount is the first money value
    before the next anchor.
    """
    joined = " ".join(text.split())
    anchors: list[tuple[int, int, FilingStatus]] = []
    for priority, (pattern, status) in enumerate(_STATUS_PATTERNS[:4]):
        for found in pattern.finditer(joined.lower()):
            anchors.append((found.start(), priority, status))
    anchors.sort()
    unique: list[tuple[int, FilingStatus]] = []
    for start, _priority, status in anchors:
        if not unique or unique[-1][0] != start:
            unique.append((start, status))
    sources: list[DeductionSource] = []
    for index, (start, status) in enumerate(unique):
        end = unique[index + 1][0] if index + 1 < len(unique) else len(joined)
        amounts = parse_money_values(joined[start:end])
        if amounts:
            sources.append(DeductionSource(status, amounts[0], page_number, "page-text", tax_year))
    return sources


def detect_status_headings(
    text: str, tables: Sequence[Sequence[Sequence[str]]]
) -> list[FilingStatus]:
    """Recognize filing-status names used as headings on the page."""
    lines = [line for line in text.splitlines() if line.strip()]
    cells = [cell for table in tables for row in table for cell in row if cell.strip()]
    found: list[FilingStatus] = []
    for label, status in STATUS_HEADINGS:
        if any(_starts_with_label(value, label) for value in lines) or any(
            _starts_with_label(value, label) for value in cells
        ):
            found.append(status)
    return found


def _heading_statuses(page_text: str, *, require_rows: bool = False) -> list[FilingStatus | None]:
    """The status each ``TABLE n`` heading on the page names, in order.

    ``None`` marks a numbered table whose heading names no filing status (an
    estates-and-trusts table, for example), which keeps its rows out of the
    slab sets. With ``require_rows`` a heading whose bracket rows only
    start on the next page is skipped: counting it would shift every
    earlier table on this page onto the wrong status. Table-less pages
    keep the unfiltered list so their last heading still carries forward.
    """
    lines = page_text.splitlines()
    # Real extracted text always contains the bracket lines themselves;
    # only filter on them when they are there to filter by.
    has_bracket_lines = any(line.strip().startswith(("Over $", "Not over $")) for line in lines)
    found: list[FilingStatus | None] = []
    for index, line in enumerate(lines):
        if not _TABLE_HEADING_RE.match(line):
            continue
        has_rows = False
        for following in lines[index + 1 :]:
            if _TABLE_HEADING_RE.match(following):
                break
            stripped = following.strip()
            if stripped.startswith(("Over $", "Not over $")):
                has_rows = True
                break
        if require_rows and has_bracket_lines and not has_rows:
            continue
        statuses = _statuses_in_text(line)
        found.append(statuses[0] if statuses else None)
    return found


def map_tables_to_statuses(
    pages: Sequence[PageContent], tables: Sequence[ParsedTable]
) -> dict[str, FilingStatus]:
    """Map each candidate table to the filing status its section belongs to.

    A rate table that runs past a page break continues under a heading printed
    on an earlier page, so the tables before a page's own headings inherit the
    status the previous section started with. Only slab-candidate tables are
    passed in: a non-candidate table trailing a rate table on the same page
    (the maximum-capital-gain amounts table that follows the estates-and-
    trusts table, for example) must not offset the count, or the candidate
    before it shifts into the previous status's continuation slot.
    """
    by_page: dict[int, list[ParsedTable]] = {}
    for table in tables:
        by_page.setdefault(table.page_number, []).append(table)

    mapping: dict[str, FilingStatus] = {}
    current: FilingStatus | None = None
    for page in pages:
        page_tables = by_page.get(page.page_number, [])
        all_headings = _heading_statuses(page.text)
        headings = _heading_statuses(page.text, require_rows=bool(page_tables))
        if not page_tables:
            # A heading at the foot of a page applies to the table that
            # starts the next one; carry it forward instead of dropping it.
            if headings:
                current = headings[-1]
            continue
        continued = max(0, len(page_tables) - len(headings))
        for table in page_tables[:continued]:
            if current is not None:
                mapping[table.table_id] = current
        index = continued
        for heading in headings:
            current = heading
            if index >= len(page_tables):
                continue
            if current is not None:
                mapping[page_tables[index].table_id] = current
            index += 1
        for table in page_tables[index:]:
            if current is not None:
                mapping[table.table_id] = current
        # A heading whose rows start on the next page was filtered out
        # above; it governs that next page's first table, so carry it.
        if len(all_headings) > len(headings):
            current = all_headings[-1]
    return mapping


def _explicit_year(text: str) -> int | None:
    """The year ``text`` says it governs, when it states one."""
    match = _EXPLICIT_YEAR_RE.search(text)
    return int(match.group(1)) if match else None


def detect_tax_year(
    table_texts: Sequence[str],
    page_texts: Sequence[str],
    metadata_text: str = "",
) -> int | None:
    """Detect the tax year from table headers, page text or metadata (BR1.7)."""
    # A revenue procedure states its subject year explicitly ("for taxable
    # years beginning in 2026"). Those statements outrank a passing reference
    # to the procedure it amends, which is what a bare "Rev. Proc. 2024-40"
    # mention is.
    explicit: list[int] = []
    for text in (*table_texts, *page_texts):
        explicit.extend(int(match.group(1)) for match in _EXPLICIT_YEAR_RE.finditer(text))
    if explicit:
        return max(set(explicit), key=lambda year: (explicit.count(year), year))
    for pattern in (_TAX_YEAR_RE, _REV_PROC_RE):
        for text in (*table_texts, *page_texts):
            match = pattern.search(text)
            if match:
                return int(match.group(1))
    for text in (*table_texts, *page_texts, metadata_text):
        match = _ANY_YEAR_RE.search(text)
        if match:
            return int(match.group(1))
    return None


def resolve_sample_asset(name: str) -> Path:
    """Resolve a bundled sample PDF path (BR1.9).

    Accepts a manifest key (``2024-40``) or a file name. A missing asset is a
    ``corrupt_pdf`` refusal naming the expected path.
    """
    filename = SAMPLE_DOCUMENTS.get(name, Path(name).name)
    path = SAMPLE_ASSET_DIR / filename
    if not path.is_file():
        raise ExtractionRefused(
            RefusalCode.CORRUPT_PDF,
            f"sample document not found at {path}; add the bundled PDF or upload a file",
        )
    return path


# ---------------------------------------------------------------------------
# The parser
# ---------------------------------------------------------------------------


def _source_filename(source: str | Path | BinaryIO) -> str:
    if isinstance(source, (str, Path)):
        return Path(source).name
    name = getattr(source, "name", None)
    if isinstance(name, str) and name:
        return Path(name).name
    return "upload.pdf"


class PdfPreParser:
    """Workflow W1: read a PDF, recognize candidates and normalize them."""

    def __init__(
        self,
        page_reader: PageReader = read_pdf_pages,
        max_candidate_pages: int = MAX_CANDIDATE_PAGES,
    ) -> None:
        self._page_reader = page_reader
        self._max_candidate_pages = max_candidate_pages

    def parse(
        self,
        pdf: str | Path | BinaryIO,
        document_id: str,
        uploaded_at: datetime | None = None,
    ) -> ParseResult:
        """Parse one document or raise :class:`ExtractionRefused`."""
        content = self._page_reader(pdf)
        if not content.pages:
            raise ExtractionRefused(
                RefusalCode.CORRUPT_PDF, "the PDF has no pages; upload a non-empty PDF"
            )
        if len(content.pages) > MAX_PAGE_COUNT:
            raise ExtractionRefused(
                RefusalCode.CORRUPT_PDF,
                f"the PDF has {len(content.pages)} pages, above the {MAX_PAGE_COUNT}-page limit; "
                "upload a smaller document",
            )

        tables: list[ParsedTable] = []
        grids: dict[str, TableGrid] = {}
        for page in content.pages:
            headings = detect_status_headings(page.text, page.tables)
            for index, grid in enumerate(page.tables):
                table_id = f"{document_id}:p{page.page_number}:t{index}"
                grids[table_id] = grid
                tables.append(
                    ParsedTable(
                        table_id=table_id,
                        document_id=document_id,
                        page_number=page.page_number,
                        table_index=index,
                        markdown_text=table_to_markdown(grid),
                        row_count=len(grid),
                        detected_status_headings=headings,
                    )
                )

        if not tables:
            raise ExtractionRefused(
                RefusalCode.NO_TABLES,
                "no tables were found in the PDF; upload a tax document with tables",
            )

        candidates = [
            table.model_copy(update={"is_slab_candidate": True})
            for table in tables
            if is_slab_candidate(grids[table.table_id])
        ]
        if not candidates:
            raise ExtractionRefused(
                RefusalCode.NO_TABLES,
                "no slab tables recognized; the document has no bracket table with rates "
                "and dollar ranges",
            )

        normalized: dict[str, list[NormalizedRow]] = {}
        normalized_markdown: dict[str, str] = {}
        dropped_rows = 0
        for table in candidates:
            grid = grids[table.table_id]
            rows, dropped = normalize_table(grid)
            normalized[table.table_id] = rows
            dropped_rows += dropped
            normalized_markdown[table.table_id] = table_to_markdown(
                [[normalize_cell(cell) for cell in row] for row in grid]
            )

        warnings: list[str] = []
        if dropped_rows:
            warnings.append(f"{dropped_rows} unparseable candidate row(s) dropped")

        # Map only the slab candidates: unrelated tables sharing a page with
        # a rate table would otherwise offset the per-page table count and
        # mislabel the candidate after them (see map_tables_to_statuses).
        table_status = map_tables_to_statuses(content.pages, candidates)
        deductions = self._detect_deductions(content.pages, tables)
        kept, cap_warnings = self._cap_candidate_pages(candidates, deductions)
        warnings.extend(cap_warnings)

        # The governing-year statement can sit on a prose page with no
        # candidate table, so detection reads every page's text; explicit
        # statements still outrank passing references (FR2.1).
        tax_year = detect_tax_year(
            [table.markdown_text for table in kept],
            [page.text for page in content.pages],
            content.metadata_text,
        )
        if tax_year is None:
            raise ExtractionRefused(
                RefusalCode.UNKNOWN_YEAR,
                "no tax year was found in the tables, page text or metadata; upload a document "
                "that names its tax year",
            )

        document = TaxDocument(
            document_id=document_id,
            filename=_source_filename(pdf),
            tax_year=tax_year,
            page_count=len(content.pages),
            table_count=len(tables),
            uploaded_at=uploaded_at or datetime.now(UTC),
        )
        detected: list[FilingStatus] = []
        for table in kept:
            for status in table.detected_status_headings:
                if status not in detected:
                    detected.append(status)

        logger.info(
            "pre-parse document=%s pages=%d tables=%d candidates=%d kept=%d dropped_rows=%d",
            document_id,
            len(content.pages),
            len(tables),
            len(candidates),
            len(kept),
            dropped_rows,
        )
        return ParseResult(
            document=document,
            candidate_tables=kept,
            normalized_tables=normalized,
            normalized_markdown=normalized_markdown,
            deductions=deductions,
            detected_statuses=detected,
            table_status=table_status,
            page_texts={page.page_number: page.text for page in content.pages},
            dropped_rows=dropped_rows,
            warnings=warnings,
        )

    @staticmethod
    def _detect_deductions(
        pages: Sequence[PageContent], tables: Sequence[ParsedTable]
    ) -> list[DeductionSource]:
        table_ids = {(table.page_number, table.table_index): table.table_id for table in tables}
        sources: list[DeductionSource] = []
        for page in pages:
            page_in_context = bool(_DEDUCTION_CONTEXT_RE.search(page.text))
            page_year = _explicit_year(page.text)
            for index, grid in enumerate(page.tables):
                table_id = table_ids[(page.page_number, index)]
                table_text = " ".join(" ".join(row) for row in grid)
                if not (page_in_context or _DEDUCTION_CONTEXT_RE.search(table_text)):
                    continue
                for row in grid:
                    text = " ".join(row)
                    statuses = _statuses_in_text(text)
                    amounts = parse_money_values(text)
                    if not statuses or not amounts:
                        continue
                    if len(statuses) == len(amounts):
                        pairs = list(zip(statuses, amounts, strict=True))
                    elif len(amounts) == 1:
                        # A long statutory phrasing naming several statuses with
                        # one amount is about the status the row leads with.
                        pairs = [(statuses[0], amounts[0])]
                    else:
                        continue
                    sources.extend(
                        DeductionSource(status, amount, page.page_number, table_id, page_year)
                        for status, amount in pairs
                    )
            if not page_in_context:
                continue
            sources.extend(_deduction_sources_from_text(page.text, page.page_number, page_year))
        deduped: list[DeductionSource] = []
        seen: set[tuple[FilingStatus | None, float, int]] = set()
        for source in sources:
            key = (source.filing_status, source.amount, source.page_number)
            if key not in seen:
                seen.add(key)
                deduped.append(source)
        return deduped

    def _cap_candidate_pages(
        self,
        candidates: Sequence[ParsedTable],
        deductions: Sequence[DeductionSource],
    ) -> tuple[list[ParsedTable], list[str]]:
        pages = sorted({table.page_number for table in candidates})
        if len(pages) <= self._max_candidate_pages:
            return list(candidates), []
        status_pages = {table.page_number for table in candidates if table.detected_status_headings}
        deduction_pages = {source.page_number for source in deductions}

        def priority(page: int) -> tuple[int, int]:
            if page in status_pages and page in deduction_pages:
                return (0, page)
            if page in status_pages or page in deduction_pages:
                return (1, page)
            return (2, page)

        kept = set(sorted(pages, key=priority)[: self._max_candidate_pages])
        dropped = [page for page in pages if page not in kept]
        warning = f"candidate page cap: kept pages {sorted(kept)}, dropped pages {dropped}"
        return [table for table in candidates if table.page_number in kept], [warning]
