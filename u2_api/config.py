"""Production configuration (NFR5.1, BR2.12).

Every value comes from the environment with a local-only default. The one
hard rule is the loopback check: ``LOCAL_LLM_BASE_URL`` must point at this
machine (``localhost``, ``127.0.0.1`` or ``::1``) or the app refuses to start,
so no request can ever leave the machine.
"""

from __future__ import annotations

import ipaddress
import os
import socket
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

#: Contract 3's default endpoint.
DEFAULT_BASE_URL = "http://localhost:11434/v1"
#: The configured chat model; a tag of the local Ollama server.
DEFAULT_QWEN_MODEL = "qwen2.5:7b-instruct"
#: The configured embedding model.
DEFAULT_EMBEDDING_MODEL = "nomic-embed-text"
#: Vector width of the configured embedding model (nomic-embed-text: 768).
DEFAULT_EMBEDDING_DIMENSIONS = 768
#: Chat output cap. A multi-status slab reply is large; a smaller cap cuts the
#: JSON off mid-object and the extraction refuses the document.
DEFAULT_MAX_OUTPUT_TOKENS = 8192
#: Chat timeout. A cold local model has to load before it answers, so a short
#: timeout fails the first upload after every restart.
DEFAULT_CHAT_TIMEOUT_SECONDS = 180.0
#: One SQLite file in the project directory.
DEFAULT_DB_PATH = "taxlens.db"


class ConfigError(RuntimeError):
    """The configuration would let the app talk to a non-local host."""


def is_loopback_url(url: str) -> bool:
    """True when ``url``'s host is this machine (literal or resolved)."""
    candidate = url if "//" in url else f"//{url}"
    host = urlsplit(candidate).hostname
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    addresses = {info[4][0] for info in infos}
    return bool(addresses) and all(
        ipaddress.ip_address(address).is_loopback for address in addresses
    )


@dataclass(frozen=True)
class Settings:
    """Runtime configuration resolved once at startup."""

    local_llm_base_url: str = DEFAULT_BASE_URL
    local_qwen_model: str = DEFAULT_QWEN_MODEL
    local_embedding_model: str = DEFAULT_EMBEDDING_MODEL
    embedding_dimensions: int = DEFAULT_EMBEDDING_DIMENSIONS
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS
    db_path: Path = Path(DEFAULT_DB_PATH)
    chat_timeout_seconds: float = DEFAULT_CHAT_TIMEOUT_SECONDS
    embed_timeout_seconds: float = 30.0

    def validate(self) -> None:
        """Refuse to start when the model endpoint is not loopback (NFR5.1)."""
        if not is_loopback_url(self.local_llm_base_url):
            raise ConfigError(
                "LOCAL_LLM_BASE_URL must point at this machine "
                f"(localhost, 127.0.0.1 or ::1); got {self.local_llm_base_url!r}"
            )
        if self.embedding_dimensions < 1:
            raise ConfigError("embedding dimensions must be positive")
        if self.max_output_tokens < 1:
            raise ConfigError("LOCAL_LLM_MAX_TOKENS must be positive")
        if self.chat_timeout_seconds <= 0:
            raise ConfigError("LOCAL_LLM_CHAT_TIMEOUT_SECONDS must be positive")


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings from ``env`` (default: the process environment)."""
    values = os.environ if env is None else env
    return Settings(
        local_llm_base_url=values.get("LOCAL_LLM_BASE_URL", DEFAULT_BASE_URL),
        local_qwen_model=values.get("LOCAL_QWEN_MODEL", DEFAULT_QWEN_MODEL),
        local_embedding_model=values.get("LOCAL_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL),
        embedding_dimensions=int(
            values.get("LOCAL_EMBEDDING_DIMENSIONS", DEFAULT_EMBEDDING_DIMENSIONS)
        ),
        max_output_tokens=int(values.get("LOCAL_LLM_MAX_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS)),
        chat_timeout_seconds=float(
            values.get("LOCAL_LLM_CHAT_TIMEOUT_SECONDS", DEFAULT_CHAT_TIMEOUT_SECONDS)
        ),
        db_path=Path(values.get("TAXLENS_DB_PATH", DEFAULT_DB_PATH)),
    )


__all__ = [
    "DEFAULT_CHAT_TIMEOUT_SECONDS",
    "DEFAULT_MAX_OUTPUT_TOKENS",
    "DEFAULT_BASE_URL",
    "DEFAULT_DB_PATH",
    "DEFAULT_EMBEDDING_DIMENSIONS",
    "DEFAULT_EMBEDDING_MODEL",
    "DEFAULT_QWEN_MODEL",
    "ConfigError",
    "Settings",
    "is_loopback_url",
    "load_settings",
]
