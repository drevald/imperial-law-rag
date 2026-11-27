from __future__ import annotations

import pytest

from imperialrag.factory import build_pipeline


@pytest.fixture(scope="session")
def built():
    return build_pipeline(offline=True)


@pytest.fixture(scope="session")
def pipeline(built):
    return built[0]


@pytest.fixture(scope="session")
def chunks(built):
    return built[1]
