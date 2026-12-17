"""FastAPI application: the REST surface of U2 (Contract 2).

Composition root wiring the store, the tax engine, retrieval, the copilot and
the local model client. One asyncio semaphore allows a single request at a
time (429 beyond, BR2.11); every error leaves as the ``{code, message,
detail?}`` envelope, never a stack trace.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import threading
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Annotated, Any, NoReturn, Protocol

import pdfplumber
from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from u1_extraction.errors import (
    ExtractionRefused,
    ModelUnavailable,
    ModelUnavailableReason,
    PersistenceError,
)
from u1_extraction.models import Confidence, FilingStatus, SlabSet
from u1_extraction.parser import PdfPreParser
from u1_extraction.ports import ModelClientPort

from .config import Settings, load_settings
from .copilot import Copilot
from .engine import (
    NegativeIncomeError,
    ReconciliationError,
    calculate_tax,
    round_display,
    yoy_diff,
)
from .errors import ApiErrorCode, ApiException
from .model_client import LocalModelClient
from .models import (
    ApiError,
    BracketDeltaOut,
    BucketOut,
    ChatRequest,
    ChatResponse,
    DiffResponse,
    ExtractionAccepted,
    SessionRegisterRequest,
    SessionStatusResponse,
    SimulateRequest,
    SimulateResponse,
)
from .retrieval import IndexSection, Retriever
from .store import SessionEndedError, Store

logger = logging.getLogger("u2_api")

#: Contract 2's caps.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_PAGES = 50
#: At most two distinct tax years are retained at any time (FR6.1).
MAX_RETAINED_YEARS = 2
#: Grace between a session-end signal and the pending wipe executing (FR5.2).
SESSION_WIPE_GRACE_SECONDS = 10.0
#: Paths exempt from the single-flight busy rejection: a dying page's beacon
#: cannot retry a 429, and a heartbeat must always be able to cancel a wipe.
SESSION_PATHS = frozenset(
    {"/session/register", "/session/heartbeat", "/session/reset", "/session/end"}
)
#: The only browser origin allowed to call the API (NFR5.9).
ALLOWED_ORIGIN = "http://localhost:3000"


# ---------------------------------------------------------------------------
# Session lifecycle (FR5.2/FR5.3, ADR-002)
# ---------------------------------------------------------------------------


class DuplicateTaxYearError(Exception):
    """The parsed document's tax year is already retained (FR6.3)."""

    def __init__(self, tax_year: int) -> None:
        self.tax_year = tax_year
        super().__init__(f"tax year {tax_year} is already uploaded")


def _is_session_ended(exc: PersistenceError) -> bool:
    return isinstance(exc, SessionEndedError) or "session-ended" in str(exc)


class SessionWipeManager:
    """Pending-wipe scheduling with the 10 s grace, cancelled by any tab.

    A reset/end-session signal is accepted as a *pending* wipe; a timer
    executes it after the grace unless any registration/heartbeat cancels
    it. Execute-or-cancel is atomic under the manager lock (held across the
    wipe), execution serialises on the store lock, and the epoch guard
    discards writes from work that was in flight across the wipe, so the
    store ends empty regardless of timing (FR5.3, R-02). ``execute_now`` is
    the deterministic seam tests use instead of waiting out the grace.
    """

    def __init__(self, store: Store, delay_seconds: float = SESSION_WIPE_GRACE_SECONDS) -> None:
        self._store = store
        self._delay_seconds = delay_seconds
        self._lock = threading.Lock()
        self._timer: threading.Timer | None = None
        self._pending = False
        self._generation = 0

    @property
    def pending_wipe(self) -> bool:
        with self._lock:
            return self._pending

    @property
    def delay_seconds(self) -> float:
        return self._delay_seconds

    def schedule(self) -> bool:
        """Accept a reset/end-session signal as a pending wipe (idempotent)."""
        with self._lock:
            if self._pending:
                return True
            self._pending = True
            generation = self._generation
            timer = threading.Timer(self._delay_seconds, self._execute, args=(generation,))
            timer.daemon = True
            self._timer = timer
            timer.start()
            return True

    def cancel(self) -> bool:
        """Cancel a pending wipe (any live tab registration cancels, ADR-002).

        Returns True only when a pending wipe was actually cancelled. The
        manager lock is held across ``wipe_all`` while a wipe executes
        (R-02), so a registration arriving mid-wipe serialises after it:
        it reports False (it stopped nothing) and the store ends empty,
        matching the answer instead of claiming a cancellation that the
        still-running wipe contradicted.
        """
        with self._lock:
            cancelled = self._pending
            self._generation += 1
            self._pending = False
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            return cancelled

    def register(self) -> bool:
        """A tab registration or heartbeat cancels any pending wipe.

        Returns whether a pending wipe was actually cancelled (see
        :meth:`cancel`); False when nothing was pending or a wipe was
        already executing and therefore could not be stopped.
        """
        return self.cancel()

    def _execute(self, generation: int) -> None:
        # Execute-or-cancel is atomic (R-02): the generation check, the
        # pending-flag clearing and the wipe itself all run under the
        # manager lock, so no registration can slip between the decision
        # to wipe and the wipe running.
        with self._lock:
            if generation != self._generation or not self._pending:
                return
            self._pending = False
            self._timer = None
            self._store.wipe_all()

    def execute_now(self) -> bool:
        """Fire a pending wipe immediately; False when nothing is pending."""
        with self._lock:
            if not self._pending:
                return False
            # Advance the generation like cancel() does (R-06): a timer
            # callback for this wipe may already be waiting on the lock
            # (Timer.cancel cannot recall it), and with the generation
            # unchanged it could match the *next* scheduled wipe's
            # generation after a reschedule and wipe it immediately,
            # skipping its grace period.
            self._generation += 1
            self._pending = False
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._store.wipe_all()
            return True


