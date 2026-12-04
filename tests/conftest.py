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
    RotationConfig,
)


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    """Load the bundled English product and store catalogues once."""
    return Catalog.load()


@pytest.fixture(scope="session")
def fonts() -> FontBook:
    """Load the bundled font palette once."""
    return FontBook.load()


@pytest.fixture
def clean_config() -> ReceiptConfig:
    """A fixed retail layout with document effects disabled."""
    return ReceiptConfig(
        layout=LayoutConfig.retail(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )


@pytest.fixture
def generator(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> ReceiptGenerator:
    """A clean, reproducible generator for rendering tests."""
    return ReceiptGenerator(clean_config, seed=1234, catalog=catalog, fonts=fonts)
