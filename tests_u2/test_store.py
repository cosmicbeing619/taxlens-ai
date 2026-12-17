"""Storage: migrations, transactions, FTS + vectors and durability (NFR6.1)."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from u1_extraction.errors import PersistenceError
from u1_extraction.models import FilingStatus, TaxDocument
from u2_api.models import (
    Citation,
    ConversationTurn,
    DocumentChunk,
    ToolCall,
    TurnRole,
)
from u2_api.store import Store

from .helpers import make_slab_set

SINGLE = FilingStatus.SINGLE


def document(document_id: str = "doc-1") -> TaxDocument:
    return TaxDocument(
        document_id=document_id,
        filename="tax.pdf",
        tax_year=2025,
        page_count=1,
        table_count=2,
        uploaded_at=datetime.now(UTC),
    )


def chunk(chunk_id: str = "c1", text: str = "standard deduction text") -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id="doc-1",
        tax_year=2025,
        page=1,
        section_title="Single",
        text=text,
    )


def turn(turn_id: str, role: TurnRole, created_at: datetime) -> ConversationTurn:
    return ConversationTurn(
        turn_id=turn_id,
        role=role,
        content=f"content of {turn_id}",
        created_at=created_at,
        tool_calls=(
            [
                ToolCall(
                    turn_id=turn_id, name="calculate_tax", args={"income": 1}, result={"tax": "1"}
                )
            ]
            if role is TurnRole.ASSISTANT
            else []
        ),
    )


def test_migrate_is_idempotent(store: Store) -> None:
    store.migrate()
    store.migrate()
    assert store.list_slab_sets() == []
    assert store.count_documents() == 0


def test_document_round_trip_and_update(store: Store) -> None:
    store.save_document(document())
    store.save_document(document())  # same id: replace, never duplicate
    assert store.count_documents() == 1
    assert store.latest_year() is None


def test_slab_set_round_trip(store: Store) -> None:
    slabs = make_slab_set()
    store.save_slab_set(slabs)
    assert store.get_slabs(2025, SINGLE) == slabs
    assert store.list_slab_sets() == [slabs]
    assert store.latest_year() == 2025
    assert store.get_slabs(2024, SINGLE) is None


def test_save_slab_set_replaces_the_pair(store: Store) -> None:
    first = make_slab_set(slab_set_id="first")
    second = make_slab_set(slab_set_id="second")
    store.save_slab_set(first)
    store.save_slab_set(second)
    assert store.get_slabs(2025, SINGLE) == second
    assert len(store.list_slab_sets()) == 1


def test_save_slab_set_rolls_back_on_error(store: Store) -> None:
    good = make_slab_set(slab_set_id="good")
    store.save_slab_set(good)
    broken = make_slab_set(slab_set_id="broken")
    broken = broken.model_copy(update={"brackets": [broken.brackets[0], broken.brackets[0]]})
    with pytest.raises(PersistenceError):
        store.save_slab_set(broken)
    assert store.get_slabs(2025, SINGLE) == good


def test_chunks_fts_and_vectors(store: Store) -> None:
    first = chunk("c1", "the standard deduction for single filers")
    second = chunk("c2", "married filing jointly brackets")
    store.save_chunks(
        "doc-1",
        [first, second],
        {"c1": [1.0, 0.0, 0.0, 0.0], "c2": [0.0, 1.0, 0.0, 0.0]},
        "fake-embedding-model",
    )
    assert store.list_chunks() == [first, second]
    assert store.get_chunk("c1") == first
    assert store.get_chunk("missing") is None
    assert [chunk_id for chunk_id, _ in store.search_fts("deduction", 5)] == ["c1"]
    assert store.search_fts("   ", 5) == []
    vectors = store.search_vectors([1.0, 0.0, 0.0, 0.0], 2)
    assert [chunk_id for chunk_id, _ in vectors] == ["c1", "c2"]
    assert vectors[0][1] == pytest.approx(1.0)
    assert store.search_vectors([1.0, 0.0], 2) == []


def test_reindexing_replaces_the_document(store: Store) -> None:
    store.save_chunks(
        "doc-1", [chunk("old", "obsolete deduction words")], {"old": [1.0, 0.0, 0.0, 0.0]}, "m"
    )
    store.save_chunks(
        "doc-1", [chunk("new", "current exemption words")], {"new": [1.0, 0.0, 0.0, 0.0]}, "m"
    )
    assert [item.chunk_id for item in store.list_chunks()] == ["new"]
    assert store.search_fts("obsolete", 5) == []
    assert [chunk_id for chunk_id, _ in store.search_vectors([1.0, 0.0, 0.0, 0.0], 5)] == ["new"]


def test_embedding_dimension_mismatch_is_a_persistence_error(store: Store) -> None:
    with pytest.raises(PersistenceError, match="dimensions"):
        store.save_chunks("doc-1", [chunk()], {"c1": [1.0, 2.0]}, "m")


def test_turns_tool_calls_citations_and_reset(store: Store) -> None:
    now = datetime.now(UTC)
    user = turn("t1", TurnRole.USER, now)
    assistant = turn("t2", TurnRole.ASSISTANT, now + timedelta(milliseconds=1))
    store.save_turn(user)
    store.save_turn(assistant)
    turns = store.list_turns()
    assert [item.turn_id for item in turns] == ["t1", "t2"]
    assert turns[1].tool_calls[0].name == "calculate_tax"
    assert [item.turn_id for item in store.latest_turns(1)] == ["t2"]
    assert store.latest_turns(0) == []
    citation = Citation(citation_id="cit-1", turn_id="t2", doc_year=2025, page=4, target_row="22%")
    store.save_citations([citation])
    assert store.list_citations("t2") == [citation]
    store.clear_turns()
    assert store.count_turns() == 0
    assert store.list_citations("t2") == []


def tax_document(document_id: str, tax_year: int) -> TaxDocument:
    return TaxDocument(
        document_id=document_id,
        filename=f"{tax_year}.pdf",
        tax_year=tax_year,
        page_count=1,
        table_count=1,
        uploaded_at=datetime.now(UTC),
    )


def year_chunk(chunk_id: str, document_id: str, tax_year: int, text: str) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id=document_id,
        tax_year=tax_year,
        page=1,
        section_title="Single",
        text=text,
    )


def test_retained_years_follow_completion_not_value_order(store: Store) -> None:
    store.save_document(tax_document("doc-2025", 2025))
    store.save_document(tax_document("doc-2024", 2024))
    store.save_document(tax_document("doc-2026", 2026))
    assert store.retained_years() == [2025, 2024, 2026]
    assert store.has_tax_year(2024)
    assert not store.has_tax_year(2023)


def test_citation_chunk_id_round_trips(store: Store) -> None:
    now = datetime.now(UTC)
    store.save_turn(turn("t1", TurnRole.ASSISTANT, now))
    citation = Citation(
        citation_id="cit-9", turn_id="t1", doc_year=2025, page=2, chunk_id="chunk-9"
    )
    store.save_citations([citation])
    assert store.list_citations("t1") == [citation]


def test_wipe_all_empties_every_table_and_the_raw_file(tmp_path: Path) -> None:
    db_path = tmp_path / "wipe.db"
    instance = Store(db_path, embedding_dimensions=4)
    instance.migrate()
    marker = "ZEBRAWIPEDMARKER12345"
    instance.save_document(document())
    instance.save_slab_set(make_slab_set())
    instance.save_chunks(
        "doc-1",
        [chunk("marked", f"the {marker} deduction rule")],
        {"marked": [1.0, 0.0, 0.0, 0.0]},
        "m",
    )
    now = datetime.now(UTC)
    instance.save_turn(turn("t1", TurnRole.ASSISTANT, now))
    instance.save_citations(
        [Citation(citation_id="c1", turn_id="t1", doc_year=2025, page=1, chunk_id="marked")]
    )
    epoch_before = instance.current_epoch()
    instance.wipe_all()
    assert instance.current_epoch() == epoch_before + 1
    assert instance.count_documents() == 0
    assert instance.list_slab_sets() == []
    assert instance.list_chunks() == []
    assert instance.search_fts("ZEBRAWIPEDMARKER12345", 5) == []
    assert instance.search_vectors([1.0, 0.0, 0.0, 0.0], 5) == []
    assert instance.count_turns() == 0
    assert instance.list_citations("t1") == []
    assert instance.retained_years() == []
    instance.wipe_all()  # idempotent on an empty store
    assert instance.current_epoch() == epoch_before + 2
    instance.close()
    raw = db_path.read_bytes()
    wal_path = Path(f"{db_path}-wal")
    if wal_path.exists():
        raw += wal_path.read_bytes()
    assert marker.encode() not in raw


def test_delete_year_cascade_removes_only_that_year(store: Store) -> None:
    now = datetime.now(UTC)
    store.save_document(tax_document("doc-2024", 2024))
    store.save_document(tax_document("doc-2025", 2025))
    store.save_slab_set(make_slab_set(tax_year=2024, document_id="doc-2024"))
    store.save_slab_set(make_slab_set(tax_year=2025, document_id="doc-2025"))
    store.save_chunks(
        "doc-2024",
        [year_chunk("old-chunk", "doc-2024", 2024, "evicted2024 marker rule")],
        {"old-chunk": [1.0, 0.0, 0.0, 0.0]},
        "m",
    )
    store.save_chunks(
        "doc-2025",
        [year_chunk("new-chunk", "doc-2025", 2025, "retained2025 marker rule")],
        {"new-chunk": [0.0, 1.0, 0.0, 0.0]},
        "m",
    )

    def assistant_turn(turn_id: str, tool_year: int, offset_ms: int) -> ConversationTurn:
        return ConversationTurn(
            turn_id=turn_id,
            role=TurnRole.ASSISTANT,
            content=f"answer {turn_id}",
            created_at=now + timedelta(milliseconds=offset_ms),
            tool_calls=[
                ToolCall(
                    turn_id=turn_id,
                    name="calculate_tax",
                    args={"income": 1000, "filing_status": "single", "tax_year": tool_year},
                    result={"tax": "1"},
                )
            ],
        )

    store.save_turn(assistant_turn("t-old", 2024, 0))
    store.save_turn(assistant_turn("t-both", 2025, 1))
    store.save_turn(assistant_turn("t-keep", 2025, 2))
    store.save_citations(
        [
            Citation(citation_id="cit-old", turn_id="t-old", doc_year=2024, page=1),
            Citation(citation_id="cit-both", turn_id="t-both", doc_year=2024, page=1),
            Citation(
                citation_id="cit-keep",
                turn_id="t-keep",
                doc_year=2025,
                page=1,
                chunk_id="new-chunk",
            ),
        ]
    )

    store.delete_year_cascade(2024)

    assert store.get_slabs(2024, SINGLE) is None
    assert store.get_slabs(2025, SINGLE) is not None
    assert store.retained_years() == [2025]
    assert [item.chunk_id for item in store.list_chunks()] == ["new-chunk"]
    assert store.search_fts("evicted2024", 5) == []
    assert [cid for cid, _ in store.search_vectors([1.0, 0.0, 0.0, 0.0], 5)] == ["new-chunk"]
    # Turns referencing 2024 (by tool args or citation) go whole; the 2025 turn stays.
    assert [item.turn_id for item in store.list_turns()] == ["t-keep"]
    assert store.list_citations("t-keep")[0].chunk_id == "new-chunk"
    assert store.list_citations("t-both") == []


def test_legacy_store_is_migrated_in_place(tmp_path: Path) -> None:
    # A store written before upload_order/chunk_id existed (the shipped
    # taxlens.db shape) gains both columns idempotently; existing rows keep
    # their uploaded_at completion order.
    db_path = tmp_path / "legacy.db"
    legacy = sqlite3.connect(str(db_path))
    legacy.execute("""
        CREATE TABLE documents (
            document_id TEXT PRIMARY KEY, filename TEXT NOT NULL,
            tax_year INTEGER NOT NULL, page_count INTEGER NOT NULL,
            table_count INTEGER NOT NULL, uploaded_at TEXT NOT NULL
        )
        """)
    legacy.execute("""
        CREATE TABLE citations (
            citation_id TEXT PRIMARY KEY, turn_id TEXT NOT NULL,
            doc_year INTEGER NOT NULL, page INTEGER NOT NULL, target_row TEXT
        )
        """)
    legacy.executemany(
        "INSERT INTO documents VALUES (?, ?, ?, 1, 1, ?)",
        [
            ("doc-2025", "2025.pdf", 2025, "2026-01-02T00:00:00+00:00"),
            ("doc-2026", "2026.pdf", 2026, "2026-01-01T00:00:00+00:00"),
        ],
    )
    legacy.commit()
    legacy.close()

    migrated = Store(db_path, embedding_dimensions=4)
    try:
        migrated.migrate()
        migrated.migrate()
        assert migrated.retained_years() == [2026, 2025]
        migrated.save_turn(turn("t1", TurnRole.USER, datetime.now(UTC)))
        citation = Citation(
            citation_id="cit-1", turn_id="t1", doc_year=2025, page=1, chunk_id="chunk-1"
        )
        migrated.save_citations([citation])
        assert migrated.list_citations("t1") == [citation]
    finally:
        migrated.close()


def test_a_second_connection_sees_the_persisted_data(store: Store, tmp_path: Path) -> None:
    slabs = make_slab_set()
    store.save_slab_set(slabs)
    store.save_document(document())
    reopened = Store(tmp_path / "taxlens.db", embedding_dimensions=4)
    try:
        reopened.migrate()
        assert reopened.get_slabs(2025, SINGLE) == slabs
        assert reopened.count_documents() == 1
    finally:
        reopened.close()


def _save_with_wipe_after_epoch_check(
    store: Store, monkeypatch: pytest.MonkeyPatch, save: Callable[[], None]
) -> list[BaseException]:
    """Pause a save just after its epoch check, then wipe on another thread.

    The check seam is wrapped so the saver signals that it passed the check
    and waits; the main thread then starts a wipe. With the check inside the
    store lock (R-01) the wipe cannot land between check and write: it
    serialises after the save, the save reports no error, and the final
    store is empty rather than holding a resurrecting row.
    """
    check_passed = threading.Event()
    release_save = threading.Event()
    wipe_attempted = threading.Event()
    original_check = Store._check_write_epoch

    def pausing_check(self_store: Store) -> None:
        original_check(self_store)
        check_passed.set()
        release_save.wait(timeout=5)

    monkeypatch.setattr(Store, "_check_write_epoch", pausing_check)
    store.begin_operation()
    errors: list[BaseException] = []

    def run_save() -> None:
        try:
            save()
        except BaseException as exc:
            errors.append(exc)

    def run_wipe() -> None:
        wipe_attempted.set()
        store.wipe_all()

    saver = threading.Thread(target=run_save, daemon=True)
    wiper = threading.Thread(target=run_wipe, daemon=True)
    try:
        saver.start()
        assert check_passed.wait(timeout=5), "the save never reached the epoch check"
        wiper.start()
        assert wipe_attempted.wait(timeout=5), "the wipe was never attempted"
        release_save.set()
        saver.join(timeout=5)
        wiper.join(timeout=5)
        assert not saver.is_alive()
        assert not wiper.is_alive()
    finally:
        release_save.set()
        store.end_operation()
    return errors


@pytest.mark.parametrize(
    "operation",
    ["document", "slab_set", "chunks", "turn", "citations", "upload_recorded"],
)
def test_wipe_between_epoch_check_and_write_leaves_the_store_empty(
    store: Store, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    now = datetime.now(UTC)
    # A turn exists before the save for the citations case (its FK target);
    # the wipe at the end of every case removes it again.
    store.save_turn(turn("t-seed", TurnRole.USER, now))
    saves: dict[str, Callable[[], None]] = {
        "document": lambda: store.save_document(document()),
        "slab_set": lambda: store.save_slab_set(make_slab_set()),
        "chunks": lambda: store.save_chunks("doc-1", [chunk()], {"c1": [1.0, 0.0, 0.0, 0.0]}, "m"),
        "turn": lambda: store.save_turn(turn("t1", TurnRole.USER, now)),
        "citations": lambda: store.save_citations(
            [Citation(citation_id="cit-1", turn_id="t-seed", doc_year=2025, page=1)]
        ),
        "upload_recorded": lambda: store.ensure_upload_recorded("doc-9", 2025, "tax.pdf"),
    }
    errors = _save_with_wipe_after_epoch_check(store, monkeypatch, saves[operation])
    assert errors == []
    assert store.count_documents() == 0
    assert store.list_slab_sets() == []
    assert store.list_chunks() == []
    assert store.count_turns() == 0
    assert store.retained_years() == []


def test_wipe_while_chunks_are_materialised_refuses_the_save(store: Store) -> None:
    """A wipe while the chunk iterable is consumed supersedes the epoch (R-01)."""

    def wiping_chunks() -> Iterator[DocumentChunk]:
        store.wipe_all()
        yield chunk("c1", "resurrected after wipe")

    store.begin_operation()
    try:
        with pytest.raises(PersistenceError, match="session-ended"):
            store.save_chunks("doc-1", wiping_chunks(), {"c1": [1.0, 0.0, 0.0, 0.0]}, "m")
    finally:
        store.end_operation()
    assert store.list_chunks() == []


def test_wipe_while_citations_are_materialised_refuses_the_save(store: Store) -> None:
    """A wipe while the citation iterable is consumed supersedes the epoch (R-01)."""
    store.save_turn(turn("t1", TurnRole.ASSISTANT, datetime.now(UTC)))

    def wiping_citations() -> Iterator[Citation]:
        store.wipe_all()
        yield Citation(citation_id="cit-1", turn_id="t1", doc_year=2025, page=1)

    store.begin_operation()
    try:
        with pytest.raises(PersistenceError, match="session-ended"):
            store.save_citations(wiping_citations())
    finally:
        store.end_operation()
    assert store.count_turns() == 0
    assert store.list_citations("t1") == []
