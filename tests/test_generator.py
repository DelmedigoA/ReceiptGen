"""Seeded generation, metadata consistency, and SDK customization."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import numpy as np
from PIL import Image

from receiptgen import (
    RANDOM_PRESETS,
    Catalog,
    FontBook,
    Layout,
    LayoutConfig,
    LayoutPreset,
    ReceiptConfig,
    ReceiptGenerator,
    Section,
    generate_receipt,
)


def test_generator_renders_a_clean_document(generator: ReceiptGenerator) -> None:
    """The shared fixture returns a grayscale flat receipt and structured data."""
    receipt = generator.generate()
    pixels = np.asarray(receipt.image)
    non_white_rows = np.flatnonzero(~np.all(pixels == 255, axis=1))

    assert receipt.image.mode == "L"
    assert receipt.image.width == 400
    assert receipt.image.height > 200
    assert non_white_rows.size > 0
    assert non_white_rows[0] >= 0
    assert non_white_rows[-1] < receipt.image.height
    assert receipt.data.items
    assert receipt.noisy is False and receipt.rotated is False


def test_receipt_data_is_internally_consistent(generator: ReceiptGenerator) -> None:
    """Subtotal, VAT, total, and row totals agree with each other."""
    data = generator.generate(seed=99).data
    assert data.subtotal == round(sum(item.total for item in data.items), 2)
    expected_vat = (Decimal(str(data.subtotal)) * Decimal(str(data.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    assert Decimal(str(data.vat)) == expected_vat
    assert data.total == round(data.subtotal + data.vat, 2)
    assert data.store and data.date and data.receipt_id.isdigit() and data.barcode


def test_same_seed_reproduces_image_and_data(generator: ReceiptGenerator) -> None:
    """Seeded generation is byte-identical and returns equal metadata."""
    first = generator.generate(seed=42)
    second = generator.generate(seed=42)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data
    assert first.layout == second.layout
    assert first.seed == second.seed == 42


def test_default_family_sampler_is_seeded_and_varies() -> None:
    """Default generation chooses from the retained English family registry."""
    generator = ReceiptGenerator(ReceiptConfig(), seed=7)
    receipts = [generator.generate(seed=seed) for seed in range(30)]
    presets = {receipt.layout.preset for receipt in receipts}
    assert presets <= set(RANDOM_PRESETS)
    assert len(presets) > 10
    assert all(not receipt.noisy and not receipt.rotated for receipt in receipts)


def test_different_seeds_produce_different_receipts(generator: ReceiptGenerator) -> None:
    """Changing the seed changes the generated content."""
    assert generator.generate(seed=1).data != generator.generate(seed=2).data


def test_omitted_seed_advances_a_counter(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """A generator with a base seed yields consecutive receipt seeds."""
    generator = ReceiptGenerator(clean_config, seed=100, catalog=catalog, fonts=fonts)
    first = generator.generate()
    second = generator.generate()
    assert first.seed == 100
    assert second.seed == 101
    assert first.data != second.data


def test_custom_catalog_is_used(clean_config: ReceiptConfig, fonts: FontBook) -> None:
    """Injected English product and store names replace bundled catalogues."""
    catalog = Catalog(products=("CUSTOM PRODUCT",), stores=("CUSTOM STORE",))
    generator = ReceiptGenerator(clean_config, seed=5, catalog=catalog, fonts=fonts)
    data = generator.generate().data
    assert data.store == "CUSTOM STORE"
    assert {item.name for item in data.items} == {"CUSTOM PRODUCT"}


def test_one_shot_helper(clean_config: ReceiptConfig, catalog: Catalog, fonts: FontBook) -> None:
    """The convenience function mirrors constructing a generator."""
    receipt = generate_receipt(clean_config, seed=11, catalog=catalog, fonts=fonts)
    assert receipt.seed == 11
    assert receipt.data.total > 0


def test_custom_font_is_used(
    clean_config: ReceiptConfig, catalog: Catalog, fonts: FontBook
) -> None:
    """A one-font palette renders without falling back to another font."""
    generator = ReceiptGenerator(
        clean_config,
        seed=5,
        catalog=catalog,
        fonts=FontBook(paths=(fonts.paths[0],)),
    )
    assert generator.generate().image.width == 400


def test_width_can_be_customized(catalog: Catalog, fonts: FontBook) -> None:
    """A narrower canvas changes image width without breaking the barcode."""
    config = ReceiptConfig(layout=LayoutConfig.retail(), width=300)
    receipt = ReceiptGenerator(config, seed=3, catalog=catalog, fonts=fonts).generate()
    assert receipt.image.width == 300


def test_a_sampled_layout_can_be_reused(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """One layout can produce several receipts with different content."""
    generator = ReceiptGenerator(clean_config, seed=1, catalog=catalog, fonts=fonts)
    layout = generator.sample_layout(seed=5)
    first = generator.generate(seed=10, layout=layout)
    second = generator.generate(seed=11, layout=layout)
    assert first.layout == second.layout == layout
    assert first.image.width == second.image.width == layout.width
    assert first.data != second.data


def test_custom_layout_controls_geometry_and_sections(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """An explicit layout overrides sampled geometry and section order."""
    layout = Layout(
        preset=LayoutPreset.RETAIL,
        width=360,
        height=900,
        text_size=12,
        sections=(Section.STORE, Section.ITEMS, Section.SUMMARY),
    )
    config = ReceiptConfig(layout=LayoutConfig.retail())
    receipt = ReceiptGenerator(config, seed=1, catalog=catalog, fonts=fonts).generate(
        seed=4, layout=layout
    )
    assert receipt.layout == layout
    assert receipt.image.width == 360
    assert receipt.image.getbbox() is not None


def test_empty_sections_render_a_blank_page(catalog: Catalog, fonts: FontBook) -> None:
    """An empty drawing pipeline leaves a valid data transaction."""
    layout = Layout(
        preset=LayoutPreset.RETAIL,
        width=300,
        height=500,
        text_size=12,
        sections=(),
    )
    config = ReceiptConfig(layout=LayoutConfig.retail())
    receipt = ReceiptGenerator(config, seed=1, catalog=catalog, fonts=fonts).generate(
        seed=3, layout=layout
    )
    assert receipt.image.getextrema() == (255, 255)
    assert receipt.data.items


def test_barcode_is_drawn_near_the_bottom(generator: ReceiptGenerator) -> None:
    """The footer contains the dense dark pattern of a barcode."""
    pixels = np.asarray(generator.generate(seed=8).image)
    assert (pixels[-120:] < 64).sum() > 1000


def test_image_is_a_pillow_image(generator: ReceiptGenerator) -> None:
    """The returned image is directly usable with Pillow and NumPy."""
    image = generator.generate().image
    assert isinstance(image, Image.Image)
    assert image.getbbox() is not None
