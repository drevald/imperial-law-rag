from __future__ import annotations

from dataclasses import dataclass, field

from .normalize import normalize_for_index


@dataclass(frozen=True)
class Page:
    volume: str
    page: int
    text: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    volume: str
    page: int
    article: str | None
    text: str

    @property
    def embed_text(self) -> str:
        return normalize_for_index(self.text)


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: Chunk
    score: float
    dense_rank: int | None = None
    sparse_rank: int | None = None


@dataclass
class Answer:
    text: str
    refused: bool
    citations: list[int] = field(default_factory=list)
    sources: list[RetrievedChunk] = field(default_factory=list)
