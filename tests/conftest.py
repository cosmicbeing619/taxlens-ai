"""Fixtures for the U1 extraction suite (no network, no live model)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from u1_extraction.parser import PageContent

from .helpers import (
    SAMPLE_MARKDOWN_TABLES,
    FakeModelClient,
    MemoryPersistence,
    model_reply,
    page_reader_for,
    sample_pages,
    tiny_pdf,
)


@pytest.fixture
def sample_markdown_tables() -> str:
    """Markdown transcribed from the sample Rev. Proc. pages."""
    return SAMPLE_MARKDOWN_TABLES


@pytest.fixture
def sample_pages_fixture() -> list[PageContent]:
    """Two tables (brackets and standard deduction) on one page."""
    return sample_pages()


@pytest.fixture
def make_page_reader() -> Callable[..., Any]:
    """Factory: ``make_page_reader(pages)`` returns a ``PageReader``."""
    return page_reader_for


@pytest.fixture
def make_reply() -> Callable[[Any], dict[str, Any]]:
    """Factory: wrap a payload as a model reply."""
    return model_reply


@pytest.fixture
def fake_model_client() -> FakeModelClient:
    """A ``ModelClientPort`` fake; queue replies and errors in each test."""
    return FakeModelClient()


@pytest.fixture
def memory_persistence() -> MemoryPersistence:
    """A ``PersistencePort`` fake with transactional replace semantics."""
    return MemoryPersistence()


@pytest.fixture
def tiny_pdf_file() -> Any:
    """A one-page, one-table PDF as an in-memory file object."""
    return tiny_pdf()
