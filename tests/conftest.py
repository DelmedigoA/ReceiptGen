"""Shared fixtures.

Tests use a narrow 320 px receipt by default: fast to render, but still wide
enough to exercise wrapping, columns, and the barcode.
"""

from __future__ import annotations

import pytest

from receiptgen import ReceiptConfig, ReceiptGenerator


@pytest.fixture(scope="session")
def config() -> ReceiptConfig:
    return ReceiptConfig(width=320, min_items=3, max_items=5)


@pytest.fixture(scope="session")
def generator(config: ReceiptConfig) -> ReceiptGenerator:
    return ReceiptGenerator(config, seed=20240101)
