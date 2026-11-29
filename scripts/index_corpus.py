"""Индексация всех томов в Qdrant одним процессом."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.config import load_settings  # noqa: E402
from imperialrag.embeddings import build_embedder  # noqa: E402
from imperialrag.factory import load_chunks  # noqa: E402
from imperialrag.store import QdrantStore  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="data")
    parser.add_argument("--embedder", default="hash")
    parser.add_argument("--collection", default=None)
    parser.add_argument("--qdrant-url", default=None)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    settings = load_settings()
    embedder = build_embedder(args.embedder)
    store = QdrantStore(
        args.qdrant_url or settings.qdrant_url,
        args.collection or settings.qdrant_collection,
        embedder.dim,
    )

    volumes = sorted(
        path
        for path in Path(args.root).iterdir()
        if path.is_dir() and path.name.startswith("zakony_")
    )
    if not volumes:
        raise SystemExit(f"В {args.root} нет каталогов zakony_*")

    total_chunks = 0
    total_chars = 0
    rows = []
    started = time.perf_counter()

    for position, volume in enumerate(volumes, start=1):
        chunks = load_chunks(volume)
        vectors = embedder.embed_documents([chunk.embed_text for chunk in chunks])
        store.upsert(chunks, vectors)
        chars = sum(len(chunk.text) for chunk in chunks)
        total_chunks += len(chunks)
        total_chars += chars
        rows.append({"volume": volume.name, "chunks": len(chunks), "chars": chars})
        print(
            f"[{position}/{len(volumes)}] {volume.name}: "
            f"{len(chunks)} чанков, {chars} знаков"
        )

    elapsed = time.perf_counter() - started
    summary = {
        "volumes": len(volumes),
        "chunks": total_chunks,
        "chars": total_chars,
        "seconds": round(elapsed, 1),
    }
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"summary": summary, "volumes": rows}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
