"""Catalogue loading, cleaning, and seeded sampling."""

from __future__ import annotations

import random

import pytest

from receiptgen.assets import Catalog, FontBook


def test_catalog_loads_clean_products_and_stores() -> None:
    catalog = Catalog.load()
    assert len(catalog.products) > 50
    assert len(catalog.stores) > 10

    for name in catalog.products:
        assert name == name.strip()
        assert "  " not in name
        assert len(name) <= 20
        assert "[" not in name and "]" not in name and "`" not in name
    assert len(set(catalog.products)) == len(catalog.products)
    assert len(set(catalog.stores)) == len(catalog.stores)


def test_long_product_names_are_dropped() -> None:
    catalog = Catalog.load(max_product_name_length=12)
    assert catalog.products
    assert all(len(name) <= 12 for name in catalog.products)


def test_sampling_is_without_replacement() -> None:
    catalog = Catalog.load()
    rng = random.Random(1)
    names = catalog.sample_products(rng, 5)
    assert len(names) == 5
    assert len(set(names)) == 5
    assert all(name in catalog.products for name in names)


def test_sampling_beyond_catalog_size_repeats() -> None:
    catalog = Catalog(products=("a", "b"), stores=("s",))
    names = catalog.sample_products(random.Random(0), 5)
    assert len(names) == 5
    assert set(names) == {"a", "b"}


def test_sampling_zero_and_negative() -> None:
    catalog = Catalog(products=("a",), stores=("s",))
    assert catalog.sample_products(random.Random(0), 0) == []
    with pytest.raises(ValueError, match="negative"):
        catalog.sample_products(random.Random(0), -1)


def test_empty_catalog_is_rejected(tmp_path, monkeypatch) -> None:
    # An empty product file should fail loudly rather than render a blank receipt.
    import receiptgen.assets as assets

    products = tmp_path / "names.txt"
    products.write_text("\n\n", encoding="utf-8")
    monkeypatch.setattr(assets, "products_path", lambda language: products)
    monkeypatch.setattr(
        assets, "stores_path", lambda language: _write(tmp_path / "stores.txt", "shop")
    )
    with pytest.raises(ValueError, match="no usable product"):
        Catalog.load()


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_font_book_contains_truetype_files() -> None:
    fonts = FontBook.load()
    assert len(fonts.paths) >= 3
    for path in fonts.paths:
        assert path.is_file()
        assert path.suffix == ".ttf"
    assert fonts.choose(random.Random(3)) in fonts.paths


def test_unknown_language_is_reported() -> None:
    with pytest.raises(FileNotFoundError, match="no resources for language"):
        Catalog.load("klingon")
