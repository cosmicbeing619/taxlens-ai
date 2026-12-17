"""Hybrid retrieval over document chunks (BR2.6, BR2.6b).

Text is chunked to at most 1200 characters, embedded through the model port,
and searched twice - FTS5 (BM25) and sqlite-vec (cosine) - then fused with
Reciprocal Rank Fusion, ``1 / (60 + rank)`` per list with ranks starting at 1.
Ties break on ``chunk_id`` so the order is deterministic. A chunk is relevant
when its cosine similarity is at least 0.5 or it matched an FTS query term.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from u1_extraction.ports import ModelClientPort

from .models import MAX_CHUNK_CHARS, DocumentChunk
from .store import Store

#: RRF's rank constant (BR2.6).
RRF_K = 60
#: Chunks handed to the copilot.
TOP_K = 5
#: Minimum cosine similarity of a relevant vector hit (BR2.6b).
COSINE_FLOOR = 0.5
#: Candidates read from each ranking before fusion.
CANDIDATES = 20

_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class IndexSection:
    """Rule or footnote text with its provenance, ready to index."""

    page: int
    text: str
    section_title: str | None = None


@dataclass(frozen=True)
class RetrievedChunk:
    """One fused hit with the evidence the relevance floor uses."""

    chunk: DocumentChunk
    score: float
    cosine: float | None
    bm25_matched: bool

    @property
    def relevant(self) -> bool:
        """BR2.6b: a vector hit above the floor or an FTS match."""
        return self.bm25_matched or (self.cosine is not None and self.cosine >= COSINE_FLOOR)


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into non-empty chunks of at most ``max_chars`` characters."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    pieces: list[str] = []
    current = ""
    for sentence in _SENTENCE_BREAK.split(normalized):
        while len(sentence) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:max_chars])
            sentence = sentence[max_chars:]
        if not sentence:
            continue
        if not current:
            current = sentence
        elif len(current) + 1 + len(sentence) <= max_chars:
            current = f"{current} {sentence}"
        else:
            pieces.append(current)
            current = sentence
    if current:
        pieces.append(current)
    return pieces


def build_chunks(
    document_id: str,
    tax_year: int,
    page: int,
    text: str,
    section_title: str | None = None,
    start_index: int = 0,
) -> list[DocumentChunk]:
    """Chunk one section into ``DocumentChunk`` records with stable ids."""
    return [
        DocumentChunk(
            chunk_id=f"{document_id}:p{page}:c{start_index + offset}",
            document_id=document_id,
            tax_year=tax_year,
            page=page,
            section_title=section_title,
            text=piece,
        )
        for offset, piece in enumerate(chunk_text(text))
    ]


def reciprocal_rank_fusion(
    fts_ids: Sequence[str], vector_ids: Sequence[str], k: int = RRF_K
) -> dict[str, float]:
    """Fuse two ranked id lists into ``chunk_id -> score`` (BR2.6)."""
    scores: dict[str, float] = {}
    for ranking in (fts_ids, vector_ids):
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores


class Retriever:
    """Indexing and question-time retrieval over the shared store."""

    def __init__(
        self,
        store: Store,
        model_client: ModelClientPort,
        top_k: int = TOP_K,
        candidates: int = CANDIDATES,
    ) -> None:
        self._store = store
        self._model = model_client
        self._top_k = top_k
        self._candidates = candidates

    def index_document(
        self, document_id: str, tax_year: int, sections: Sequence[IndexSection]
    ) -> list[DocumentChunk]:
        """Chunk, embed and atomically store one document's rule text (W3)."""
        chunks: list[DocumentChunk] = []
        for section in sections:
            chunks.extend(
                build_chunks(
                    document_id,
                    tax_year,
                    section.page,
                    section.text,
                    section.section_title,
                    start_index=len(chunks),
                )
            )
        if not chunks:
            self._store.save_chunks(document_id, [], {}, self._model_name())
            return []
        # Embed in batches: a whole-document index is ~100 chunks, and one
        # giant embeddings request is the part most likely to be refused
        # or time out against a local model server.
        vectors: list[list[float]] = []
        for start in range(0, len(chunks), 32):
            batch = chunks[start : start + 32]
            batch_vectors = self._model.embed([chunk.text for chunk in batch])
            if len(batch_vectors) != len(batch):
                raise ValueError(
                    f"the model returned {len(batch_vectors)} embeddings for {len(batch)} chunks"
                )
            vectors.extend(batch_vectors)
        embeddings = {chunk.chunk_id: vector for chunk, vector in zip(chunks, vectors, strict=True)}
        self._store.save_chunks(document_id, chunks, embeddings, self._model_name())
        return chunks

    def _model_name(self) -> str:
        return str(getattr(self._model, "embedding_model", "local-embedding"))

    def retrieve(self, question: str) -> list[RetrievedChunk]:
        """Fuse both rankings, apply the floor and keep the top 5 (BR2.6b)."""
        vector = self._model.embed([question])[0]
        fts_hits = self._store.search_fts(question, self._candidates)
        vector_hits = self._store.search_vectors(vector, self._candidates)
        fts_ids = [chunk_id for chunk_id, _ in fts_hits]
        vector_ids = [chunk_id for chunk_id, _ in vector_hits]
        cosine = dict(vector_hits)
        scores = reciprocal_rank_fusion(fts_ids, vector_ids)
        ordered = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
        fused: list[RetrievedChunk] = []
        for chunk_id in ordered[: self._top_k]:
            chunk = self._store.get_chunk(chunk_id)
            if chunk is None:  # pragma: no cover - FTS and chunks commit together
                continue
            fused.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=scores[chunk_id],
                    cosine=cosine.get(chunk_id),
                    bm25_matched=chunk_id in set(fts_ids),
                )
            )
        return [hit for hit in fused if hit.relevant]


__all__ = [
    "CANDIDATES",
    "COSINE_FLOOR",
    "RRF_K",
    "TOP_K",
    "IndexSection",
    "RetrievedChunk",
    "Retriever",
    "build_chunks",
    "chunk_text",
    "reciprocal_rank_fusion",
]
