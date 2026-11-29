"""Shared fixtures."""

import os
from collections.abc import Iterator

import pytest
import structlog


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Isolate tests from DATAOPS_* variables in the developer's shell; reset logging."""
    for name in list(os.environ):
        if name.startswith("DATAOPS_"):
            monkeypatch.delenv(name)
    yield
    structlog.reset_defaults()
