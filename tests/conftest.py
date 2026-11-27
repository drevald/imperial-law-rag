from __future__ import annotations

import os

import pytest

from imperialrag.factory import build_pipeline


@pytest.fixture(scope="session")
def built():
    # Тесты должны работать на sample, даже если в оболочке выставлен CORPUS_DIR.
    previous = os.environ.pop("CORPUS_DIR", None)
    try:
        return build_pipeline(offline=True)
    finally:
        if previous is not None:
            os.environ["CORPUS_DIR"] = previous


@pytest.fixture(scope="session")
def pipeline(built):
    return built[0]


@pytest.fixture(scope="session")
def chunks(built):
    return built[1]
