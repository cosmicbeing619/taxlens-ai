"""Retrieval: RRF determinism, the relevance floor and re-indexing (BR2.6)."""

from __future__ import annotations

import pytest

from u2_api.models import DocumentChunk
from u2_api.retrieval import (
    IndexSection,
    Retriever,
    build_chunks,
    chunk_text,
    reciprocal_rank_fusion,
)
from u2_api.store import Store

from .helpers import FakeModelClient


def chunk(chunk_id: str, text: str) -> DocumentChunk:
    return DocumentChunk(chunk_id=chunk_id, document_id="doc-1", tax_year=2025, page=1, text=text)


def test_chunk_text_keeps_short_text_whole() -> None:
    assert chunk_text("  a single sentence.  ") == ["a single sentence."]
    assert chunk_text("   ") == []


def test_chunk_text_bounds_every_piece() -> None:
    long_text = " ".join(f"Sentence number {index} about tax rules." for index in range(80))
    pieces = chunk_text(long_text, max_chars=120)
    assert len(pieces) > 1
    assert all(0 < len(piece) <= 120 for piece in pieces)
    assert "Sentence number 79" in " ".join(pieces)


def test_build_chunks_carries_provenance() -> None:
    chunks = build_chunks("doc-1", 2025, 4, "one. two. three.", "Single", start_index=2)
    assert chunks[0].chunk_id == "doc-1:p4:c2"
    assert chunks[0].tax_year == 2025
    assert chunks[0].page == 4
    assert chunks[0].section_title == "Single"


def test_rrf_scores_add_across_lists() -> None:
    scores = reciprocal_rank_fusion(["a", "b"], ["b", "c"], k=60)
    assert scores["a"] == pytest.approx(1 / 61)
    assert scores["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert scores["c"] == pytest.approx(1 / 62)
    ordered = sorted(scores, key=lambda key: (-scores[key], key))
    assert ordered == ["b", "a", "c"]


def _index_three(store: Store) -> None:
    store.save_chunks(
        "doc-1",
        [
            chunk("c1", "the standard deduction"),
            chunk("c2", "married filing jointly brackets"),
            chunk("c3", "unrelated words"),
        ],
        {
            "c1": [1.0, 0.0, 0.0, 0.0],
            "c2": [0.8, 0.6, 0.0, 0.0],
            "c3": [0.0, 1.0, 0.0, 0.0],
        },
        "m",
    )


def test_retrieve_is_deterministic_and_applies_the_floor(
    store: Store, fake_model: FakeModelClient
) -> None:
    _index_three(store)
    fake_model.embed_fn = lambda text: [1.0, 0.0, 0.0, 0.0]
    retriever = Retriever(store, fake_model)
    first = retriever.retrieve("deduction")
    second = retriever.retrieve("deduction")
    assert [hit.chunk.chunk_id for hit in first] == ["c1", "c2"]
    assert [hit.chunk.chunk_id for hit in first] == [hit.chunk.chunk_id for hit in second]
    assert first[0].bm25_matched is True
    assert first[1].cosine == pytest.approx(0.8)


def test_retrieve_ties_break_on_chunk_id(store: Store, fake_model: FakeModelClient) -> None:
    # "a" matches FTS only (no vector), "b" matches the vector list only: equal RRF.
    store.save_chunks(
        "doc-1",
        [chunk("a", "alpha"), chunk("b", "beta")],
        {"b": [1.0, 0.0, 0.0, 0.0]},
        "m",
    )
    fake_model.embed_fn = lambda text: [1.0, 0.0, 0.0, 0.0]
    hits = Retriever(store, fake_model).retrieve("alpha")
    assert [hit.chunk.chunk_id for hit in hits] == ["a", "b"]
    assert hits[0].score == pytest.approx(hits[1].score)


def test_retrieve_returns_nothing_when_the_floor_is_not_met(
    store: Store, fake_model: FakeModelClient
) -> None:
    _index_three(store)
    fake_model.embed_fn = lambda text: [0.0, 0.0, 1.0, 0.0]
    assert Retriever(store, fake_model).retrieve("nothing matches here") == []


def test_retrieve_with_no_index_is_empty(store: Store, fake_model: FakeModelClient) -> None:
    assert Retriever(store, fake_model).retrieve("anything") == []


def test_search_after_wipe_and_eviction_finds_nothing(
    store: Store, fake_model: FakeModelClient
) -> None:
    fake_model.embed_fn = lambda text: [1.0, 0.0, 0.0, 0.0]  # noqa: E731 - test seam
    retriever = Retriever(store, fake_model)
    retriever.index_document(
        "doc-2024",
        2024,
        [IndexSection(page=1, text="evicted2024 deduction rule", section_title="S")],
    )
    retriever.index_document(
        "doc-2025",
        2025,
        [IndexSection(page=1, text="retained2025 deduction rule", section_title="S")],
    )
    # Evicting 2024 removes its chunks from both indexes (FR5.4/FR6.5).
    store.delete_year_cascade(2024)
    assert store.search_fts("evicted2024", 5) == []
    assert all(hit.chunk.document_id != "doc-2024" for hit in retriever.retrieve("evicted2024"))
    assert all(hit.chunk.tax_year == 2025 for hit in retriever.retrieve("retained2025"))
    # After a wipe, search finds nothing at all.
    store.wipe_all()
    assert retriever.retrieve("retained2025") == []
    assert store.search_fts("retained2025", 5) == []


def test_index_document_embeds_and_replaces(store: Store, fake_model: FakeModelClient) -> None:
    fake_model.embed_fn = lambda text: [1.0, 0.0, 0.0, 0.0]
    retriever = Retriever(store, fake_model)
    first = retriever.index_document(
        "doc-1", 2025, [IndexSection(page=1, text="old deduction rule", section_title="S")]
    )
    assert [item.chunk_id for item in first] == ["doc-1:p1:c0"]
    retriever.index_document("doc-1", 2025, [IndexSection(page=2, text="new exemption rule")])
    assert [item.text for item in store.list_chunks()] == ["new exemption rule"]
    assert store.search_fts("old", 5) == []


def test_index_document_batches_embedding_calls(store: Store, fake_model: FakeModelClient) -> None:
    text = " ".join(f"Rule number {i} " + "word " * 250 + "." for i in range(40))
    retriever = Retriever(store, fake_model)
    chunks = retriever.index_document("doc-1", 2025, [IndexSection(page=1, text=text)])
    assert len(chunks) > 32
    assert len(fake_model.embed_calls) > 1
    assert all(len(call) <= 32 for call in fake_model.embed_calls)
    assert sum(len(call) for call in fake_model.embed_calls) == len(chunks)


def test_index_document_with_no_sections_clears(store: Store, fake_model: FakeModelClient) -> None:
    store.save_chunks("doc-1", [chunk("c1", "old")], {"c1": [1.0, 0.0, 0.0, 0.0]}, "m")
    retriever = Retriever(store, fake_model)
    assert retriever.index_document("doc-1", 2025, []) == []
    assert store.list_chunks() == []


def test_embedding_count_mismatch_is_rejected(store: Store, fake_model: FakeModelClient) -> None:
    fake_model.embed = lambda texts: []  # type: ignore[method-assign]
    retriever = Retriever(store, fake_model)
    with pytest.raises(ValueError, match="embeddings"):
        retriever.index_document("doc-1", 2025, [IndexSection(page=1, text="a rule")])
