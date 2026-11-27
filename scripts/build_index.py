"""Ингест корпуса: статистика и, опционально, загрузка в Qdrant."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.config import load_settings  # noqa: E402
from imperialrag.embeddings import build_embedder  # noqa: E402
from imperialrag.factory import load_chunks, load_pages  # noqa: E402
from imperialrag.store import QdrantStore  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default=None)
    parser.add_argument("--qdrant", action="store_true")
    parser.add_argument("--embedder", default=None)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    settings = load_settings()
    corpus = Path(args.corpus) if args.corpus else settings.corpus_dir

    pages = load_pages(corpus)
    chunks = load_chunks(corpus)
    stats = {
        "corpus": str(corpus),
        "pages": len(pages),
        "chunks": len(chunks),
        "chars": sum(len(chunk.text) for chunk in chunks),
        "articles": sorted({chunk.article for chunk in chunks if chunk.article}),
    }
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    if args.qdrant:
        embedder = build_embedder(args.embedder or settings.embedding_backend)
        vectors = embedder.embed_documents([chunk.embed_text for chunk in chunks])
        store = QdrantStore(
            settings.qdrant_url, settings.qdrant_collection, embedder.dim
        )
        store.upsert(chunks, vectors)
        print(f"Загружено в Qdrant: {len(chunks)} чанков")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
