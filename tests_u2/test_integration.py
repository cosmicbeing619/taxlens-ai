"""Integration: the whole flow with fakes, restart persistence, the HTTP client."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from u1_extraction.errors import ModelUnavailable, ModelUnavailableReason
from u2_api.config import Settings
from u2_api.main import ExtractionOutcome, create_app
from u2_api.model_client import LocalModelClient
from u2_api.retrieval import IndexSection
from u2_api.store import Store

from .helpers import (
    FakeModelClient,
    FakePipeline,
    default_outcome,
    mockup_prior_set,
    mockup_slab_set,
    text_reply,
)


def pdf_upload(client: TestClient) -> httpx.Response:
    return client.post(
        "/documents",
        files={"file": ("tax.pdf", b"%PDF-1.4 not really", "application/pdf")},
    )


def test_upload_slabs_simulate_chat_diff(
    app_client: TestClient,
    store: Store,
    fake_model: FakeModelClient,
    fake_u1: FakePipeline,
) -> None:
    outcome = ExtractionOutcome(
        document_id="doc-1",
        confidence=default_outcome(mockup_slab_set()).confidence,
        slab_sets=[mockup_slab_set()],
        sections=[
            IndexSection(
                page=4,
                section_title="Single",
                text="The standard deduction is 15000 for single filers.",
            )
        ],
    )
    fake_u1.outcome = outcome
    assert pdf_upload(app_client).status_code == 200

    slabs = app_client.get("/slabs").json()
    assert slabs[0]["standard_deduction"] == 15000.0

    simulated = app_client.post(
        "/simulate", json={"income": 120000, "filing_status": "single"}
    ).json()
    assert simulated["tax"] == 17760.0

    fake_model.replies = [text_reply("The standard deduction is $15,000 [2025, 4].")]
    chat = app_client.post("/chat", json={"message": "What is the deduction?"})
    assert chat.status_code == 200
    assert chat.json()["citations"][0]["page"] == 4
    assert store.count_turns() == 2

    fake_u1.outcome = ExtractionOutcome(
        document_id="doc-2",
        confidence=outcome.confidence,
        slab_sets=[mockup_prior_set()],
    )
    assert pdf_upload(app_client).status_code == 200
    diff = app_client.get(
        "/diff",
        params={"prior_year": 2024, "uploaded_year": 2025, "filing_status": "single"},
    )
    assert diff.status_code == 200
    assert diff.json()["deduction_delta"] == 400.0


def test_restart_starts_empty(tmp_path: Path) -> None:
    db = tmp_path / "restart.db"
    model = FakeModelClient()
    pipeline = FakePipeline(outcome=default_outcome(mockup_slab_set()))
    first = Store(db, embedding_dimensions=4)
    app = create_app(
        Settings(db_path=db),
        store=first,
        model_client=model,
        extraction_pipeline=pipeline,
    )
    with TestClient(app) as client:
        assert pdf_upload(client).status_code == 200
    first.close()

    second = Store(db, embedding_dimensions=4)
    app = create_app(
        Settings(db_path=db),
        store=second,
        model_client=FakeModelClient(),
        extraction_pipeline=FakePipeline(),
    )
    try:
        with TestClient(app) as client:
            # FR4.1: startup wipes whatever a previous run left behind.
            assert client.get("/slabs").json() == []
            response = client.post("/simulate", json={"income": 120000, "filing_status": "single"})
            assert response.status_code == 422
    finally:
        second.close()


# ---------------------------------------------------------------------------
# LocalModelClient over an in-memory transport (Contract 3)
# ---------------------------------------------------------------------------


def make_client(handler) -> LocalModelClient:  # type: ignore[no-untyped-def]
    return LocalModelClient(
        "http://localhost:11434/v1",
        "qwen-test",
        "embed-test",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_model_client_chat_success() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        payload = json.loads(request.content)
        assert payload["model"] == "qwen-test"
        assert payload["temperature"] == 0
        assert payload["max_tokens"] == 8192
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    reply = make_client(handler).chat([{"role": "user", "content": "hello"}])
    assert reply["choices"][0]["message"]["content"] == "hi"
    assert seen == ["/v1/chat/completions"]


def test_model_client_preserves_finish_reason() -> None:
    # FR1.3 transport: the reply mapping must keep finish_reason for the extractor.
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": ""}, "finish_reason": "length"},
                ]
            },
        )

    reply = make_client(handler).chat([{"role": "user", "content": "hello"}])
    assert reply["choices"][0]["finish_reason"] == "length"


def test_model_client_embed_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/embeddings"
        return httpx.Response(200, json={"data": [{"embedding": [0.1, 0.2]}]})

    assert make_client(handler).embed(["a"]) == [[0.1, 0.2]]


def test_model_client_retries_once_then_succeeds() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("refused", request=request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    assert make_client(handler).chat([])["choices"][0]["message"]["content"] == "ok"
    assert len(attempts) == 2


def test_model_client_timeout_is_typed_after_one_retry() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(ModelUnavailable) as raised:
        make_client(handler).chat([])
    assert raised.value.reason_code == ModelUnavailableReason.TIMEOUT
    assert len(attempts) == 2


def test_model_client_missing_model_is_not_retried() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(404, json={"error": "model not found"})

    with pytest.raises(ModelUnavailable) as raised:
        make_client(handler).chat([])
    assert raised.value.reason_code == ModelUnavailableReason.MISSING_MODEL
    assert len(attempts) == 1


def test_model_client_server_error_is_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    with pytest.raises(ModelUnavailable) as raised:
        make_client(handler).chat([])
    assert raised.value.reason_code == ModelUnavailableReason.UNREACHABLE


def test_model_client_invalid_json_is_typed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json")

    with pytest.raises(ModelUnavailable):
        make_client(handler).chat([])


def test_model_client_embed_shape_mismatch_is_typed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"embedding": [1.0]}]})

    with pytest.raises(ModelUnavailable, match="shape"):
        make_client(handler).embed(["a", "b"])


def test_model_client_close_only_owns_its_client() -> None:
    injected = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200)))
    client = make_client(lambda request: httpx.Response(200))
    client.close()
    assert injected.is_closed is False
    owned = LocalModelClient("http://localhost:11434/v1", "qwen", "embed", client=injected)
    owned.close()
    assert injected.is_closed is False
    injected.close()
