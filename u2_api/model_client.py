"""The local model client (Contract 3, BR2.12).

The only HTTP target is ``LOCAL_LLM_BASE_URL``; there is no other host, no
telemetry and no analytics. Timeouts are always set - the configured chat
budget (180 s by default, FR1.2) for a chat completion and 30 s for
embeddings - with one retry on a timeout or a connection error, then a typed
:class:`~u1_extraction.errors.ModelUnavailable`. Chat replies are returned
unchanged, so ``finish_reason`` survives to the extractor (FR1.3).
"""

from __future__ import annotations

from typing import Any

import httpx

from u1_extraction.errors import ModelUnavailable, ModelUnavailableReason
from u1_extraction.ports import EMBED_TIMEOUT_SECONDS

from .config import DEFAULT_CHAT_TIMEOUT_SECONDS, DEFAULT_MAX_OUTPUT_TOKENS

_UNREACHABLE_MESSAGE = "The local model server is not reachable. Start Ollama and retry."


class LocalModelClient:
    """OpenAI-compatible client for the configured local endpoint."""

    def __init__(
        self,
        base_url: str,
        chat_model: str,
        embedding_model: str,
        chat_timeout: float = DEFAULT_CHAT_TIMEOUT_SECONDS,
        embed_timeout: float = EMBED_TIMEOUT_SECONDS,
        max_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self._chat_timeout = chat_timeout
        self._embed_timeout = embed_timeout
        self._max_tokens = max_tokens
        self._client = client or httpx.Client()
        self._owns_client = client is None

    def close(self) -> None:
        """Close the underlying HTTP client when this object owns it."""
        if self._owns_client:
            self._client.close()

    # -- transport -----------------------------------------------------------

    def _post(self, path: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        try:
            response = self._client.post(url, json=payload, timeout=timeout)
        except httpx.TimeoutException as exc:
            raise ModelUnavailable(
                ModelUnavailableReason.TIMEOUT,
                f"the local model did not answer within {timeout:.0f} s; retry the request",
            ) from exc
        except httpx.HTTPError as exc:
            raise ModelUnavailable(
                ModelUnavailableReason.UNREACHABLE, _UNREACHABLE_MESSAGE
            ) from exc
        if response.status_code == 404:
            raise ModelUnavailable(
                ModelUnavailableReason.MISSING_MODEL,
                "the local model server does not have the configured model; pull it and retry",
            )
        if response.status_code >= 500:
            raise ModelUnavailable(ModelUnavailableReason.UNREACHABLE, _UNREACHABLE_MESSAGE)
        if response.status_code >= 400:
            raise ModelUnavailable(
                ModelUnavailableReason.UNREACHABLE,
                f"the local model server rejected the request ({response.status_code})",
            )
        try:
            data = response.json()
        except ValueError as exc:
            raise ModelUnavailable(
                ModelUnavailableReason.UNREACHABLE,
                "the local model server returned invalid JSON",
            ) from exc
        if not isinstance(data, dict):
            raise ModelUnavailable(
                ModelUnavailableReason.UNREACHABLE,
                "the local model server returned an unexpected JSON shape",
            )
        return data

    def _call_with_retry(
        self, path: str, payload: dict[str, Any], timeout: float
    ) -> dict[str, Any]:
        for attempt in range(2):
            try:
                return self._post(path, payload, timeout)
            except ModelUnavailable as exc:
                retryable = exc.reason_code in (
                    ModelUnavailableReason.TIMEOUT,
                    ModelUnavailableReason.UNREACHABLE,
                )
                if attempt == 0 and retryable:
                    continue
                raise
        raise AssertionError("unreachable")  # pragma: no cover - loop always returns or raises

    # -- the port ------------------------------------------------------------

    def chat(
        self,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """One OpenAI-compatible completion within the configured chat budget."""
        payload: dict[str, Any] = {
            "model": self.chat_model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": self._max_tokens,
        }
        if response_format is not None:
            payload["response_format"] = response_format
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        return self._call_with_retry("/chat/completions", payload, self._chat_timeout)

    def embed(self, texts: list[str]) -> list[list[float]]:
        """One embedding vector per text within the 30 s budget."""
        reply = self._call_with_retry(
            "/embeddings", {"model": self.embedding_model, "input": texts}, self._embed_timeout
        )
        data = reply.get("data")
        if not isinstance(data, list) or len(data) != len(texts):
            raise ModelUnavailable(
                ModelUnavailableReason.UNREACHABLE,
                "the local model server returned embeddings in an unexpected shape",
            )
        vectors: list[list[float]] = []
        for item in data:
            embedding = item.get("embedding") if isinstance(item, dict) else None
            if not isinstance(embedding, list):
                raise ModelUnavailable(
                    ModelUnavailableReason.UNREACHABLE,
                    "the local model server returned embeddings in an unexpected shape",
                )
            vectors.append([float(value) for value in embedding])
        return vectors


__all__ = ["LocalModelClient"]
