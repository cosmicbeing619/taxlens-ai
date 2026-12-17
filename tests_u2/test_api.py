"""API: every endpoint's happy path and every error code (BR2.11, Contract 2)."""

from __future__ import annotations

import threading
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from u1_extraction.errors import (
    ExtractionRefused,
    ModelUnavailable,
    ModelUnavailableReason,
    PersistenceError,
)
from u1_extraction.models import FilingStatus, TaxDocument
from u1_extraction.parser import ParseResult
from u2_api.config import ConfigError, Settings, is_loopback_url, load_settings
from u2_api.copilot import Copilot
from u2_api.errors import ApiErrorCode
from u2_api.main import (
    MAX_UPLOAD_BYTES,
    DuplicateTaxYearError,
    ExtractionOutcome,
    U1ExtractionPipeline,
    create_app,
)
from u2_api.retrieval import Retriever
from u2_api.store import Store

from .helpers import (
    FakeModelClient,
    FakePipeline,
    default_outcome,
    make_slab_set,
    mockup_prior_set,
    mockup_slab_set,
    text_reply,
)


class LockedSemaphore:
    """A semaphore that is always held, to exercise the 429 path."""

    def locked(self) -> bool:
        return True


class BrokenPipeline:
    """A pipeline that raises an unexpected error."""

    def extract(self, data: bytes, filename: str, document_id: str) -> object:
        raise RuntimeError("boom")


def envelope(response, status: int, code: ApiErrorCode | None = None) -> dict:
    assert response.status_code == status, response.text
    body = response.json()
    assert {"code", "message"} <= set(body)
    assert set(body) <= {"code", "message", "detail"}
    assert "traceback" not in str(body).lower()
    if code is not None:
        assert body["code"] == code.value
    return body


def upload(client: TestClient, data: bytes = b"%PDF-1.4 not really a pdf") -> object:
    return client.post("/documents", files={"file": ("tax.pdf", data, "application/pdf")})


# ---------------------------------------------------------------------------
# Health, CORS and request identity
# ---------------------------------------------------------------------------


def test_health_is_ok_and_carries_a_request_id(app_client: TestClient) -> None:
    response = app_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Request-ID"]


