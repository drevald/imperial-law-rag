"""Эмбеддинги: офлайн hash-бэкенд для тестов и bge-m3 для прода."""

from __future__ import annotations

import hashlib
import os
from typing import Protocol

import numpy as np

from .sparse import tokenize


class Embedder(Protocol):
    dim: int

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


class HashEmbedder:
    """Детерминированный hashing-trick эмбеддер.

    Нужен, чтобы весь пайплайн, тесты и eval гонялись на CPU без модели.
    Для демо качества используйте bge-m3.
    """

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dim, dtype=np.float32)
        for token in tokenize(text):
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = float(np.linalg.norm(vector))
        return vector / norm if norm else vector

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self._embed(text) for text in texts])

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed(text)


class BGEM3Embedder:
    """Multilingual bge-m3, 1024 измерения. Требует sentence-transformers."""

    dim = 1024

    def __init__(self, model_name: str = "BAAI/bge-m3", device: str | None = None) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - зависит от окружения
            raise RuntimeError(
                "Для bge-m3 установите extras: pip install -e '.[bge]'"
            ) from exc
        self._model = SentenceTransformer(model_name, device=device)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return self._model.encode(
            texts, normalize_embeddings=True, batch_size=16
        ).astype(np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        return self._model.encode([text], normalize_embeddings=True)[0].astype(np.float32)


def build_embedder(name: str) -> Embedder:
    if name in {"hash", "offline"}:
        return HashEmbedder()
    if name in {"bge-m3", "bge"}:
        return BGEM3Embedder(device=os.environ.get("EMBEDDING_DEVICE") or None)
    raise ValueError(f"Неизвестный эмбеддер: {name}")
