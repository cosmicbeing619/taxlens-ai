"""Protocol conformance and the documented timeout contract (Contract 1)."""

from __future__ import annotations

import ast
from pathlib import Path

from u1_extraction.ports import (
    CHAT_TIMEOUT_SECONDS,
    EMBED_TIMEOUT_SECONDS,
    ModelClientPort,
    PersistencePort,
)

from .helpers import FakeModelClient, MemoryPersistence

#: NFR5.1/NFR5.2: U1 has no network capability and no telemetry.
FORBIDDEN_IMPORTS = {
    "aiohttp",
    "http",
    "httpx",
    "requests",
    "sentry_sdk",
    "socket",
    "urllib",
    "urllib3",
}


def test_fakes_satisfy_the_runtime_checkable_protocols() -> None:
    assert isinstance(FakeModelClient(), ModelClientPort)
    assert isinstance(MemoryPersistence(), PersistencePort)


def test_a_non_conforming_object_is_not_a_port() -> None:
    class NotAPort:
        def chat(self) -> None:
            """Not the port signature, but protocols are structural."""

    assert isinstance(NotAPort(), ModelClientPort) is False
    assert isinstance(object(), PersistencePort) is False


def test_timeout_budgets_are_the_contract_values() -> None:
    assert CHAT_TIMEOUT_SECONDS == 60.0
    assert EMBED_TIMEOUT_SECONDS == 30.0


def test_port_docstrings_document_timeouts_and_atomic_replace() -> None:
    assert "60 s" in (ModelClientPort.chat.__doc__ or "")
    assert "30 s" in (ModelClientPort.embed.__doc__ or "")
    assert "Atomically" in (PersistencePort.save_slab_set.__doc__ or "")


def test_library_makes_no_network_or_telemetry_imports() -> None:
    package = Path(__file__).resolve().parents[1] / "u1_extraction"
    offenders: list[tuple[str, str]] = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if name.split(".")[0] in FORBIDDEN_IMPORTS:
                    offenders.append((path.name, name))
    assert offenders == []


def test_fake_model_embeds_one_vector_per_text() -> None:
    client = FakeModelClient()
    vectors = client.embed(["one", "two", "three"])
    assert len(vectors) == 3
    assert all(len(vector) == len(vectors[0]) for vector in vectors)
