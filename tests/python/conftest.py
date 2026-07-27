from __future__ import annotations

import pytest

from chronicle_guard.benchmark import build_benchmark


@pytest.fixture(scope="session")
def sequences():
    return build_benchmark(60, seed=20260727, fixture=True)
