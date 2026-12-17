"""SQLite storage: the persistence port, chunks, vectors and turns.

One connection, WAL journal and every multi-row write in one transaction
(NFR6.1). The schema is created idempotently at startup (NFR6.3). This class
implements U1's ``PersistencePort`` structurally, so U1's extractor can write
through it without inheriting from anything.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from u1_extraction.errors import PersistenceError
from u1_extraction.models import FilingStatus, SlabSet, TaxBracket, TaxDocument

from .models import Citation, ConversationTurn, DocumentChunk, ToolCall, TurnRole

_IDENTIFIER_RE = re.compile(r"[A-Za-z0-9]+")

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS documents (
        document_id TEXT PRIMARY KEY,
        filename TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        page_count INTEGER NOT NULL,
        table_count INTEGER NOT NULL,
        uploaded_at TEXT NOT NULL,
        upload_order INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS slab_sets (
        slab_set_id TEXT PRIMARY KEY,
        tax_year INTEGER NOT NULL,
        filing_status TEXT NOT NULL,
        currency TEXT NOT NULL,
        document_id TEXT NOT NULL,
        standard_deduction REAL NOT NULL,
        deduction_source_page INTEGER NOT NULL,
        UNIQUE (tax_year, filing_status)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS brackets (
        bracket_id TEXT PRIMARY KEY,
        slab_set_id TEXT NOT NULL REFERENCES slab_sets (slab_set_id) ON DELETE CASCADE,
        ordinal INTEGER NOT NULL,
        rate_pct REAL NOT NULL,
        min_income REAL NOT NULL,
        max_income REAL,
        source_page INTEGER NOT NULL,
        source_table_id TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS chunks (
        chunk_id TEXT PRIMARY KEY,
        document_id TEXT NOT NULL,
        tax_year INTEGER NOT NULL,
        page INTEGER NOT NULL,
        section_title TEXT,
        text TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS turns (
        turn_id TEXT PRIMARY KEY,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS tool_calls (
        tool_call_id INTEGER PRIMARY KEY AUTOINCREMENT,
        turn_id TEXT NOT NULL REFERENCES turns (turn_id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        args TEXT NOT NULL,
        result TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS citations (
        citation_id TEXT PRIMARY KEY,
        turn_id TEXT NOT NULL REFERENCES turns (turn_id) ON DELETE CASCADE,
        doc_year INTEGER NOT NULL,
        page INTEGER NOT NULL,
        target_row TEXT,
        chunk_id TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS chunks_document ON chunks (document_id)",
    "CREATE INDEX IF NOT EXISTS tool_calls_turn ON tool_calls (turn_id)",
    "CREATE INDEX IF NOT EXISTS citations_turn ON citations (turn_id)",
)


class SessionEndedError(PersistenceError):
    """A persistence write refused because a wipe superseded its epoch (FR5.3)."""


class Store:
    """The single SQLite file every component shares."""

    def __init__(self, db_path: str | Path, embedding_dimensions: int = 768) -> None:
        self._path = Path(db_path)
        self._dimensions = embedding_dimensions
        self._lock = threading.RLock()
        self._epoch = 0
        self._active_epoch: int | None = None
        if str(self._path) != ":memory:":
            # NFR5.1: the data directory is private to this user.
            self._path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._conn = sqlite3.connect(str(self._path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.execute("PRAGMA busy_timeout=5000")
        # ADR-003/NFR3: deleted pages are zeroed, never left recoverable.
        self._conn.execute("PRAGMA secure_delete=ON")
        self._load_vector_extension()

    # -- lifecycle -----------------------------------------------------------

    def _load_vector_extension(self) -> None:
        try:
            import sqlite_vec
        except ImportError as exc:  # pragma: no cover - a declared dependency
            raise PersistenceError(
                "sqlite-vec is not installed; install it to use vectors"
            ) from exc
        try:
            self._conn.enable_load_extension(True)
            sqlite_vec.load(self._conn)
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not load sqlite-vec: {exc}") from exc
        finally:
            self._conn.enable_load_extension(False)
        self._sqlite_vec = sqlite_vec

    def migrate(self) -> None:
        """Create the schema if it is absent; safe to run on every start."""
        with self._lock, self._conn:
            for statement in _SCHEMA:
                self._conn.execute(statement)
            self._migrate_columns()
            if not self._table_exists("chunks_fts"):
                self._conn.execute(
                    "CREATE VIRTUAL TABLE chunks_fts USING fts5(chunk_id UNINDEXED, text)"
                )
            if not self._table_exists("embeddings"):
                self._conn.execute(
                    "CREATE VIRTUAL TABLE embeddings USING vec0("
                    "chunk_id TEXT PRIMARY KEY, "
                    f"embedding float[{self._dimensions}] distance_metric=cosine)"
                )

    def _table_exists(self, name: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name = ? LIMIT 1", (name,)
        ).fetchone()
        return row is not None

    def _column_exists(self, table: str, column: str) -> bool:
        rows = self._conn.execute(f"PRAGMA table_info({table})").fetchall()
        return any(row["name"] == column for row in rows)

    def _migrate_columns(self) -> None:
        """Add the named lifecycle columns to a pre-existing store, once."""
        if not self._column_exists("documents", "upload_order"):
            self._conn.execute(
                "ALTER TABLE documents ADD COLUMN upload_order INTEGER NOT NULL DEFAULT 0"
            )
            # Backfill completion order from the recorded upload times.
            rows = self._conn.execute(
                "SELECT document_id FROM documents ORDER BY uploaded_at, document_id"
            ).fetchall()
            for order, row in enumerate(rows, start=1):
                self._conn.execute(
                    "UPDATE documents SET upload_order = ? WHERE document_id = ?",
                    (order, row["document_id"]),
                )
        if not self._column_exists("citations", "chunk_id"):
            self._conn.execute("ALTER TABLE citations ADD COLUMN chunk_id TEXT")

    # -- epoch guard (FR5.3) ---------------------------------------------------

    def current_epoch(self) -> int:
        """The store-generations counter, incremented by every wipe."""
        with self._lock:
            return self._epoch

    def begin_operation(self) -> int:
        """Capture and activate the current epoch for one in-flight operation."""
        with self._lock:
            self._active_epoch = self._epoch
            return self._epoch

    def end_operation(self) -> None:
        """Deactivate the epoch captured by :meth:`begin_operation`."""
        with self._lock:
            self._active_epoch = None

    def _check_write_epoch(self) -> None:
        if self._active_epoch is not None and self._active_epoch != self._epoch:
            raise SessionEndedError(
                "session-ended: the store was wiped while this work was in flight; "
                "its results are discarded"
            )

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # -- session lifecycle: wipe, cascade, retention (FR4-FR6) -----------------

    def wipe_all(self) -> None:
        """Empty the store in place and supersede every in-flight epoch.

        Deletes every row (FTS and embeddings included), then VACUUMs and
        truncates the WAL so deleted content is not recoverable from the
        file (ADR-003, NFR3). Idempotent on an already-empty store.
        """
        with self._lock:
            try:
                with self._conn:
                    for table in (
                        "citations",
                        "tool_calls",
                        "turns",
                        "brackets",
                        "slab_sets",
                        "documents",
                    ):
                        if self._table_exists(table):
                            self._conn.execute(f"DELETE FROM {table}")
                    if self._table_exists("chunks_fts"):
                        self._conn.execute("DELETE FROM chunks_fts")
                    if self._table_exists("embeddings"):
                        self._conn.execute("DELETE FROM embeddings")
                    if self._table_exists("chunks"):
                        self._conn.execute("DELETE FROM chunks")
            except sqlite3.Error as exc:
                raise PersistenceError(f"could not wipe the store: {exc}") from exc
            self._epoch += 1
            try:
                self._conn.execute("PRAGMA secure_delete=ON")
                self._conn.execute("VACUUM")
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except sqlite3.Error as exc:
                raise PersistenceError(f"could not wipe the store file: {exc}") from exc

    def retained_years(self) -> list[int]:
        """Distinct retained tax years in successful-upload completion order.

        Document rows carry the order (``documents.upload_order``); years
        present only as slab sets (seeded directly, before any upload row)
        precede them in first-inserted order.
        """
        with self._lock:
            doc_rows = self._conn.execute("""
                SELECT tax_year FROM documents
                ORDER BY upload_order, uploaded_at, document_id
                """).fetchall()
            slab_rows = self._conn.execute(
                "SELECT tax_year, MIN(rowid) AS first_row FROM slab_sets GROUP BY tax_year"
            ).fetchall()
        ordered: list[int] = []
        slab_only = sorted(
            (int(row["tax_year"]) for row in slab_rows),
            key=lambda year: next(
                int(row["first_row"]) for row in slab_rows if int(row["tax_year"]) == year
            ),
        )
        doc_years = [int(row["tax_year"]) for row in doc_rows]
        for year in slab_only:
            if year not in doc_years and year not in ordered:
                ordered.append(year)
        for year in doc_years:
            if year not in ordered:
                ordered.append(year)
        return ordered

    def has_tax_year(self, tax_year: int) -> bool:
        """True when a document or slab set for ``tax_year`` is retained."""
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM documents WHERE tax_year = ? LIMIT 1",
                (tax_year,),
            ).fetchone()
            if row is not None:
                return True
            row = self._conn.execute(
                "SELECT 1 FROM slab_sets WHERE tax_year = ? LIMIT 1", (tax_year,)
            ).fetchone()
            return row is not None

    def _turn_ids_referencing_year(self, tax_year: int) -> list[str]:
        """Turns whole that reference a year via citations or calculate_tax args."""
        turn_ids: set[str] = set()
        for row in self._conn.execute(
            "SELECT DISTINCT turn_id FROM citations WHERE doc_year = ?", (tax_year,)
        ):
            turn_ids.add(row["turn_id"])
        for row in self._conn.execute(
            "SELECT turn_id, args FROM tool_calls WHERE name = 'calculate_tax'"
        ):
            try:
                args = json.loads(row["args"])
            except (TypeError, ValueError):
                continue
            if isinstance(args, dict) and args.get("tax_year") == tax_year:
                turn_ids.add(row["turn_id"])
        return sorted(turn_ids)

    def delete_year_cascade(self, tax_year: int) -> None:
        """Delete one tax year completely, in one transaction (FR6.2, FR6.6)."""
        try:
            with self._lock, self._conn:
                for turn_id in self._turn_ids_referencing_year(tax_year):
                    self._conn.execute("DELETE FROM citations WHERE turn_id = ?", (turn_id,))
                    self._conn.execute("DELETE FROM tool_calls WHERE turn_id = ?", (turn_id,))
                    self._conn.execute("DELETE FROM turns WHERE turn_id = ?", (turn_id,))
                chunk_ids = [
                    row["chunk_id"]
                    for row in self._conn.execute(
                        """
                        SELECT chunk_id FROM chunks WHERE tax_year = ?
                        UNION
                        SELECT chunk_id FROM chunks WHERE document_id IN
                            (SELECT document_id FROM documents WHERE tax_year = ?)
                        """,
                        (tax_year, tax_year),
                    )
                ]
                for chunk_id in chunk_ids:
                    if self._table_exists("chunks_fts"):
                        self._conn.execute("DELETE FROM chunks_fts WHERE chunk_id = ?", (chunk_id,))
                    if self._table_exists("embeddings"):
                        self._conn.execute("DELETE FROM embeddings WHERE chunk_id = ?", (chunk_id,))
                self._conn.execute("DELETE FROM chunks WHERE tax_year = ?", (tax_year,))
                self._conn.execute(
                    """
                    DELETE FROM chunks WHERE document_id IN
                        (SELECT document_id FROM documents WHERE tax_year = ?)
                    """,
                    (tax_year,),
                )
                self._conn.execute(
                    """
                    DELETE FROM brackets WHERE slab_set_id IN
                        (SELECT slab_set_id FROM slab_sets WHERE tax_year = ?)
                    """,
                    (tax_year,),
                )
                self._conn.execute("DELETE FROM slab_sets WHERE tax_year = ?", (tax_year,))
                self._conn.execute("DELETE FROM documents WHERE tax_year = ?", (tax_year,))
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not delete tax year {tax_year}: {exc}") from exc

    def delete_document_bundle(self, document_id: str) -> None:
        """Delete one just-persisted document bundle (indexing-failure compensation)."""
        try:
            with self._lock, self._conn:
                chunk_ids = [
                    row["chunk_id"]
                    for row in self._conn.execute(
                        "SELECT chunk_id FROM chunks WHERE document_id = ?", (document_id,)
                    )
                ]
                for chunk_id in chunk_ids:
                    if self._table_exists("chunks_fts"):
                        self._conn.execute("DELETE FROM chunks_fts WHERE chunk_id = ?", (chunk_id,))
                    if self._table_exists("embeddings"):
                        self._conn.execute("DELETE FROM embeddings WHERE chunk_id = ?", (chunk_id,))
                self._conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
                self._conn.execute(
                    """
                    DELETE FROM brackets WHERE slab_set_id IN
                        (SELECT slab_set_id FROM slab_sets WHERE document_id = ?)
                    """,
                    (document_id,),
                )
                self._conn.execute("DELETE FROM slab_sets WHERE document_id = ?", (document_id,))
                self._conn.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not delete document {document_id}: {exc}") from exc

    def ensure_upload_recorded(self, document_id: str, tax_year: int, filename: str = "") -> None:
        """Record completion order for an uploaded document lacking a row.

        The production extractor already saved its document row (order
        stamped there); a pipeline that returns slab sets without saving
        one (the test fakes) gets its completion order here instead, so
        FIFO derivation has one source either way.
        """
        try:
            with self._lock, self._conn:
                # The epoch check is inside the lock so check-and-write are one
                # critical section with wipe_all (R-01): a wipe cannot land
                # between the check and the insert below.
                self._check_write_epoch()
                existing = self._conn.execute(
                    "SELECT 1 FROM documents WHERE document_id = ? LIMIT 1", (document_id,)
                ).fetchone()
                if existing is not None:
                    return
                order_row = self._conn.execute(
                    "SELECT COALESCE(MAX(upload_order), 0) AS nxt FROM documents"
                ).fetchone()
                self._conn.execute(
                    """
                    INSERT INTO documents
                        (document_id, filename, tax_year, page_count, table_count,
                         uploaded_at, upload_order)
                    VALUES (?, ?, ?, 1, 0, ?, ?)
                    """,
                    (
                        document_id,
                        filename or "upload.pdf",
                        tax_year,
                        datetime.now(UTC).isoformat(),
                        int(order_row["nxt"]) + 1,
                    ),
                )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not record the upload: {exc}") from exc

    # -- documents and slab sets (U1's PersistencePort) ----------------------

    def save_document(self, doc: TaxDocument) -> None:
        """Store the ingested document, stamping its completion order on insert."""
        try:
            with self._lock, self._conn:
                self._check_write_epoch()
                order_row = self._conn.execute(
                    "SELECT COALESCE(MAX(upload_order), 0) AS nxt FROM documents"
                ).fetchone()
                self._conn.execute(
                    """
                    INSERT INTO documents
                        (document_id, filename, tax_year, page_count, table_count,
                         uploaded_at, upload_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (document_id) DO UPDATE SET
                        filename = excluded.filename,
                        tax_year = excluded.tax_year,
                        page_count = excluded.page_count,
                        table_count = excluded.table_count,
                        uploaded_at = excluded.uploaded_at
                    """,
                    (
                        doc.document_id,
                        doc.filename,
                        doc.tax_year,
                        doc.page_count,
                        doc.table_count,
                        doc.uploaded_at.isoformat(),
                        int(order_row["nxt"]) + 1,
                    ),
                )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not save document: {exc}") from exc

    def save_slab_set(self, slabs: SlabSet) -> None:
        """Atomically replace the set for its year and status (BR2.11/BR2.12)."""
        try:
            with self._lock, self._conn:
                self._check_write_epoch()
                old = self._conn.execute(
                    "SELECT slab_set_id FROM slab_sets WHERE tax_year = ? AND filing_status = ?",
                    (slabs.tax_year, slabs.filing_status.value),
                ).fetchall()
                for row in old:
                    self._conn.execute(
                        "DELETE FROM brackets WHERE slab_set_id = ?", (row["slab_set_id"],)
                    )
                    self._conn.execute(
                        "DELETE FROM slab_sets WHERE slab_set_id = ?", (row["slab_set_id"],)
                    )
                self._conn.execute(
                    """
                    INSERT INTO slab_sets
                        (slab_set_id, tax_year, filing_status, currency, document_id,
                         standard_deduction, deduction_source_page)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        slabs.slab_set_id,
                        slabs.tax_year,
                        slabs.filing_status.value,
                        slabs.currency,
                        slabs.document_id,
                        slabs.standard_deduction,
                        slabs.deduction_source_page,
                    ),
                )
                for ordinal, bracket in enumerate(slabs.brackets):
                    self._conn.execute(
                        """
                        INSERT INTO brackets
                            (bracket_id, slab_set_id, ordinal, rate_pct, min_income,
                             max_income, source_page, source_table_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            bracket.bracket_id,
                            slabs.slab_set_id,
                            ordinal,
                            bracket.rate_pct,
                            bracket.min_income,
                            bracket.max_income,
                            bracket.source_page,
                            bracket.source_table_id,
                        ),
                    )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not save slab set: {exc}") from exc

    def get_slabs(self, tax_year: int, filing_status: FilingStatus) -> SlabSet | None:
        """Return the single persisted set for the year and status, if any."""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM slab_sets WHERE tax_year = ? AND filing_status = ?",
                (tax_year, filing_status.value),
            ).fetchone()
            if row is None:
                return None
            brackets = self._conn.execute(
                "SELECT * FROM brackets WHERE slab_set_id = ? ORDER BY ordinal",
                (row["slab_set_id"],),
            ).fetchall()
        return self._slab_from_rows(row, brackets)

    def list_slab_sets(self) -> list[SlabSet]:
        """Return every persisted slab set."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM slab_sets ORDER BY tax_year, filing_status"
            ).fetchall()
            return [
                self._slab_from_rows(
                    row,
                    self._conn.execute(
                        "SELECT * FROM brackets WHERE slab_set_id = ? ORDER BY ordinal",
                        (row["slab_set_id"],),
                    ).fetchall(),
                )
                for row in rows
            ]

    @staticmethod
    def _slab_from_rows(row: sqlite3.Row, brackets: Sequence[sqlite3.Row]) -> SlabSet:
        return SlabSet(
            slab_set_id=row["slab_set_id"],
            tax_year=row["tax_year"],
            filing_status=FilingStatus(row["filing_status"]),
            currency=row["currency"],
            document_id=row["document_id"],
            standard_deduction=row["standard_deduction"],
            deduction_source_page=row["deduction_source_page"],
            brackets=[
                TaxBracket(
                    bracket_id=bracket["bracket_id"],
                    rate_pct=bracket["rate_pct"],
                    min_income=bracket["min_income"],
                    max_income=bracket["max_income"],
                    source_page=bracket["source_page"],
                    source_table_id=bracket["source_table_id"],
                )
                for bracket in brackets
            ],
        )

    def latest_year(self) -> int | None:
        """The most recent persisted tax year, if any."""
        with self._lock:
            row = self._conn.execute("SELECT MAX(tax_year) AS year FROM slab_sets").fetchone()
        return None if row is None or row["year"] is None else int(row["year"])

    def count_documents(self) -> int:
        """How many documents are persisted (the 4-document cap)."""
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS n FROM documents").fetchone()
        return int(row["n"])

    # -- chunks, FTS and vectors ---------------------------------------------

    def save_chunks(
        self,
        document_id: str,
        chunks: Iterable[DocumentChunk],
        embeddings: dict[str, list[float]],
        model_name: str,
    ) -> None:
        """Atomically replace one document's chunks, text index and vectors."""
        # Materialise the caller's iterable before taking the lock; the epoch
        # check then runs inside the lock, after any wipe the iterable's own
        # production may have triggered, so check-and-write stay atomic (R-01).
        items = list(chunks)
        try:
            with self._lock, self._conn:
                self._check_write_epoch()
                for chunk in items:
                    vector = embeddings.get(chunk.chunk_id)
                    if vector is not None and len(vector) != self._dimensions:
                        raise PersistenceError(
                            f"embedding for {chunk.chunk_id} has {len(vector)} dimensions, "
                            f"expected {self._dimensions}"
                        )
                old_ids = [
                    row["chunk_id"]
                    for row in self._conn.execute(
                        "SELECT chunk_id FROM chunks WHERE document_id = ?", (document_id,)
                    )
                ]
                for chunk_id in old_ids:
                    self._conn.execute("DELETE FROM chunks_fts WHERE chunk_id = ?", (chunk_id,))
                    self._conn.execute("DELETE FROM embeddings WHERE chunk_id = ?", (chunk_id,))
                self._conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
                for chunk in items:
                    self._conn.execute(
                        """
                        INSERT INTO chunks
                            (chunk_id, document_id, tax_year, page, section_title, text)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            chunk.chunk_id,
                            chunk.document_id,
                            chunk.tax_year,
                            chunk.page,
                            chunk.section_title,
                            chunk.text,
                        ),
                    )
                    self._conn.execute(
                        "INSERT INTO chunks_fts (chunk_id, text) VALUES (?, ?)",
                        (chunk.chunk_id, chunk.text),
                    )
                    vector = embeddings.get(chunk.chunk_id)
                    if vector is not None:
                        self._conn.execute(
                            "INSERT INTO embeddings (chunk_id, embedding) VALUES (?, ?)",
                            (chunk.chunk_id, self._sqlite_vec.serialize_float32(vector)),
                        )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not index chunks: {exc}") from exc

    def get_chunk(self, chunk_id: str) -> DocumentChunk | None:
        """One chunk by id."""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?", (chunk_id,)
            ).fetchone()
        return None if row is None else self._chunk_from_row(row)

    def list_chunks(self) -> list[DocumentChunk]:
        """Every indexed chunk, ordered by id for determinism."""
        with self._lock:
            rows = self._conn.execute("SELECT * FROM chunks ORDER BY chunk_id").fetchall()
        return [self._chunk_from_row(row) for row in rows]

    @staticmethod
    def _chunk_from_row(row: sqlite3.Row) -> DocumentChunk:
        return DocumentChunk(
            chunk_id=row["chunk_id"],
            document_id=row["document_id"],
            tax_year=row["tax_year"],
            page=row["page"],
            section_title=row["section_title"],
            text=row["text"],
        )

    def search_fts(self, query: str, limit: int) -> list[tuple[str, float]]:
        """BM25 ranking of chunks matching any query term, best first."""
        tokens = list(dict.fromkeys(_IDENTIFIER_RE.findall(query.lower())))
        if not tokens or limit <= 0:
            return []
        match = " OR ".join(f'"{token}"' for token in tokens)
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT chunk_id, bm25(chunks_fts) AS rank
                FROM chunks_fts
                WHERE chunks_fts MATCH ?
                ORDER BY rank, chunk_id
                LIMIT ?
                """,
                (match, limit),
            ).fetchall()
        return [(row["chunk_id"], float(row["rank"])) for row in rows]

    def search_vectors(self, vector: Sequence[float], limit: int) -> list[tuple[str, float]]:
        """Cosine similarity per chunk, best first (distance 1 - similarity)."""
        if limit <= 0 or len(vector) != self._dimensions:
            return []
        try:
            with self._lock:
                rows = self._conn.execute(
                    """
                    SELECT chunk_id, distance
                    FROM embeddings
                    WHERE embedding MATCH ? AND k = ?
                    ORDER BY distance
                    """,
                    (self._sqlite_vec.serialize_float32(list(vector)), limit),
                ).fetchall()
        except sqlite3.Error as exc:
            raise PersistenceError(f"vector search failed: {exc}") from exc
        return [(row["chunk_id"], 1.0 - float(row["distance"])) for row in rows]

    # -- conversation --------------------------------------------------------

    def save_turn(self, turn: ConversationTurn) -> None:
        """Persist one turn and its tool calls."""
        try:
            with self._lock, self._conn:
                self._check_write_epoch()
                self._conn.execute(
                    "INSERT INTO turns (turn_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                    (turn.turn_id, turn.role.value, turn.content, turn.created_at.isoformat()),
                )
                for call in turn.tool_calls:
                    self._conn.execute(
                        "INSERT INTO tool_calls (turn_id, name, args, result) VALUES (?, ?, ?, ?)",
                        (
                            call.turn_id,
                            call.name,
                            json.dumps(call.args, sort_keys=True),
                            json.dumps(call.result, sort_keys=True),
                        ),
                    )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not save turn: {exc}") from exc

    def save_citations(self, citations: Iterable[Citation]) -> None:
        """Persist citations of assistant turns."""
        # Materialise before the lock, then check the epoch inside it (R-01),
        # mirroring save_chunks: consuming the caller's iterable while holding
        # the lock would let its production interleave with a wipe.
        items = list(citations)
        try:
            with self._lock, self._conn:
                self._check_write_epoch()
                for citation in items:
                    self._conn.execute(
                        """
                        INSERT OR REPLACE INTO citations
                            (citation_id, turn_id, doc_year, page, target_row, chunk_id)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            citation.citation_id,
                            citation.turn_id,
                            citation.doc_year,
                            citation.page,
                            citation.target_row,
                            citation.chunk_id,
                        ),
                    )
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not save citations: {exc}") from exc

    def list_turns(self) -> list[ConversationTurn]:
        """Every persisted turn, oldest first, with its tool calls."""
        with self._lock:
            rows = self._conn.execute("SELECT * FROM turns ORDER BY created_at, rowid").fetchall()
            turns: list[ConversationTurn] = []
            for row in rows:
                calls = self._conn.execute(
                    "SELECT * FROM tool_calls WHERE turn_id = ? ORDER BY tool_call_id",
                    (row["turn_id"],),
                ).fetchall()
                turns.append(
                    ConversationTurn(
                        turn_id=row["turn_id"],
                        role=TurnRole(row["role"]),
                        content=row["content"],
                        created_at=datetime.fromisoformat(row["created_at"]),
                        tool_calls=[
                            ToolCall(
                                turn_id=call["turn_id"],
                                name=call["name"],
                                args=json.loads(call["args"]),
                                result=json.loads(call["result"]),
                            )
                            for call in calls
                        ],
                    )
                )
        return turns

    def latest_turns(self, limit: int) -> list[ConversationTurn]:
        """The last ``limit`` turns, oldest first (BR2.10)."""
        if limit <= 0:
            return []
        return self.list_turns()[-limit:]

    def list_citations(self, turn_id: str) -> list[Citation]:
        """Citations persisted for one turn."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM citations WHERE turn_id = ? ORDER BY citation_id",
                (turn_id,),
            ).fetchall()
        return [
            Citation(
                citation_id=row["citation_id"],
                turn_id=row["turn_id"],
                doc_year=row["doc_year"],
                page=row["page"],
                target_row=row["target_row"],
                chunk_id=row["chunk_id"],
            )
            for row in rows
        ]

    def clear_turns(self) -> None:
        """Reset the conversation: every turn, tool call and citation goes."""
        try:
            with self._lock, self._conn:
                self._conn.execute("DELETE FROM turns")
        except sqlite3.Error as exc:
            raise PersistenceError(f"could not reset conversation: {exc}") from exc

    def count_turns(self) -> int:
        """How many turns are persisted."""
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS n FROM turns").fetchone()
        return int(row["n"])


def utc_now() -> datetime:
    """Clock helper shared by the copilot and tests."""
    return datetime.now(UTC)


__all__ = ["SessionEndedError", "Store", "utc_now"]
