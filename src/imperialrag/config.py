from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    corpus_dir: Path = PROJECT_ROOT / "data" / "samples" / "1689_crimean.txt"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen2.5:3b-instruct-q4_K_M"
    llm_api_key: str = ""
    llm_timeout: float = 120.0
    embedding_backend: str = "hash"
    store_backend: str = "memory"
    qdrant_use_existing: bool = False
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "imperial_law"
    top_k: int = 5


def load_settings() -> Settings:
    env = os.environ
    return Settings(
        corpus_dir=Path(
            env.get("CORPUS_DIR", PROJECT_ROOT / "data" / "samples" / "1689_crimean.txt")
        ),
        llm_base_url=env.get("LLM_BASE_URL", Settings.llm_base_url),
        llm_model=env.get("LLM_MODEL", Settings.llm_model),
        llm_api_key=env.get("LLM_API_KEY", Settings.llm_api_key),
        embedding_backend=env.get("EMBEDDING_BACKEND", Settings.embedding_backend),
        store_backend=env.get("STORE_BACKEND", Settings.store_backend),
        qdrant_use_existing=env.get("QDRANT_USE_EXISTING", "0") == "1",
        qdrant_url=env.get("QDRANT_URL", Settings.qdrant_url),
        qdrant_collection=env.get("QDRANT_COLLECTION", Settings.qdrant_collection),
        top_k=int(env.get("TOP_K", Settings.top_k)),
    )