# ---------------------------------------------------------------------------
# Extraction pipeline port (U1's two stages behind one call)
# ---------------------------------------------------------------------------


@dataclass
class ExtractionOutcome:
    """What one upload produced: persisted slabs plus text to index."""

    document_id: str
    confidence: Confidence
    warnings: list[str] = field(default_factory=list)
    slab_sets: list[SlabSet] = field(default_factory=list)
    sections: list[IndexSection] = field(default_factory=list)


class ExtractionPipeline(Protocol):
    """The U1 hand-off U2 depends on (Contract 1)."""

    def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome:
        """Parse and extract one PDF, raising ``ExtractionRefused`` on refusal."""
        ...


class U1ExtractionPipeline:
    """Production wiring of U1's pre-parser and slab extractor."""

    def __init__(self, store: Store, model_client: ModelClientPort) -> None:
        self._store = store
        self._model = model_client

    def extract(self, data: bytes, filename: str, document_id: str) -> ExtractionOutcome:
        from u1_extraction.extractor import SlabExtractor

        stream = io.BytesIO(data)
        stream.name = filename
        # Parse once here (the ApiLayer) and hand the result to the extractor
        # as data (ADR-004); a duplicate year is refused after the parse but
        # before any model call (FR6.3). The extractor then persists through
        # the store port under whatever epoch the route activated (FR5.3).
        parsed = PdfPreParser().parse(stream, document_id)
        if self._store.has_tax_year(parsed.document.tax_year):
            raise DuplicateTaxYearError(parsed.document.tax_year)
        result = SlabExtractor(self._model, self._store).extract(parsed)
        # Index the whole document, not only bracket tables: questions
        # about deductions or any other prose must find their text too.
        # Table chunks carry their tax year and filing status in the text
        # itself, so retrieval can tell one status's table from another.
        sections: list[IndexSection] = []
        for table in parsed.candidate_tables:
            status = parsed.table_status.get(table.table_id)
            heading = f"Tax year {parsed.document.tax_year}"
            if status is not None:
                heading += f" - {status.value}"
            sections.append(
                IndexSection(
                    page=table.page_number,
                    section_title=heading,
                    text=f"{heading} (page {table.page_number}):\n"
                    + parsed.normalized_markdown.get(table.table_id, table.markdown_text),
                )
            )
        for page_number in sorted(parsed.page_texts):
            page_text = parsed.page_texts[page_number]
            if page_text.strip():
                sections.append(IndexSection(page=page_number, text=page_text))
        return ExtractionOutcome(
            document_id=result.document_id,
            confidence=result.confidence,
            warnings=result.warnings,
            slab_sets=result.slab_sets,
            sections=sections,
        )


# ---------------------------------------------------------------------------
# Logging (NFR6.6: whitelisted JSON fields, never document text)
# ---------------------------------------------------------------------------


