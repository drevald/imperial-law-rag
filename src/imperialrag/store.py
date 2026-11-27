"""Хранилища: in-memory для разработки и Qdrant для контура."""

from __future__ import annotations

import uuid

import numpy as np

from .models import Chunk


class InMemoryStore:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._matrix = np.zeros((0, 0), dtype=np.float32)

    def upsert(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        self._chunks = list(chunks)
        matrix = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._matrix = matrix / norms

    def all_chunks(self) -> list[Chunk]:
        return list(self._chunks)

    def search(
        self,
        query_vector: np.ndarray,
        limit: int,
        volume: str | None = None,
    ) -> list[tuple[Chunk, float]]:
        if not self._chunks:
            return []
        query = np.asarray(query_vector, dtype=np.float32)
        norm = float(np.linalg.norm(query))
        if norm:
            query = query / norm
        scores = self._matrix @ query

        mask = np.array(
            [volume is None or chunk.volume == volume for chunk in self._chunks],
            dtype=bool,
        )
        indices = np.where(mask)[0]
        indices = indices[np.argsort(scores[indices])[::-1][:limit]]
        return [(self._chunks[i], float(scores[i])) for i in indices]


class QdrantStore:
    def __init__(self, url: str, collection: str, dim: int) -> None:
        try:
            from qdrant_client import QdrantClient
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Установите extras: pip install -e '.[qdrant]'") from exc

        self._client = QdrantClient(url=url)
        self._collection = collection
        self._dim = dim
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        from qdrant_client.models import Distance, VectorParams

        if not self._client.collection_exists(self._collection):
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(size=self._dim, distance=Distance.COSINE),
            )

    def upsert(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        from qdrant_client.models import PointStruct

        points = [
            PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, chunk.chunk_id)),
                vector=np.asarray(vector, dtype=np.float32).tolist(),
                payload={
                    "chunk_id": chunk.chunk_id,
                    "volume": chunk.volume,
                    "page": chunk.page,
                    "article": chunk.article,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]
        self._client.upsert(collection_name=self._collection, points=points, wait=True)

    def search(
        self,
        query_vector: np.ndarray,
        limit: int,
        volume: str | None = None,
    ) -> list[tuple[Chunk, float]]:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        query_filter = None
        if volume:
            query_filter = Filter(
                must=[FieldCondition(key="volume", match=MatchValue(value=volume))]
            )

        hits = self._client.search(
            collection_name=self._collection,
            query_vector=np.asarray(query_vector, dtype=np.float32).tolist(),
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
        return [(_chunk_from_payload(hit.payload or {}), float(hit.score)) for hit in hits]

    def all_chunks(self) -> list[Chunk]:
        chunks: list[Chunk] = []
        offset = None
        while True:
            points, offset = self._client.scroll(
                collection_name=self._collection,
                limit=256,
                offset=offset,
                with_payload=True,
            )
            chunks.extend(_chunk_from_payload(point.payload or {}) for point in points)
            if offset is None:
                break
        return chunks


def _chunk_from_payload(payload: dict) -> Chunk:
    return Chunk(
        chunk_id=payload["chunk_id"],
        volume=payload["volume"],
        page=int(payload["page"]),
        article=payload.get("article"),
        text=payload["text"],
    )
