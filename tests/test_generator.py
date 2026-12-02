"""End-to-end generation, metadata consistency, and customization."""

from __future__ import annotations

import random

import numpy as np
import pytest
from PIL import Image

from receiptgen import (
    LEGACY_SECTIONS,
    Catalog,
    FontBook,
    Layout,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
    generate_receipt,
)
from receiptgen.receipt import Receipt


def test_generator_renders_a_cropped_receipt(generator: ReceiptGenerator) -> None:
    """The default clean receipt has the original width and no white borders."""
    receipt = generator.generate()

    pixels = np.asarray(receipt.image)
    non_white_rows = np.flatnonzero(~np.all(pixels == 255, axis=1))
    assert receipt.image.mode == "L"
    assert receipt.image.width == 448
    assert receipt.image.height > 200
    assert non_white_rows[0] == 0
    assert non_white_rows[-1] == receipt.image.height - 1
    assert 1 <= len(receipt.data.items) <= 8


def test_receipt_data_is_internally_consistent(generator: ReceiptGenerator) -> None:
    """Subtotal, VAT, total, and row totals agree with each other."""
    data = generator.generate(seed=99).data

    assert data.subtotal == round(sum(item.total for item in data.items), 2)
    assert data.vat == round(data.subtotal * data.vat_rate, 2)
    assert data.total == round(data.subtotal + data.vat, 2)
    assert data.store
    assert data.date
    assert data.receipt_id.isdigit()
    assert data.barcode


def test_legacy_seed_keeps_the_historical_draw_order(generator: ReceiptGenerator) -> None:
    """A pinned seed guards the original content and image geometry."""
    receipt = generator.generate(seed=42)

    assert receipt.image.size == (448, 931)
    assert receipt.data.store == "מרקט הבית"
    assert receipt.data.date == "7/9/2023"
    assert receipt.data.receipt_id == "40495"
    assert receipt.data.items[0].name == "ברוקולי יחידה"
    assert receipt.data.items[-1].total == 1.38
    assert receipt.data.total == 40.18
    assert receipt.data.time is None
    assert receipt.data.payment_method is None


def test_same_seed_reproduces_image_and_data(generator: ReceiptGenerator) -> None:
    """Seeded generation is byte-identical and returns equal metadata."""
    first = generator.generate(seed=42)
    second = generator.generate(seed=42)

    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data
    assert first.layout == second.layout
    assert first.seed == second.seed == 42


