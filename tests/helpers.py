"""Shared test doubles and fixtures data for the U1 suite.

No test here touches a live model server or the network: the model is a fake
implementing ``ModelClientPort`` and persistence is in memory implementing
``PersistencePort``.
"""

from __future__ import annotations

import io
import json
from collections.abc import Iterable
from typing import Any

from u1_extraction.errors import PersistenceError
from u1_extraction.models import FilingStatus, SlabSet, TaxDocument
from u1_extraction.parser import PageContent, PdfContent, table_to_markdown

# ---------------------------------------------------------------------------
# Sample document content (transcribed Rev. Proc. style pages)
# ---------------------------------------------------------------------------

SAMPLE_PAGE_TEXT = "Tax year 2025\nSingle\nMarried Filing Jointly\n"

SAMPLE_BRACKET_GRID: list[list[str]] = [
    ["If Taxable Income Is:", "The Tax Is:"],
    ["Over $0 but not over $11,600", "10% of the amount over $0"],
    ["Over $11,600 but not over $47,150", "12% of the amount over $11,600"],
    ["Over $47,150", "22% of the amount over $47,150"],
]

SAMPLE_DEDUCTION_GRID: list[list[str]] = [
    ["Filing Status", "Standard Deduction"],
    ["Single", "$14,600"],
    ["Married Filing Jointly", "$29,200"],
]

SAMPLE_MARKDOWN_TABLES = table_to_markdown(SAMPLE_BRACKET_GRID)


def sample_pages(
    *,
    tables: Iterable[list[list[str]]] | None = None,
    text: str = SAMPLE_PAGE_TEXT,
) -> list[PageContent]:
    """One page holding the given tables (default: bracket plus deduction)."""
    grids = [SAMPLE_BRACKET_GRID, SAMPLE_DEDUCTION_GRID] if tables is None else list(tables)
    return [PageContent(page_number=1, tables=tuple(grids), text=text)]


def page_reader_for(pages: list[PageContent], metadata_text: str = "") -> Any:
    """A ``PageReader`` returning fixed pages."""

    def reader(source: Any) -> PdfContent:
        return PdfContent(pages=pages, metadata_text=metadata_text)

    return reader


# ---------------------------------------------------------------------------
# Model fake
# ---------------------------------------------------------------------------


def model_reply(payload: Any) -> dict[str, Any]:
    """Wrap a payload (dict or raw string) as an OpenAI-compatible reply."""
    content = payload if isinstance(payload, str) else json.dumps(payload)
    return {"choices": [{"message": {"content": content}}]}


VALID_REPLY: dict[str, Any] = {
    "slab_sets": [
        {
            "filing_status": "single",
            "standard_deduction": 14600,
            "brackets": [
                {"rate_pct": 10, "min_income": 0, "max_income": 11600},
                {"rate_pct": 12, "min_income": 11600, "max_income": 47150},
                {"rate_pct": 22, "min_income": 47150, "max_income": None},
            ],
        },
        {
            "filing_status": "married_joint",
            "standard_deduction": 29200,
            "brackets": [
                {"rate_pct": 10, "min_income": 0, "max_income": 23200},
                {"rate_pct": 12, "min_income": 23200, "max_income": 94300},
                {"rate_pct": 22, "min_income": 94300, "max_income": None},
            ],
        },
    ]
}


class FakeModelClient:
    """Implements ``ModelClientPort`` from queued replies and errors."""

    def __init__(
        self,
        replies: Iterable[dict[str, Any]] | None = None,
        errors: Iterable[BaseException] | None = None,
    ) -> None:
        self.replies = list(replies or [])
        self.errors = list(errors or [])
        self.calls: list[dict[str, Any]] = []

    def chat(
        self,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        self.calls.append(
            {"messages": messages, "response_format": response_format, "tools": tools}
        )
        if self.errors:
            raise self.errors.pop(0)
        if not self.replies:
            raise AssertionError("FakeModelClient has no reply queued")
        return self.replies.pop(0)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.0, 0.0, 0.0] for _ in texts]


# ---------------------------------------------------------------------------
# Persistence fakes
# ---------------------------------------------------------------------------


class MemoryPersistence:
    """Implements ``PersistencePort`` with transactional replace semantics."""

    def __init__(self) -> None:
        self.documents: dict[str, TaxDocument] = {}
        self.slab_sets: dict[tuple[int, FilingStatus], SlabSet] = {}
        self.fail_on_save = False

    def save_document(self, doc: TaxDocument) -> None:
        if self.fail_on_save:
            raise PersistenceError("in-memory persistence was told to fail")
        self.documents[doc.document_id] = doc

    def save_slab_set(self, slabs: SlabSet) -> None:
        if self.fail_on_save:
            raise PersistenceError("in-memory persistence was told to fail")
        key = (slabs.tax_year, slabs.filing_status)
        previous = self.slab_sets.get(key)
        try:
            self.slab_sets[key] = slabs
        except BaseException:
            if previous is None:
                self.slab_sets.pop(key, None)
            else:
                self.slab_sets[key] = previous
            raise

    def get_slabs(self, tax_year: int, filing_status: FilingStatus) -> SlabSet | None:
        return self.slab_sets.get((tax_year, filing_status))

    def list_slab_sets(self) -> list[SlabSet]:
        return list(self.slab_sets.values())


# ---------------------------------------------------------------------------
# A tiny real PDF for the pdfplumber boundary
# ---------------------------------------------------------------------------


def build_pdf_bytes(content: str) -> bytes:
    """Build a one-page PDF whose content stream is ``content``."""
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>"
        ),
        f"<< /Length {len(content.encode())} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets: list[int] = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()
    return out


TINY_PDF_CONTENT = """
BT /F1 10 Tf 72 760 Td (Tax year 2025) Tj ET
0.5 w
72 700 m 272 700 l S
72 720 m 272 720 l S
72 740 m 272 740 l S
72 700 m 72 740 l S
172 700 m 172 740 l S
272 700 m 272 740 l S
BT /F1 10 Tf 80 724 Td (Rate) Tj 100 0 Td (Income) Tj ET
BT /F1 10 Tf 80 704 Td (10%) Tj 100 0 Td (Over $0) Tj ET
"""


def tiny_pdf() -> io.BytesIO:
    """A one-page, one-table PDF matching ``TINY_PDF_CONTENT``."""
    return io.BytesIO(build_pdf_bytes(TINY_PDF_CONTENT))
