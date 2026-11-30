"""Shared fixtures for the receiptgen test suite."""

from __future__ import annotations

import pytest

from receiptgen import (
    Catalog,
    FontBook,
    LayoutConfig,
    NoiseConfig,
    ReceiptConfig,
    ReceiptGenerator,
)


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    """Load the bundled Hebrew product and store catalogues once."""
    return Catalog.load()


@pytest.fixture(scope="session")
def fonts() -> FontBook:
    """Load the bundled font palette once."""
    return FontBook.load()


@pytest.fixture
def clean_config() -> ReceiptConfig:
    """A fixed classic layout that skips the expensive noise pass."""
    return ReceiptConfig(
        layout=LayoutConfig.classic(),
        noise=NoiseConfig(enabled=False),
    )


@pytest.fixture
def generator(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> ReceiptGenerator:
    """A clean, reproducible generator for rendering tests."""
    return ReceiptGenerator(clean_config, seed=1234, catalog=catalog, fonts=fonts)