def test_seeded_random_layout_is_reproducible(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Randomized defaults are still deterministic for a fixed seed."""
    config = ReceiptConfig(noise=NoiseConfig(enabled=False))
    first = ReceiptGenerator(config, seed=7, catalog=catalog, fonts=fonts).generate(seed=3)
    second = ReceiptGenerator(config, seed=7, catalog=catalog, fonts=fonts).generate(seed=3)

    assert first.image.tobytes() == second.image.tobytes()
    assert first.layout == second.layout
    assert first.data == second.data


def test_different_seeds_produce_different_receipts(generator: ReceiptGenerator) -> None:
    """Changing the seed changes the generated content."""
    assert generator.generate(seed=1).data != generator.generate(seed=2).data


def test_omitted_seed_advances_a_counter(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """A generator with a base seed yields consecutive seeds."""
    generator = ReceiptGenerator(clean_config, seed=100, catalog=catalog, fonts=fonts)

    first = generator.generate()
    second = generator.generate()

    assert first.seed == 100
    assert second.seed == 101
    assert first.data != second.data


def test_custom_catalog_is_used(
    clean_config: ReceiptConfig,
    fonts: FontBook,
) -> None:
    """Injected product and store names replace the bundled catalogues."""
    catalog = Catalog(products=("מוצר מותאם",), stores=("חנות מותאמת",))
    generator = ReceiptGenerator(clean_config, seed=5, catalog=catalog, fonts=fonts)

    data = generator.generate().data

    assert data.store == "חנות מותאמת"
    assert {item.name for item in data.items} == {"מוצר מותאם"}


def test_one_shot_helper(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """The convenience function mirrors constructing a generator."""
    receipt = generate_receipt(clean_config, seed=11, catalog=catalog, fonts=fonts)

    assert receipt.seed == 11
    assert receipt.data.total > 0


def test_custom_font_is_used(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """A one-font palette renders without falling back to another font."""
    generator = ReceiptGenerator(
        clean_config,
        seed=5,
        catalog=catalog,
        fonts=FontBook(paths=(fonts.paths[0],)),
    )

    assert generator.generate().image.width == 448


def test_width_can_be_customized(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """A narrower canvas changes image width without breaking the barcode."""
    config = ReceiptConfig(
        width=300,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config, seed=3, catalog=catalog, fonts=fonts).generate()

    assert receipt.image.width == 300


def test_default_layouts_vary_between_realistic_templates(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Default generation mixes presets and page sizes."""
    generator = ReceiptGenerator(
        ReceiptConfig(noise=NoiseConfig(enabled=False)),
        seed=0,
        catalog=catalog,
        fonts=fonts,
    )

    receipts = [generator.generate(seed=seed) for seed in range(12)]

    assert {receipt.layout.preset for receipt in receipts} == {
        LayoutPreset.LEGACY,
        LayoutPreset.CLASSIC,
    }
    assert all(not receipt.photo for receipt in receipts)
    assert len({receipt.image.width for receipt in receipts}) > 1
    assert all(350 <= receipt.layout.width <= 448 for receipt in receipts)


def test_a_sampled_layout_can_be_reused(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """One layout can produce several invoices with different content."""
    generator = ReceiptGenerator(clean_config, seed=1, catalog=catalog, fonts=fonts)
    layout = generator.sample_layout(seed=5)

    first = generator.generate(seed=10, layout=layout)
    second = generator.generate(seed=11, layout=layout)

    assert first.layout == second.layout == layout
    assert first.image.width == second.image.width == layout.width
    assert first.data != second.data


def test_copied_config_cannot_enable_camera_for_classic() -> None:
    """The generator checks the camera setting even if model copying skipped validation."""
    config = ReceiptConfig(layout=LayoutConfig.classic()).model_copy(
        update={"photo": PhotoConfig()}
    )
    with pytest.raises(ValueError, match="camera pass is only available for the fast-food"):
        ReceiptGenerator(config).generate(seed=5)


def test_camera_rejects_an_explicit_non_fast_food_layout() -> None:
    """An explicit layout must be eligible for an explicitly enabled camera pass."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food(), photo=PhotoConfig())
    layout = LayoutConfig.classic().sample(random.Random(5))
    with pytest.raises(ValueError, match="camera pass is only available for the fast-food"):
        ReceiptGenerator(config).generate(seed=5, layout=layout)


def test_custom_layout_controls_geometry_and_sections(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """An explicit layout overrides sampled geometry and section order."""
    layout = Layout(
        preset=LayoutPreset.LEGACY,
        width=360,
        height=900,
        text_size=12,
        sections=LEGACY_SECTIONS,
    )
    generator = ReceiptGenerator(clean_config, seed=1, catalog=catalog, fonts=fonts)

    receipt = generator.generate(seed=4, layout=layout)

    assert receipt.layout == layout
    assert receipt.image.width == 360
    assert receipt.image.getbbox() is not None


def test_legacy_items_mix_weighed_and_unit_rows(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """The legacy template produces both realistic pricing styles."""
    config = ReceiptConfig(
        layout=LayoutConfig.legacy(),
        noise=NoiseConfig(enabled=False),
    )
    generator = ReceiptGenerator(config, seed=0, catalog=catalog, fonts=fonts)

    items = [item for seed in range(10) for item in generator.generate(seed=seed).data.items]

    assert any(item.weighed for item in items)
    assert any(not item.weighed for item in items)
    assert all(item.total >= 0 for item in items)
    assert all(item.total == round(item.quantity * item.unit_price, 2) for item in items)


def test_section_order_can_be_customized(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Renderer order follows the layout without affecting totals."""
    sections = tuple(reversed(LEGACY_SECTIONS))
    layout = Layout(
        preset=LayoutPreset.LEGACY,
        width=380,
        height=900,
        text_size=12,
        sections=sections,
    )
    generator = ReceiptGenerator(clean_config, seed=1, catalog=catalog, fonts=fonts)

    receipt = generator.generate(seed=9, layout=layout)

    assert receipt.layout.sections == sections
    assert receipt.data.total == round(receipt.data.subtotal + receipt.data.vat, 2)
    assert receipt.image.getbbox() is not None


def test_empty_sections_render_a_blank_page(
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """An empty pipeline is valid and leaves data untouched."""
    layout = Layout(
        preset=LayoutPreset.CLASSIC,
        width=300,
        height=500,
        text_size=12,
        sections=(),
    )
    generator = ReceiptGenerator(clean_config, seed=1, catalog=catalog, fonts=fonts)

    receipt = generator.generate(seed=3, layout=layout)

    assert receipt.image.getextrema() == (255, 255)
    assert receipt.data.items


def test_noise_is_enabled_by_default(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Default configuration applies noise and reports it."""
    generator = ReceiptGenerator(ReceiptConfig(), seed=7, catalog=catalog, fonts=fonts)

    receipt = generator.generate()

    assert receipt.noisy is True
    assert receipt.image.mode in {"RGB", "RGBA"}


def test_barcode_is_drawn_near_the_bottom(generator: ReceiptGenerator) -> None:
    """The footer contains the dense dark pattern of a barcode."""
    pixels = np.asarray(generator.generate(seed=8).image)

    assert (pixels[-120:] < 64).sum() > 1000


def test_render_is_idempotent(catalog: Catalog, fonts: FontBook) -> None:
    """Calling render twice returns the first data without drawing again."""
    config = ReceiptConfig(
        layout=LayoutConfig.classic(),
        noise=NoiseConfig(enabled=False),
    )
    rng = random.Random(11)
    layout = config.sample_layout(rng)
    receipt = Receipt(
        config,
        catalog,
        rng,
        layout=layout,
        font_path=fonts.paths[0],
        barcode_font_path=fonts.barcode_font,
    )

    first = receipt.render()
    image_after_first = receipt.image.tobytes()
    second = receipt.render()

    assert first is second
    assert receipt.image.tobytes() == image_after_first


def test_image_is_a_pillow_image(generator: ReceiptGenerator) -> None:
    """The returned image is directly usable with Pillow and NumPy."""
    image = generator.generate().image

    assert isinstance(image, Image.Image)
    assert image.getbbox() is not None
