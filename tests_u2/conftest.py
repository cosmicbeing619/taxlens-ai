"""Fixtures for the U2 suite (no network, no live model)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from u1_extraction.models import SlabSet
from u2_api.config import Settings
from u2_api.main import create_app
from u2_api.store import Store

from .helpers import FakeModelClient, FakePipeline, default_outcome, make_slab_set

#: Small vectors keep the sqlite-vec table cheap in tests.
TEST_DIMENSIONS = 4


@pytest.fixture
def store(tmp_path: Path) -> Iterator[Store]:
    """A migrated SQLite store in a temporary file."""
    instance = Store(tmp_path / "taxlens.db", embedding_dimensions=TEST_DIMENSIONS)
    instance.migrate()
    yield instance
    instance.close()


@pytest.fixture
def fake_model() -> FakeModelClient:
    """A ``ModelClientPort`` fake; queue replies, errors and vectors per test."""
    return FakeModelClient()


@pytest.fixture
def sample_slab_set() -> SlabSet:
    """A small two-bracket set with a deduction."""
    return make_slab_set()


@pytest.fixture
def fake_u1(sample_slab_set: SlabSet) -> FakePipeline:
    """A pipeline fake returning a known slab set."""
    return FakePipeline(outcome=default_outcome(sample_slab_set))


@pytest.fixture
def app_client(
    store: Store, fake_model: FakeModelClient, fake_u1: FakePipeline, tmp_path: Path
) -> Iterator[TestClient]:
    """A TestClient over a temp SQLite file and the fakes."""
    app = create_app(
        Settings(db_path=tmp_path / "unused.db"),
        store=store,
        model_client=fake_model,
        extraction_pipeline=fake_u1,
    )
    with TestClient(app) as client:
        yield client
