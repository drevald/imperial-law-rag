"""Гибридный поиск: dense + BM25 по нормализованному тексту, RRF."""

from __future__ import annotations

from .embeddings import Embedder
from .models import Chunk, RetrievedChunk
from .normalize import normalize_for_index
from .sparse import BM25, tokenize
from .store import InMemoryStore, QdrantStore


class HybridRetriever:
    def __init__(
        self,
        store: InMemoryStore | QdrantStore,
        embedder: Embedder,
        chunks: list[Chunk] | None = None,
        dense_pool: int = 20,
        sparse_pool: int = 20,
        rrf_k: int = 60,
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.chunks = chunks if chunks is not None else store.all_chunks()
        self.bm25 = BM25(self.chunks)
        self.dense_pool = dense_pool
        self.sparse_pool = sparse_pool
        self.rrf_k = rrf_k

    def search(
        self,
        question: str,
        top_k: int = 5,
        volume: str | None = None,
    ) -> list[RetrievedChunk]:
        normalized = normalize_for_index(question)
        query_vector = self.embedder.embed_query(normalized)
        dense = self.store.search(query_vector, self.dense_pool, volume=volume)

        def allow(index: int) -> bool:
            return volume is None or self.chunks[index].volume == volume

        sparse = self.bm25.search(normalized, self.sparse_pool, allow=allow)

        query_terms = set(tokenize(normalized))
        fused: dict[str, dict] = {}
        for rank, (chunk, _) in enumerate(dense):
            entry = fused.setdefault(
                chunk.chunk_id,
                {"chunk": chunk, "rrf": 0.0, "dense_rank": None, "sparse_rank": None},
            )
            entry["rrf"] += 1.0 / (self.rrf_k + rank + 1)
            entry["dense_rank"] = rank + 1

        for rank, (index, _) in enumerate(sparse):
            chunk = self.chunks[index]
            entry = fused.setdefault(
                chunk.chunk_id,
                {"chunk": chunk, "rrf": 0.0, "dense_rank": None, "sparse_rank": None},
            )
            entry["rrf"] += 1.0 / (self.rrf_k + rank + 1)
            entry["sparse_rank"] = rank + 1

        for entry in fused.values():
            chunk_terms = set(tokenize(entry["chunk"].embed_text))
            coverage = len(query_terms & chunk_terms) / max(1, len(query_terms))
            entry["coverage"] = coverage
            # Если чанк содержит все слова запроса — это сильный сигнал для точных имён.
            entry["boost"] = 1 + 0.5 * coverage + (1.0 if coverage >= 0.999 else 0.0)

        ordered = sorted(
            fused.values(),
            key=lambda item: (
                -item["rrf"] * item["boost"],
                item["dense_rank"] or 10**6,
                item["sparse_rank"] or 10**6,
            ),
        )
        return [
            RetrievedChunk(
                chunk=item["chunk"],
                score=float(item["rrf"]),
                dense_rank=item["dense_rank"],
                sparse_rank=item["sparse_rank"],
            )
            for item in ordered[:top_k]
        ]
