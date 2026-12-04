"""Catalogue loading, sampling, and font selection."""

from __future__ import annotations

import random

import pytest

from receiptgen import Catalog, FontBook
from receiptgen.data.resources import products_path, stores_path


def test_load_reads_usable_catalogues(catalog: Catalog) -> None:
    """Bundled products are non-empty, short enough, and de-duplicated."""
    assert catalog.products
    assert catalog.stores
    assert all(product and len(product) < 20 for product in catalog.products)
    assert all(store for store in catalog.stores)
    assert len(catalog.products) == len(set(catalog.products))
    assert len(catalog.stores) == len(set(catalog.stores))


@pytest.mark.parametrize(
    ("resource", "product_limit"),
    [
        ("english", 20),
        ("english/fast_food", 26),
        ("english/restaurant", 28),
    ],
)
def test_enriched_catalog_appends_usable_names(resource: str, product_limit: int) -> None:
    """Each opt-in catalogue keeps the historical order and accepts every addition."""
    original = Catalog.load(resource, max_product_name_length=product_limit)
    enriched = Catalog.load(resource, max_product_name_length=product_limit, enriched=True)
    products = products_path(resource).with_name("additional.txt").read_text(encoding="utf-8")
    stores = stores_path(resource).with_name("additional.txt").read_text(encoding="utf-8")

    usable_additions = tuple(
        name.strip()
        for name in products.splitlines()
        if name.strip()
        and len(name.strip()) < product_limit
        and name.strip() not in original.products
    )
    usable_store_additions = tuple(
        name.strip()
        for name in stores.splitlines()
        if name.strip() and name.strip() not in original.stores
    )
    assert enriched.products == (*original.products, *usable_additions)
    assert enriched.stores == (*original.stores, *usable_store_additions)


def test_empty_catalogues_are_rejected() -> None:
    """A catalogue without products or stores cannot be sampled."""
    with pytest.raises(ValueError, match="product"):
        Catalog(products=(), stores=("store",))
    with pytest.raises(ValueError, match="store"):
        Catalog(products=("product",), stores=())


def test_samples_requested_number_of_products(catalog: Catalog) -> None:
    """Sampling returns the requested count, allowing repeats in small pools."""
    rng = random.Random(7)

    names = catalog.sample_products(rng, 5)

    assert len(names) == 5
    assert all(name in catalog.products for name in names)
    assert catalog.sample_products(rng, 0) == []
    with pytest.raises(ValueError, match="negative"):
        catalog.sample_products(rng, -1)


def test_sampling_is_seeded(catalog: Catalog) -> None:
    """The same seed produces the same product order."""
    first = catalog.sample_products(random.Random(3), 8)
    second = catalog.sample_products(random.Random(3), 8)

    assert first == second


def test_random_store_comes_from_the_catalogue(catalog: Catalog) -> None:
    """Store selection never invents a value."""
    assert catalog.random_store(random.Random(1)) in catalog.stores


def test_missing_resource_fails_clearly() -> None:
    """An absent catalogue resource reports the unsupported resource path."""
    with pytest.raises(FileNotFoundError, match="resource directory not found"):
        Catalog.load("missing")


def test_font_book_loads_and_selects(fonts: FontBook) -> None:
    """Bundled fonts are TrueType files and selection is seeded."""
    assert fonts.paths
    assert all(path.suffix == ".ttf" for path in fonts.paths)
    assert fonts.choose(random.Random(2)) == fonts.choose(random.Random(2))
    assert fonts.barcode_font.name == "cour.ttf"


def test_font_book_requires_a_font() -> None:
    """An empty font palette cannot render anything."""
    with pytest.raises(ValueError, match="font"):
        FontBook(paths=())
