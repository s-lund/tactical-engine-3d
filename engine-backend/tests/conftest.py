"""Pytest collection auto-markers and parallel worker data isolation.

Registers and applies one domain suite marker, execution-layer marker(s),
and additive verification-tier marker(s) to every collected backend test
without modifying pyproject.toml or relocating any existing/frozen test files.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys

import pytest

_TESTS_DIR = str(Path(__file__).resolve().parent)
if _TESTS_DIR not in sys.path:
    sys.path.insert(0, _TESTS_DIR)

from suite_registry import MARKER_SPECS, classify_test_file, item_layers, item_tiers


def pytest_configure(config) -> None:
    for spec in MARKER_SPECS:
        config.addinivalue_line("markers", spec)
    worker = os.environ.get("PYTEST_XDIST_WORKER")
    data_dir = os.environ.get("ENGINE_DATA_DIR")
    if worker and data_dir:
        isolated = Path(data_dir) / worker
        isolated.mkdir(parents=True, exist_ok=True)
        os.environ["ENGINE_DATA_DIR"] = str(isolated)


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items) -> None:
    for item in items:
        path = Path(str(item.path))
        domain = classify_test_file(path)
        item.add_marker(getattr(pytest.mark, domain))

        originalname = getattr(item, "originalname", item.name)
        cls = getattr(item, "cls", None)
        qualname = f"{cls.__name__}.{originalname}" if cls is not None else originalname
        fixtures = getattr(item, "fixturenames", ())
        layers = item_layers(path, qualname, fixtures)
        for layer in layers:
            item.add_marker(getattr(pytest.mark, layer))
        for tier in item_tiers(path, layers):
            item.add_marker(getattr(pytest.mark, tier))
