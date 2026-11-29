"""Сборка пайплайна: страницы → чанки → индекс → ответ."""

from __future__ import annotations

import re
from pathlib import Path

from .chunking import chunk_page
from .config import Settings, load_settings
from .embeddings import build_embedder
from .io import read_text, split_pages
from .llm import ExtractiveLLM, LLM, OpenAICompatLLM
from .models import Chunk, Page
from .pipeline import RAGPipeline
from .retrieval import HybridRetriever
from .store import InMemoryStore, QdrantStore


def _page_number(name: str, fallback: int) -> int:
    match = re.search(r"(\d+)\s*$", name)
    return int(match.group(1)) if match else fallback


def load_pages(path: Path) -> list[Page]:
    if path.is_file():
        parts = split_pages(read_text(path))
        return [
            Page(volume=path.stem, page=number, text=text)
            for number, text in enumerate(parts, start=1)
        ]

    files = sorted(path.glob("page-*.txt")) or sorted(path.glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"В {path} нет .txt страниц")

    volume = path.name
    pages: list[Page] = []
    for index, file in enumerate(files, start=1):
        parts = split_pages(read_text(file))
        base = _page_number(file.stem, index)
        for offset, text in enumerate(parts):
            pages.append(Page(volume=volume, page=base + offset, text=text))
    return pages


def load_chunks(corpus_dir: Path) -> list[Chunk]:
    return [
        chunk
        for page in load_pages(corpus_dir)
        for chunk in chunk_page(page)
    ]


def build_pipeline(
    settings: Settings | None = None,
    *,
    offline: bool = True,
) -> tuple[RAGPipeline, list[Chunk]]:
    settings = settings or load_settings()
    embedder = build_embedder(settings.embedding_backend)

    if settings.store_backend == "qdrant":
        store = QdrantStore(settings.qdrant_url, settings.qdrant_collection, embedder.dim)
        if settings.qdrant_use_existing:
            chunks = store.all_chunks()
            if not chunks:
                raise RuntimeError(
                    f"Коллекция {settings.qdrant_collection} пуста. "
                    "Сначала запусти scripts/index_corpus.py"
                )
        else:
            chunks = load_chunks(settings.corpus_dir)
            store.upsert(
                chunks,
                embedder.embed_documents([chunk.embed_text for chunk in chunks]),
            )
    else:
        chunks = load_chunks(settings.corpus_dir)
        store = InMemoryStore()
        store.upsert(
            chunks,
            embedder.embed_documents([chunk.embed_text for chunk in chunks]),
        )

    if not chunks:
        raise RuntimeError(f"Корпус пуст: {settings.corpus_dir}")

    retriever = HybridRetriever(store, embedder, chunks=chunks)

    llm: LLM
    if offline:
        llm = ExtractiveLLM()
    else:
        llm = OpenAICompatLLM(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout,
        )

    return RAGPipeline(retriever, llm, top_k=settings.top_k), chunks