class JsonFormatter(logging.Formatter):
    """One JSON object per line with only the fields the NFR allows."""

    _EXTRA = (
        "request_id",
        "endpoint",
        "method",
        "duration_ms",
        "status",
        "tool_names",
        "refusal_code",
        "warning_count",
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        for key in self._EXTRA:
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info and record.exc_info[0] is not None:
            payload["error"] = record.exc_info[0].__name__
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Attach the JSON formatter once, to stderr, at INFO."""
    if logger.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _fail(
    status_code: int,
    code: ApiErrorCode,
    message: str,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
) -> NoReturn:
    raise ApiException(status_code, code, message, detail, headers)


def _envelope(
    status_code: int,
    code: ApiErrorCode,
    message: str,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error = ApiError(code=code, message=message, detail=detail)
    return JSONResponse(
        status_code=status_code,
        content=error.model_dump(mode="json", exclude_none=True),
        headers=headers,
    )


def _check_upload_caps(data: bytes) -> None:
    """Enforce the size and page caps before U1 parses any page (NFR5.3)."""
    if len(data) > MAX_UPLOAD_BYTES:
        _fail(
            413,
            ApiErrorCode.PAYLOAD_TOO_LARGE,
            f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB; "
            "upload a smaller PDF.",
        )
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = len(pdf.pages)
    except Exception:  # noqa: BLE001 - U1 classifies corrupt and encrypted PDFs
        return
    if pages > MAX_UPLOAD_PAGES:
        _fail(
            413,
            ApiErrorCode.PAYLOAD_TOO_LARGE,
            f"The PDF has {pages} pages, above the {MAX_UPLOAD_PAGES}-page limit; "
            "upload a smaller document.",
        )


# ---------------------------------------------------------------------------
# The app
# ---------------------------------------------------------------------------


def create_app(
    settings: Settings | None = None,
    *,
    store: Store | None = None,
    model_client: ModelClientPort | None = None,
    extraction_pipeline: ExtractionPipeline | None = None,
    wipe_delay_seconds: float = SESSION_WIPE_GRACE_SECONDS,
) -> FastAPI:
    """Build the app; every dependency is injectable for the test suite.

    Startup wipes the store after migrating it and seeds nothing (FR4.1,
    FR4.2): the app serves empty until the user uploads a file.
    """
    resolved = settings or load_settings()
    resolved.validate()
    configure_logging()

    if store is None:
        store = Store(resolved.db_path, resolved.embedding_dimensions)
    store.migrate()
    store.wipe_all()
    session_manager = SessionWipeManager(store, wipe_delay_seconds)
    model = model_client or LocalModelClient(
        resolved.local_llm_base_url,
        resolved.local_qwen_model,
        resolved.local_embedding_model,
        chat_timeout=resolved.chat_timeout_seconds,
        embed_timeout=resolved.embed_timeout_seconds,
        max_tokens=resolved.max_output_tokens,
    )
    pipeline = extraction_pipeline or U1ExtractionPipeline(store, model)
    retriever = Retriever(store, model)
    copilot = Copilot(store, retriever, model)

    app = FastAPI(title="TaxLens AI API", version="1.0.0")
    app.state.settings = resolved
    app.state.store = store
    app.state.model = model
    app.state.pipeline = pipeline
    app.state.retriever = retriever
    app.state.copilot = copilot
    app.state.session_manager = session_manager
    app.state.semaphore = asyncio.Semaphore(1)

    # -- middleware (last added is outermost) --------------------------------

    @app.middleware("http")
    async def single_request(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path in SESSION_PATHS:
            # A dying page's beacon cannot retry a 429, and a heartbeat must
            # always be able to cancel a pending wipe (ADR-002, FR5.3).
            return await call_next(request)
        semaphore: asyncio.Semaphore = request.app.state.semaphore
        if semaphore.locked():
            return _envelope(
                429,
                ApiErrorCode.TOO_MANY_REQUESTS,
                "Another request is in flight; retry shortly.",
                getattr(request.state, "request_id", None),
                headers={"Retry-After": "1"},
            )
        await semaphore.acquire()
        try:
            return await call_next(request)
        finally:
            semaphore.release()

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "endpoint": request.url.path,
                "method": request.method,
                "duration_ms": duration_ms,
                "status": response.status_code,
            },
        )
        response.headers["X-Request-ID"] = request_id
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[ALLOWED_ORIGIN],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # -- exception handlers --------------------------------------------------

    @app.exception_handler(ApiException)
    async def api_error_handler(request: Request, exc: ApiException) -> JSONResponse:
        return _envelope(exc.status_code, exc.code, exc.message, exc.detail, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        detail = "; ".join(
            f"{'.'.join(str(part) for part in error.get('loc', ()))}: {error.get('msg', '')}"
            for error in exc.errors()
        )
        return _envelope(
            422,
            ApiErrorCode.VALIDATION_ERROR,
            "Request validation failed.",
            detail[:500] or None,
        )

    @app.exception_handler(ModelUnavailable)
    async def model_handler(request: Request, exc: ModelUnavailable) -> JSONResponse:
        if exc.reason_code == ModelUnavailableReason.TIMEOUT:
            return _envelope(504, ApiErrorCode.MODEL_TIMEOUT, exc.message)
        return _envelope(503, ApiErrorCode.MODEL_UNAVAILABLE, exc.message)

    @app.exception_handler(PersistenceError)
    async def persistence_handler(request: Request, exc: PersistenceError) -> JSONResponse:
        logger.error("persistence error", exc_info=exc)
        return _envelope(
            500,
            ApiErrorCode.PERSISTENCE_ERROR,
            "The request could not be persisted; no data was changed.",
        )

    @app.exception_handler(ReconciliationError)
    async def reconciliation_handler(request: Request, exc: ReconciliationError) -> JSONResponse:
        return _envelope(
            500,
            ApiErrorCode.PERSISTENCE_ERROR,
            f"The tax result did not reconcile: {exc}",
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            code = ApiErrorCode.NOT_FOUND
        elif exc.status_code == 429:
            code = ApiErrorCode.TOO_MANY_REQUESTS
        elif 400 <= exc.status_code < 500:
            code = ApiErrorCode.VALIDATION_ERROR
        else:
            code = ApiErrorCode.PERSISTENCE_ERROR
        return _envelope(exc.status_code, code, str(exc.detail))

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("unexpected error", exc_info=exc)
        return _envelope(
            500,
            ApiErrorCode.PERSISTENCE_ERROR,
            "An internal error occurred; the request was not completed.",
        )

    # -- routes --------------------------------------------------------------

    @app.get("/health")
    def health() -> dict[str, str]:
        """A cheap liveness check for the single-command startup."""
        return {"status": "ok"}

    @app.post("/session/register", response_model=SessionStatusResponse)
    @app.post("/session/heartbeat", response_model=SessionStatusResponse)
    def register_tab(
        request: Request, body: SessionRegisterRequest | None = None
    ) -> SessionStatusResponse:
        """A tab registered or beat: cancel any pending wipe (ADR-002)."""
        manager: SessionWipeManager = request.app.state.session_manager
        manager.register()
        # Report the pending state as it stands after the atomic
        # execute-or-cancel decision, never a hoped-for cancellation: a
        # registration that arrived mid-wipe serialised after the wipe, so
        # this reads False with the store already empty (R-02).
        return SessionStatusResponse(status="ok", pending_wipe=manager.pending_wipe)

    @app.post("/session/reset", response_model=SessionStatusResponse, status_code=202)
    @app.post("/session/end", response_model=SessionStatusResponse, status_code=202)
    def reset_session(request: Request) -> SessionStatusResponse:
        """Accept a reset/end-session signal as a pending wipe (idempotent).

        Beacon-safe: accepted while busy rather than rejected, held for the
        grace period, then executed (FR5.2, FR5.3). Safe on an empty store.
        """
        manager: SessionWipeManager = request.app.state.session_manager
        manager.schedule()
        return SessionStatusResponse(status="pending", pending_wipe=True)

    @app.post("/documents", response_model=ExtractionAccepted)
    def upload_document(
        request: Request,
        file: Annotated[UploadFile, File()],
    ) -> ExtractionAccepted:
        """Upload one PDF file and extract its slabs synchronously (FR4.3).

        The atomic sequence (ADR-004, under the store epoch activated here):
        extract (the production pipeline parses once and itself refuses a
        duplicate year before extraction) -> duplicate refusal for any other
        pipeline -> persist -> index -> only after full success, evict the
        oldest-uploaded year when a third distinct year arrives. A failed
        step changes nothing retained; a storage failure during extraction
        or while saving slab sets, and an indexing failure, compensates by
        deleting the just-persisted bundle; a session-ended persistence
        refusal discards the result (FR5.3, FR6.4).
        """
        current: Store = request.app.state.store
        data = file.file.read()
        filename = file.filename or "upload.pdf"
        _check_upload_caps(data)
        document_id = uuid.uuid4().hex
        current.begin_operation()
        try:
            pre_retained = set(current.retained_years())
            try:
                outcome = request.app.state.pipeline.extract(data, filename, document_id)
            except DuplicateTaxYearError as exc:
                _fail(
                    409,
                    ApiErrorCode.CONFLICT,
                    f"Tax year {exc.tax_year} is already uploaded; "
                    "upload a different tax year or reset the workspace.",
                )
            except PersistenceError as exc:
                # A storage failure mid-extraction can leave a partial
                # bundle already persisted by the extractor (document row
                # plus earlier slab sets, FR6.4): compensate by deleting
                # this upload's bundle before returning the error (R-05),
                # matching the indexing/eviction compensation below. The
                # bundle is keyed by the document id handed to the
                # pipeline, so this cannot touch a retained upload.
                current.delete_document_bundle(document_id)
                if _is_session_ended(exc):
                    _fail(
                        409,
                        ApiErrorCode.SESSION_ENDED,
                        "The session ended while this upload was in flight; "
                        "the upload was discarded.",
                    )
                raise
            except ExtractionRefused as exc:
                _fail(
                    422,
                    ApiErrorCode.EXTRACTION_REFUSED,
                    exc.message,
                    detail=exc.rule or exc.reason_code.value,
                )
            outcome_years = list(dict.fromkeys(slab.tax_year for slab in outcome.slab_sets))
            duplicate_years = [year for year in outcome_years if year in pre_retained]
            if duplicate_years:
                _fail(
                    409,
                    ApiErrorCode.CONFLICT,
                    f"Tax year {duplicate_years[0]} is already uploaded; "
                    "upload a different tax year or reset the workspace.",
                )
            tax_year = outcome_years[0] if outcome_years else current.latest_year()
            try:
                if outcome_years:
                    current.ensure_upload_recorded(outcome.document_id, outcome_years[0], filename)
                for slabs in outcome.slab_sets:
                    current.save_slab_set(slabs)
            except PersistenceError as exc:
                # Storage failure while saving slab sets (R-05): an earlier
                # set of this upload may already be persisted, so delete
                # the whole new bundle before returning the error, leaving
                # retained years unchanged (FR6.4).
                current.delete_document_bundle(outcome.document_id)
                if _is_session_ended(exc):
                    _fail(
                        409,
                        ApiErrorCode.SESSION_ENDED,
                        "The session ended while this upload was in flight; "
                        "the upload was discarded.",
                    )
                raise
            if outcome.sections and tax_year is not None:
                try:
                    request.app.state.retriever.index_document(
                        outcome.document_id, tax_year, outcome.sections
                    )
                except PersistenceError as exc:
                    current.delete_document_bundle(outcome.document_id)
                    if _is_session_ended(exc):
                        _fail(
                            409,
                            ApiErrorCode.SESSION_ENDED,
                            "The session ended while this upload was in flight; "
                            "the upload was discarded.",
                        )
                    raise
                except Exception:
                    # Indexing failed: compensate by deleting the
                    # just-persisted bundle, leaving retained years intact.
                    current.delete_document_bundle(outcome.document_id)
                    raise
            # Full success only now: evict oldest-uploaded years beyond two.
            while len(current.retained_years()) > MAX_RETAINED_YEARS:
                oldest = current.retained_years()[0]
                if oldest == tax_year:
                    break
                try:
                    current.delete_year_cascade(oldest)
                except Exception:
                    # Eviction rolled back: compensate the new bundle away
                    # rather than leaving three years retained (ADR-004).
                    current.delete_document_bundle(outcome.document_id)
                    raise
            return ExtractionAccepted(
                document_id=outcome.document_id,
                confidence=outcome.confidence,
                warnings=outcome.warnings,
                slab_sets=outcome.slab_sets,
            )
        finally:
            current.end_operation()

    @app.get("/slabs", response_model=list[SlabSet])
    def list_slabs(
        request: Request,
        tax_year: Annotated[int | None, Query()] = None,
        filing_status: Annotated[FilingStatus | None, Query()] = None,
    ) -> list[SlabSet]:
        """Persisted slabs for a year and status (single by default)."""
        current: Store = request.app.state.store
        status = filing_status or FilingStatus.SINGLE
        year = tax_year if tax_year is not None else current.latest_year()
        if year is None:
            return []
        slabs = current.get_slabs(year, status)
        return [slabs] if slabs is not None else []

    @app.post("/simulate", response_model=SimulateResponse)
    def simulate(request: Request, body: SimulateRequest) -> SimulateResponse:
        """Deterministic tax computation for one income."""
        current: Store = request.app.state.store
        year = body.tax_year if body.tax_year is not None else current.latest_year()
        if year is None:
            _fail(
                422,
                ApiErrorCode.VALIDATION_ERROR,
                "No tax slabs are persisted yet; upload a document first.",
            )
        slabs = current.get_slabs(year, body.filing_status)
        if slabs is None:
            _fail(
                422,
                ApiErrorCode.VALIDATION_ERROR,
                f"No slabs for tax year {year} and status {body.filing_status.value}.",
            )
        try:
            result = calculate_tax(body.income, body.filing_status, year, slabs)
        except NegativeIncomeError as exc:
            _fail(422, ApiErrorCode.VALIDATION_ERROR, str(exc))
        return SimulateResponse(
            tax=round_display(result.tax),
            effective_rate=round_display(result.effective_rate),
            marginal_rate=round_display(result.marginal_rate),
            taxable_income=round_display(result.taxable_income),
            deduction=round_display(result.deduction),
            buckets=[
                BucketOut(
                    rate_pct=bucket.rate_pct,
                    in_bucket=round_display(bucket.in_bucket),
                    owed=round_display(bucket.owed),
                )
                for bucket in result.buckets
            ],
        )

    @app.post("/chat", response_model=ChatResponse)
    def chat(request: Request, body: ChatRequest) -> ChatResponse:
        """One grounded copilot question (non-streaming)."""
        try:
            answer = request.app.state.copilot.answer(
                body.message,
                body.history,
                filing_status=body.filing_status,
                tax_year=body.tax_year,
                income=body.income,
            )
        except PersistenceError as exc:
            if _is_session_ended(exc):
                _fail(
                    409,
                    ApiErrorCode.SESSION_ENDED,
                    "The session ended while this question was in flight; "
                    "the answer was discarded.",
                )
            raise
        return ChatResponse(
            answer=answer.answer,
            citations=answer.citation_dtos(),
            tool_calls=answer.tool_call_dtos(),
        )

    @app.get("/diff", response_model=DiffResponse)
    def diff(
        request: Request,
        prior_year: Annotated[int, Query()],
        uploaded_year: Annotated[int, Query()],
        filing_status: Annotated[FilingStatus, Query()],
    ) -> DiffResponse:
        """Year-over-year threshold and deduction deltas."""
        current: Store = request.app.state.store
        if prior_year == uploaded_year:
            _fail(
                422,
                ApiErrorCode.VALIDATION_ERROR,
                "prior_year and uploaded_year must differ.",
            )
        prior = current.get_slabs(prior_year, filing_status)
        uploaded = current.get_slabs(uploaded_year, filing_status)
        missing = [
            str(year)
            for year, slabs in ((prior_year, prior), (uploaded_year, uploaded))
            if slabs is None
        ]
        if missing:
            _fail(
                404,
                ApiErrorCode.NOT_FOUND,
                f"No persisted slabs for tax year {', '.join(missing)} "
                f"({filing_status.value}).",
            )
        assert prior is not None and uploaded is not None
        result = yoy_diff(prior, uploaded, filing_status)
        return DiffResponse(
            deduction_delta=round_display(result.deduction_delta),
            brackets=[
                BracketDeltaOut(
                    rate_pct=bracket.rate_pct,
                    threshold_delta=round_display(bracket.threshold_delta),
                )
                for bracket in result.brackets
            ],
        )

    return app


__all__ = [
    "ALLOWED_ORIGIN",
    "MAX_RETAINED_YEARS",
    "MAX_UPLOAD_BYTES",
    "MAX_UPLOAD_PAGES",
    "SESSION_PATHS",
    "SESSION_WIPE_GRACE_SECONDS",
    "DuplicateTaxYearError",
    "ExtractionOutcome",
    "ExtractionPipeline",
    "JsonFormatter",
    "SessionWipeManager",
    "U1ExtractionPipeline",
    "configure_logging",
    "create_app",
]