def test_cors_allows_only_the_dev_origin(app_client: TestClient) -> None:
    allowed = app_client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    denied = app_client.options(
        "/health",
        headers={"Origin": "http://evil.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in denied.headers


# ---------------------------------------------------------------------------
# POST /documents
# ---------------------------------------------------------------------------


def test_upload_happy_path(app_client: TestClient, store: Store) -> None:
    response = upload(app_client)
    assert response.status_code == 200
    body = response.json()
    assert body["document_id"] == "doc-1"
    assert body["confidence"] == "full"
    assert body["slab_sets"][0]["filing_status"] == "single"
    # The route persists the extracted sets and indexes the rule text.
    assert store.get_slabs(2025, FilingStatus.SINGLE) is not None
    assert store.list_chunks()


def test_upload_requires_a_file(app_client: TestClient) -> None:
    envelope(app_client.post("/documents", data={}), 422, ApiErrorCode.VALIDATION_ERROR)
    # The sample ingestion path is removed (FR4.3): sample=true alone uploads nothing.
    envelope(
        app_client.post("/documents", data={"sample": "true"}),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


def test_upload_over_the_size_cap_is_413(app_client: TestClient) -> None:
    body = envelope(
        upload(app_client, b"0" * (MAX_UPLOAD_BYTES + 1)),
        413,
        ApiErrorCode.PAYLOAD_TOO_LARGE,
    )
    assert "10 MB" in body["message"]


def test_upload_over_the_page_cap_is_413(
    app_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    class ManyPages:
        pages = list(range(51))

        def __enter__(self) -> ManyPages:
            return self

        def __exit__(self, *args: object) -> bool:
            return False

    monkeypatch.setattr("u2_api.main.pdfplumber.open", lambda *a, **k: ManyPages())
    envelope(upload(app_client), 413, ApiErrorCode.PAYLOAD_TOO_LARGE)


def upload_year(client: TestClient, fake_u1: FakePipeline, tax_year: int) -> object:
    slab_set = make_slab_set(tax_year=tax_year, document_id=f"doc-{tax_year}")
    fake_u1.outcome = default_outcome(slab_set)
    return upload(client)


def test_duplicate_tax_year_is_refused_and_changes_nothing(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    assert upload_year(app_client, fake_u1, 2025).status_code == 200  # type: ignore[attr-defined]
    before = store.get_slabs(2025, FilingStatus.SINGLE)
    body = envelope(upload_year(app_client, fake_u1, 2025), 409, ApiErrorCode.CONFLICT)
    assert "already uploaded" in body["message"]
    assert store.retained_years() == [2025]
    assert store.get_slabs(2025, FilingStatus.SINGLE) == before
    assert store.count_documents() == 1


def test_third_distinct_year_evicts_the_oldest_uploaded(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    for year in (2024, 2025, 2026):
        assert upload_year(app_client, fake_u1, year).status_code == 200  # type: ignore[attr-defined]
    assert store.retained_years() == [2025, 2026]
    assert app_client.get("/slabs", params={"tax_year": 2024}).json() == []
    envelope(
        app_client.get(
            "/diff",
            params={"prior_year": 2024, "uploaded_year": 2025, "filing_status": "single"},
        ),
        404,
        ApiErrorCode.NOT_FOUND,
    )


def test_eviction_follows_completion_order_not_tax_year_value(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    for year in (2025, 2024, 2026):
        assert upload_year(app_client, fake_u1, year).status_code == 200  # type: ignore[attr-defined]
    assert store.retained_years() == [2024, 2026]


def test_failed_third_upload_evicts_nothing(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    upload_year(app_client, fake_u1, 2024)
    upload_year(app_client, fake_u1, 2025)
    fake_u1.error = ExtractionRefused("corrupt_pdf", "the PDF is corrupt", rule="pdf")
    envelope(upload(app_client), 422, ApiErrorCode.EXTRACTION_REFUSED)
    assert store.retained_years() == [2024, 2025]


def test_indexing_failure_compensates_the_just_persisted_bundle(
    app_client: TestClient, store: Store, fake_u1: FakePipeline, fake_model: FakeModelClient
) -> None:
    upload_year(app_client, fake_u1, 2025)
    fake_model.embed_error = ModelUnavailable(
        ModelUnavailableReason.UNREACHABLE, "the model is unreachable"
    )
    envelope(upload_year(app_client, fake_u1, 2026), 503, ApiErrorCode.MODEL_UNAVAILABLE)
    assert store.retained_years() == [2025]
    assert store.get_slabs(2026, FilingStatus.SINGLE) is None
    assert {item.tax_year for item in store.list_chunks()} == {2025}
    assert store.count_documents() == 1


def test_indexing_persistence_error_compensates_the_just_persisted_bundle(
    app_client: TestClient, store: Store, fake_u1: FakePipeline, fake_model: FakeModelClient
) -> None:
    """A PersistenceError from indexing deletes the new bundle, then surfaces (R-03)."""
    upload_year(app_client, fake_u1, 2025)
    fake_model.embed_error = PersistenceError("disk full")
    envelope(upload_year(app_client, fake_u1, 2026), 500, ApiErrorCode.PERSISTENCE_ERROR)
    assert store.retained_years() == [2025]
    assert store.get_slabs(2026, FilingStatus.SINGLE) is None
    assert {item.tax_year for item in store.list_chunks()} == {2025}
    assert store.count_documents() == 1


def test_indexing_session_ended_discards_the_upload(
    app_client: TestClient, store: Store, fake_u1: FakePipeline, fake_model: FakeModelClient
) -> None:
    """A wipe during indexing refuses the save as session-ended (R-03)."""

    def wiping_embed(text: str) -> list[float]:
        store.wipe_all()
        return [0.0, 0.0, 0.0, 1.0]

    fake_model.embed_fn = wiping_embed
    body = envelope(upload_year(app_client, fake_u1, 2025), 409, ApiErrorCode.SESSION_ENDED)
    assert "session ended" in body["message"]
    assert store.retained_years() == []
    assert store.list_slab_sets() == []
    assert store.list_chunks() == []
    assert store.count_documents() == 0


def test_eviction_failure_compensates_the_new_bundle(
    app_client: TestClient,
    store: Store,
    fake_u1: FakePipeline,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Eviction failure rolls the new bundle away rather than retaining three years (R-03)."""
    upload_year(app_client, fake_u1, 2024)
    upload_year(app_client, fake_u1, 2025)

    def failing_cascade(tax_year: int) -> None:
        raise PersistenceError(f"could not delete tax year {tax_year}")

    monkeypatch.setattr(store, "delete_year_cascade", failing_cascade)
    envelope(upload_year(app_client, fake_u1, 2026), 500, ApiErrorCode.PERSISTENCE_ERROR)
    assert store.retained_years() == [2024, 2025]
    assert store.get_slabs(2024, FilingStatus.SINGLE) is not None
    assert store.get_slabs(2026, FilingStatus.SINGLE) is None
    assert {item.tax_year for item in store.list_chunks()} == {2024, 2025}
    assert store.count_documents() == 2


def test_slab_set_storage_failure_after_an_earlier_set_compensates_the_new_year(
    app_client: TestClient,
    store: Store,
    fake_u1: FakePipeline,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A later slab-set save failing deletes the earlier set of the new year (R-05)."""
    upload_year(app_client, fake_u1, 2025)
    single = make_slab_set(tax_year=2026, document_id="doc-2026")
    married = make_slab_set(
        tax_year=2026,
        filing_status=FilingStatus.MARRIED_JOINT,
        document_id="doc-2026",
    )
    outcome = default_outcome(single)
    outcome.slab_sets = [single, married]
    fake_u1.outcome = outcome

    original_save = store.save_slab_set
    saved: list[int] = []

    def fail_second_save(slabs: object) -> None:
        saved.append(slabs.tax_year)  # type: ignore[attr-defined]
        if len(saved) == 2:
            raise PersistenceError("disk full")
        original_save(slabs)  # type: ignore[arg-type]

    monkeypatch.setattr(store, "save_slab_set", fail_second_save)
    envelope(upload(app_client), 500, ApiErrorCode.PERSISTENCE_ERROR)
    # The first set was persisted before the failure: nothing of the new
    # year may remain retained, and the prior year is untouched (FR6.4).
    assert saved == [2026, 2026]
    assert store.retained_years() == [2025]
    assert store.get_slabs(2026, FilingStatus.SINGLE) is None
    assert store.get_slabs(2026, FilingStatus.MARRIED_JOINT) is None
    assert store.get_slabs(2025, FilingStatus.SINGLE) is not None
    assert {item.tax_year for item in store.list_chunks()} == {2025}
    assert store.count_documents() == 1


def test_extraction_storage_failure_compensates_the_partial_bundle(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    """A storage failure inside extraction deletes what it already persisted (R-05)."""
    upload_year(app_client, fake_u1, 2025)

    class PartiallyPersistingPipeline:
        """Mimics the extractor: document and a slab set land, then storage fails."""

        def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome:
            store.save_document(
                TaxDocument(
                    document_id=document_id,
                    filename=filename,
                    tax_year=2026,
                    page_count=1,
                    table_count=1,
                    uploaded_at=datetime.now(UTC),
                )
            )
            store.save_slab_set(make_slab_set(tax_year=2026, document_id=document_id))
            raise PersistenceError("disk full")

    app_client.app.state.pipeline = PartiallyPersistingPipeline()  # type: ignore[attr-defined]
    envelope(upload(app_client), 500, ApiErrorCode.PERSISTENCE_ERROR)
    assert store.retained_years() == [2025]
    assert store.get_slabs(2026, FilingStatus.SINGLE) is None
    assert {item.tax_year for item in store.list_chunks()} == {2025}
    assert store.count_documents() == 1


class WipingPipeline:
    """A pipeline that wipes the store mid-extraction (a session ending)."""

    def __init__(self, store: Store, outcome: ExtractionOutcome) -> None:
        self._store = store
        self._outcome = outcome

    def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome:
        self._store.wipe_all()
        return self._outcome


def test_epoch_superseded_upload_is_discarded_as_session_ended(
    app_client: TestClient, store: Store
) -> None:
    app_client.app.state.pipeline = WipingPipeline(  # type: ignore[attr-defined]
        store, default_outcome(make_slab_set(tax_year=2025, document_id="doc-2025"))
    )
    body = envelope(upload(app_client), 409, ApiErrorCode.SESSION_ENDED)
    assert "session ended" in body["message"]
    assert store.retained_years() == []
    assert store.list_slab_sets() == []


def test_production_pipeline_refuses_a_duplicate_before_extraction(
    store: Store, fake_model: FakeModelClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.save_slab_set(make_slab_set(tax_year=2025))

    class StubParser:
        def parse(self, stream: object, document_id: str) -> ParseResult:
            return ParseResult(
                document=TaxDocument(
                    document_id=document_id,
                    filename="tax.pdf",
                    tax_year=2025,
                    page_count=1,
                    table_count=1,
                    uploaded_at=datetime.now(UTC),
                ),
                candidate_tables=[],
            )

    monkeypatch.setattr("u2_api.main.PdfPreParser", lambda: StubParser())
    pipeline = U1ExtractionPipeline(store, fake_model)
    with pytest.raises(DuplicateTaxYearError):
        pipeline.extract(b"%PDF", "tax.pdf", "doc-new")
    assert fake_model.chat_calls == []


def test_pipeline_raised_duplicate_is_a_409_conflict(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    """The route maps a pipeline-raised duplicate (R-03, production-pipeline branch)."""
    assert upload_year(app_client, fake_u1, 2025).status_code == 200  # type: ignore[attr-defined]
    before = store.get_slabs(2025, FilingStatus.SINGLE)
    fake_u1.error = DuplicateTaxYearError(2025)
    body = envelope(upload(app_client), 409, ApiErrorCode.CONFLICT)
    assert "2025" in body["message"]
    assert "already uploaded" in body["message"]
    assert store.retained_years() == [2025]
    assert store.get_slabs(2025, FilingStatus.SINGLE) == before
    assert store.count_documents() == 1


def test_upload_refusal_is_422(app_client: TestClient, fake_u1: FakePipeline) -> None:
    fake_u1.error = ExtractionRefused("corrupt_pdf", "the PDF is corrupt", rule="pdf")
    body = envelope(upload(app_client), 422, ApiErrorCode.EXTRACTION_REFUSED)
    assert body["message"] == "the PDF is corrupt"
    assert body["detail"] == "pdf"


@pytest.mark.parametrize(
    ("reason", "status", "code"),
    [
        (ModelUnavailableReason.UNREACHABLE, 503, ApiErrorCode.MODEL_UNAVAILABLE),
        (ModelUnavailableReason.TIMEOUT, 504, ApiErrorCode.MODEL_TIMEOUT),
    ],
)
def test_upload_model_failures(
    app_client: TestClient,
    fake_u1: FakePipeline,
    reason: ModelUnavailableReason,
    status: int,
    code: ApiErrorCode,
) -> None:
    fake_u1.error = ModelUnavailable(reason, f"the model is {reason.value}")
    envelope(upload(app_client), status, code)


def test_upload_persistence_failure_is_500(app_client: TestClient, fake_u1: FakePipeline) -> None:
    fake_u1.error = PersistenceError("disk full")
    envelope(upload(app_client), 500, ApiErrorCode.PERSISTENCE_ERROR)


def test_unexpected_error_is_a_500_envelope(store: Store, fake_model: FakeModelClient) -> None:
    app = create_app(
        Settings(db_path=Path("unused.db")),
        store=store,
        model_client=fake_model,
        extraction_pipeline=BrokenPipeline(),  # type: ignore[arg-type]
    )
    with TestClient(app, raise_server_exceptions=False) as client:
        body = envelope(upload(client), 500, ApiErrorCode.PERSISTENCE_ERROR)
    assert "boom" not in body["message"]


def test_a_second_concurrent_request_is_429(app_client: TestClient) -> None:
    app_client.app.state.semaphore = LockedSemaphore()
    response = app_client.get("/health")
    body = envelope(response, 429, ApiErrorCode.TOO_MANY_REQUESTS)
    assert response.headers["Retry-After"] == "1"
    assert "Another request" in body["message"]


# ---------------------------------------------------------------------------
# Session lifecycle: startup wipe, pending wipe, registration (FR4, FR5)
# ---------------------------------------------------------------------------


def test_startup_over_a_seeded_store_serves_empty(tmp_path: Path) -> None:
    db_path = tmp_path / "seeded.db"
    seeded = Store(db_path, embedding_dimensions=4)
    seeded.migrate()
    seeded.save_document(
        TaxDocument(
            document_id="doc-old",
            filename="old.pdf",
            tax_year=2025,
            page_count=1,
            table_count=1,
            uploaded_at=datetime.now(UTC),
        )
    )
    seeded.save_slab_set(make_slab_set(document_id="doc-old"))
    app = create_app(
        Settings(db_path=db_path),
        store=seeded,
        model_client=FakeModelClient(),
        extraction_pipeline=FakePipeline(),
    )
    try:
        with TestClient(app) as client:
            assert client.get("/slabs").json() == []
            envelope(
                client.post("/simulate", json={"income": 1000, "filing_status": "single"}),
                422,
                ApiErrorCode.VALIDATION_ERROR,
            )
    finally:
        seeded.close()


def test_reset_schedules_a_pending_wipe_and_is_idempotent(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    upload_year(app_client, fake_u1, 2025)
    response = app_client.post("/session/reset")
    assert response.status_code == 202
    assert response.json() == {"status": "pending", "pending_wipe": True}
    # Nothing is wiped until the pending wipe executes.
    assert store.retained_years() == [2025]
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.execute_now() is True
    assert app_client.get("/slabs").json() == []
    # Idempotent on an already-empty store.
    assert app_client.post("/session/reset").status_code == 202
    assert manager.execute_now() is True
    assert manager.execute_now() is False
    assert app_client.get("/slabs").json() == []


def test_registration_cancels_a_pending_wipe(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    upload_year(app_client, fake_u1, 2025)
    app_client.post("/session/end")
    response = app_client.post("/session/register", json={"tab_id": "tab-1"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "pending_wipe": False}
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.pending_wipe is False
    assert manager.execute_now() is False
    assert store.retained_years() == [2025]
    # A heartbeat cancels too.
    app_client.post("/session/reset")
    assert app_client.post("/session/heartbeat", json={"tab_id": "tab-1"}).status_code == 200
    assert manager.pending_wipe is False
    assert store.retained_years() == [2025]


def test_registration_arriving_mid_wipe_did_not_cancel_it(
    app_client: TestClient, store: Store, fake_u1: FakePipeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R-02: execute-or-cancel is atomic. A wipe executing under the manager
    # lock cannot be cancelled by a registration that arrives while it runs:
    # the registration serialises after the wipe, reports that it cancelled
    # nothing, and the store ends empty, matching that answer.
    upload_year(app_client, fake_u1, 2025)
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.schedule() is True

    wipe_started = threading.Event()
    release_wipe = threading.Event()
    original_wipe = store.wipe_all

    def pausing_wipe() -> None:
        wipe_started.set()
        release_wipe.wait(timeout=5)
        original_wipe()

    monkeypatch.setattr(store, "wipe_all", pausing_wipe)
    execute_results: list[bool] = []
    register_results: list[bool] = []
    register_attempted = threading.Event()
    register_done = threading.Event()

    def run_execute() -> None:
        execute_results.append(manager.execute_now())

    def run_register() -> None:
        register_attempted.set()
        register_results.append(manager.register())
        register_done.set()

    execute_thread = threading.Thread(target=run_execute, daemon=True)
    register_thread = threading.Thread(target=run_register, daemon=True)
    try:
        execute_thread.start()
        assert wipe_started.wait(timeout=5), "the wipe never started"
        register_thread.start()
        assert register_attempted.wait(timeout=5), "the registration never attempted"
        # The wipe is paused mid-execution holding the manager lock, so the
        # registration must still be blocked, not answered as a cancellation.
        assert not register_done.wait(
            timeout=0.5
        ), "registration completed while a wipe was executing"
    finally:
        release_wipe.set()
    execute_thread.join(timeout=5)
    register_thread.join(timeout=5)
    assert not execute_thread.is_alive()
    assert not register_thread.is_alive()
    assert execute_results == [True]
    # Truthful answer: the mid-wipe registration cancelled nothing...
    assert register_results == [False]
    assert manager.pending_wipe is False
    # ...and the final state matches it: the wipe ran and the store is empty.
    assert store.retained_years() == []
    assert app_client.get("/slabs").json() == []


def test_execute_callback_with_stale_generation_after_cancellation_wipes_nothing(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    # R-04: a timer callback firing with the generation captured before a
    # cancellation must not wipe, and must not disturb a newer pending wipe.
    upload_year(app_client, fake_u1, 2025)
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.schedule() is True
    stale_generation = manager._generation
    assert manager.register() is True
    assert manager.schedule() is True
    assert manager._generation != stale_generation
    try:
        manager._execute(stale_generation)
        assert store.retained_years() == [2025]
        assert store.get_slabs(2025, FilingStatus.SINGLE) is not None
        assert manager.pending_wipe is True
    finally:
        manager.cancel()


def test_execute_callback_with_current_generation_wipes(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    # R-04: a timer callback firing with the current generation executes
    # the pending wipe; firing it again afterwards is a no-op.
    upload_year(app_client, fake_u1, 2025)
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.schedule() is True
    generation = manager._generation
    manager._execute(generation)
    assert manager.pending_wipe is False
    assert manager._timer is None
    assert store.retained_years() == []
    assert store.list_slab_sets() == []
    assert app_client.get("/slabs").json() == []
    manager._execute(generation)
    assert manager.pending_wipe is False
    assert store.retained_years() == []


def test_execute_callback_registration_mid_wipe_is_answered_truthfully(
    app_client: TestClient, store: Store, fake_u1: FakePipeline, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R-04 (timer path of R-02): a registration arriving while the timer
    # callback's wipe executes is blocked by the manager lock, then
    # answered truthfully -- it cancelled nothing -- and the wiped store
    # matches that answer.
    upload_year(app_client, fake_u1, 2025)
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.schedule() is True
    generation = manager._generation

    wipe_started = threading.Event()
    release_wipe = threading.Event()
    original_wipe = store.wipe_all

    def pausing_wipe() -> None:
        wipe_started.set()
        release_wipe.wait(timeout=5)
        original_wipe()

    monkeypatch.setattr(store, "wipe_all", pausing_wipe)
    register_results: list[bool] = []
    register_attempted = threading.Event()
    register_done = threading.Event()
    execute_done = threading.Event()

    def run_execute() -> None:
        manager._execute(generation)
        execute_done.set()

    def run_register() -> None:
        register_attempted.set()
        register_results.append(manager.register())
        register_done.set()

    execute_thread = threading.Thread(target=run_execute, daemon=True)
    register_thread = threading.Thread(target=run_register, daemon=True)
    try:
        execute_thread.start()
        assert wipe_started.wait(timeout=5), "the timer callback wipe never started"
        register_thread.start()
        assert register_attempted.wait(timeout=5), "the registration never attempted"
        assert not register_done.wait(
            timeout=0.5
        ), "registration completed while a timer-callback wipe was executing"
    finally:
        release_wipe.set()
    execute_thread.join(timeout=5)
    register_thread.join(timeout=5)
    assert not execute_thread.is_alive()
    assert not register_thread.is_alive()
    assert execute_done.is_set()
    assert register_results == [False]
    assert manager.pending_wipe is False
    assert store.retained_years() == []
    assert app_client.get("/slabs").json() == []
    response = app_client.post("/session/register", json={"tab_id": "tab-1"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "pending_wipe": False}


def test_stale_timer_callback_after_execute_now_cannot_skip_a_rescheduled_grace(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    # R-06: execute_now advances the generation the way cancel does, so a
    # stale timer callback (already waiting on the lock, unrecallable by
    # Timer.cancel) cannot match a later scheduled wipe's generation and
    # wipe it immediately, skipping its grace period.
    upload_year(app_client, fake_u1, 2025)
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.schedule() is True
    stale_generation = manager._generation
    assert manager.execute_now() is True
    assert store.retained_years() == []
    assert manager._generation != stale_generation
    # A fresh upload, then a new pending wipe is scheduled after execute_now.
    assert upload_year(app_client, fake_u1, 2025).status_code == 200  # type: ignore[attr-defined]
    assert manager.schedule() is True
    rescheduled_generation = manager._generation
    assert rescheduled_generation != stale_generation
    try:
        # The stale callback fires now: it must wipe nothing and must not
        # disturb the rescheduled pending wipe.
        manager._execute(stale_generation)
        assert store.retained_years() == [2025]
        assert store.get_slabs(2025, FilingStatus.SINGLE) is not None
        assert manager.pending_wipe is True
        assert manager._generation == rescheduled_generation
    finally:
        manager.cancel()


def test_reads_after_wipe_return_the_clear_errors(
    app_client: TestClient, fake_u1: FakePipeline
) -> None:
    upload_year(app_client, fake_u1, 2025)
    app_client.post("/session/end")
    manager = app_client.app.state.session_manager  # type: ignore[attr-defined]
    assert manager.execute_now() is True
    assert app_client.get("/slabs").json() == []
    envelope(
        app_client.post(
            "/simulate", json={"income": 1000, "filing_status": "single", "tax_year": 2025}
        ),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )
    envelope(
        app_client.get(
            "/diff",
            params={"prior_year": 2024, "uploaded_year": 2025, "filing_status": "single"},
        ),
        404,
        ApiErrorCode.NOT_FOUND,
    )


# ---------------------------------------------------------------------------
# GET /slabs
# ---------------------------------------------------------------------------


def test_slabs_empty(app_client: TestClient) -> None:
    assert app_client.get("/slabs").json() == []


def test_slabs_after_a_set_is_saved(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(make_slab_set())
    body = app_client.get("/slabs").json()
    assert len(body) == 1
    assert body[0]["tax_year"] == 2025
    assert body[0]["brackets"][0]["source_page"] == 1
    assert app_client.get("/slabs", params={"tax_year": 2024}).json() == []
    assert app_client.get("/slabs", params={"filing_status": "married_joint"}).json() == []


def test_slabs_invalid_parameters_are_422(app_client: TestClient) -> None:
    envelope(
        app_client.get("/slabs", params={"filing_status": "nope"}),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )
    envelope(
        app_client.get("/slabs", params={"tax_year": "not-an-int"}),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


# ---------------------------------------------------------------------------
# POST /simulate
# ---------------------------------------------------------------------------


def test_simulate_happy_path(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(mockup_slab_set())
    response = app_client.post("/simulate", json={"income": 120000, "filing_status": "single"})
    assert response.status_code == 200
    body = response.json()
    assert body["tax"] == 17760.0
    assert body["effective_rate"] == 14.8
    assert body["marginal_rate"] == 22.0
    assert body["taxable_income"] == 105000.0
    assert body["deduction"] == 15000.0
    assert len(body["buckets"]) == 7


def test_simulate_without_slabs_is_422(app_client: TestClient) -> None:
    envelope(
        app_client.post("/simulate", json={"income": 1000, "filing_status": "single"}),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


def test_simulate_unknown_status_is_422(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(mockup_slab_set())
    envelope(
        app_client.post(
            "/simulate",
            json={"income": 1000, "filing_status": "married_joint", "tax_year": 2025},
        ),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


@pytest.mark.parametrize("income", [-1, 500001])
def test_simulate_invalid_income_is_422(app_client: TestClient, income: int) -> None:
    envelope(
        app_client.post("/simulate", json={"income": income, "filing_status": "single"}),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


# ---------------------------------------------------------------------------
# POST /chat
# ---------------------------------------------------------------------------


def test_chat_happy_path(app_client: TestClient, store: Store, fake_model: FakeModelClient) -> None:
    from u2_api.models import DocumentChunk

    store.save_chunks(
        "doc-1",
        [
            DocumentChunk(
                chunk_id="c1",
                document_id="doc-1",
                tax_year=2025,
                page=1,
                section_title="Single",
                text="The standard deduction is 10000 for single filers.",
            )
        ],
        {"c1": [1.0, 0.0, 0.0, 0.0]},
        "m",
    )
    fake_model.replies = [text_reply("The deduction is $10,000 [2025, 1].")]
    response = app_client.post("/chat", json={"message": "What is the deduction?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"].startswith("The deduction is $10,000")
    assert body["citations"][0]["doc_year"] == 2025
    assert body["citations"][0]["page"] == 1
    assert body["tool_calls"] == []


def test_chat_session_ended_is_a_409_conflict(
    app_client: TestClient, store: Store, fake_u1: FakePipeline
) -> None:
    """A wipe mid-answer supersedes the chat epoch; the route maps it to 409 (R-03)."""
    upload_year(app_client, fake_u1, 2025)

    class WipingChatModel(FakeModelClient):
        def chat(self, messages, response_format=None, tools=None):  # type: ignore[no-untyped-def]
            store.wipe_all()
            return super().chat(messages, response_format=response_format, tools=tools)

    wiping = WipingChatModel()
    wiping.replies = [text_reply("The deduction is $10,000 [2025, 1].")]
    app_client.app.state.copilot = Copilot(store, Retriever(store, wiping), wiping)  # type: ignore[attr-defined]
    body = envelope(
        app_client.post("/chat", json={"message": "What is the deduction?"}),
        409,
        ApiErrorCode.SESSION_ENDED,
    )
    assert "session ended" in body["message"]
    assert store.count_turns() == 0
    assert store.list_chunks() == []


def test_chat_validation(app_client: TestClient) -> None:
    envelope(app_client.post("/chat", json={"message": ""}), 422, ApiErrorCode.VALIDATION_ERROR)
    envelope(
        app_client.post(
            "/chat",
            json={
                "message": "q",
                "history": [{"role": "user", "content": str(i)} for i in range(5)],
            },
        ),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )


@pytest.mark.parametrize(
    ("reason", "status", "code"),
    [
        (ModelUnavailableReason.UNREACHABLE, 503, ApiErrorCode.MODEL_UNAVAILABLE),
        (ModelUnavailableReason.TIMEOUT, 504, ApiErrorCode.MODEL_TIMEOUT),
    ],
)
def test_chat_model_failures(
    app_client: TestClient,
    fake_model: FakeModelClient,
    reason: ModelUnavailableReason,
    status: int,
    code: ApiErrorCode,
) -> None:
    fake_model.embed_error = ModelUnavailable(reason, f"the model is {reason.value}")
    envelope(app_client.post("/chat", json={"message": "q"}), status, code)


# ---------------------------------------------------------------------------
# GET /diff
# ---------------------------------------------------------------------------


def test_diff_happy_path(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(mockup_prior_set())
    store.save_slab_set(mockup_slab_set())
    response = app_client.get(
        "/diff",
        params={"prior_year": 2024, "uploaded_year": 2025, "filing_status": "single"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["deduction_delta"] == 400.0
    assert len(body["brackets"]) == 7
    assert body["brackets"][0] == {"rate_pct": 10.0, "threshold_delta": 325.0}


def test_diff_missing_year_is_404(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(mockup_slab_set())
    envelope(
        app_client.get(
            "/diff",
            params={"prior_year": 2024, "uploaded_year": 2025, "filing_status": "single"},
        ),
        404,
        ApiErrorCode.NOT_FOUND,
    )


def test_diff_same_year_and_missing_params_are_422(app_client: TestClient, store: Store) -> None:
    store.save_slab_set(mockup_slab_set())
    envelope(
        app_client.get(
            "/diff",
            params={"prior_year": 2025, "uploaded_year": 2025, "filing_status": "single"},
        ),
        422,
        ApiErrorCode.VALIDATION_ERROR,
    )
    envelope(app_client.get("/diff"), 422, ApiErrorCode.VALIDATION_ERROR)


# ---------------------------------------------------------------------------
# Unknown route and configuration
# ---------------------------------------------------------------------------


def test_unknown_route_is_a_404_envelope(app_client: TestClient) -> None:
    envelope(app_client.get("/nope"), 404, ApiErrorCode.NOT_FOUND)


def test_loopback_check() -> None:
    assert is_loopback_url("http://localhost:11434/v1")
    assert is_loopback_url("http://127.0.0.1:11434/v1")
    assert is_loopback_url("http://[::1]:11434/v1")
    assert not is_loopback_url("http://192.168.1.10:11434/v1")
    assert not is_loopback_url("not a url")


def test_app_refuses_a_non_loopback_endpoint(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="LOCAL_LLM_BASE_URL"):
        create_app(
            Settings(
                local_llm_base_url="http://10.0.0.1:11434/v1",
                db_path=tmp_path / "unused.db",
            )
        )


def test_shipped_defaults_are_instruction_model_budget_and_timeout() -> None:
    # FR1.1/FR1.2: the shipped defaults, before any environment override.
    settings = load_settings({})
    assert settings.local_qwen_model == "qwen2.5:7b-instruct"
    assert settings.max_output_tokens == 8192
    assert settings.chat_timeout_seconds == 180.0
    assert Settings().local_qwen_model == "qwen2.5:7b-instruct"
    overridden = load_settings(
        {
            "LOCAL_QWEN_MODEL": "qwen2.5:7b-instruct-q8_0",
            "LOCAL_LLM_MAX_TOKENS": "4096",
            "LOCAL_LLM_CHAT_TIMEOUT_SECONDS": "240",
        }
    )
    assert overridden.local_qwen_model == "qwen2.5:7b-instruct-q8_0"
    assert overridden.max_output_tokens == 4096
    assert overridden.chat_timeout_seconds == 240.0


def test_load_settings_reads_the_environment(tmp_path: Path) -> None:
    settings = load_settings(
        {
            "LOCAL_LLM_BASE_URL": "http://127.0.0.1:9999/v1",
            "LOCAL_QWEN_MODEL": "qwen-test",
            "LOCAL_EMBEDDING_MODEL": "embed-test",
            "LOCAL_LLM_MAX_TOKENS": "4096",
            "TAXLENS_DB_PATH": str(tmp_path / "data.db"),
        }
    )
    assert settings.local_llm_base_url == "http://127.0.0.1:9999/v1"
    assert settings.local_qwen_model == "qwen-test"
    assert settings.local_embedding_model == "embed-test"
    assert settings.max_output_tokens == 4096
    assert settings.db_path == tmp_path / "data.db"
