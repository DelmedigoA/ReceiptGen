"""English/US thermal template: geometry, content, and photo defaults."""

from __future__ import annotations

import random
import re

import numpy as np

from receiptgen import (
    THERMAL_SECTIONS,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)


def _thermal_config(**overrides: object) -> ReceiptConfig:
    """Return a deterministic English thermal configuration."""
    values: dict[str, object] = {
        "layout": LayoutConfig.thermal(),
        "language": "english",
        "faker_locale": "en_US",
        "direction": "ltr",
        "max_product_name_length": 26,
        "min_items": 4,
        "max_items": 12,
        "vat_rate": 0.0825,
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        "photo": PhotoConfig(enabled=False),
    }
    values.update(overrides)
    return ReceiptConfig(**values)


def test_thermal_layout_uses_us_geometry_and_sections() -> None:
    """The thermal preset samples a narrow page and the US section order."""
    layouts = [LayoutConfig.thermal().sample(random.Random(seed)) for seed in range(8)]

    assert all(layout.preset is LayoutPreset.THERMAL for layout in layouts)
    assert all(360 <= layout.width <= 420 for layout in layouts)
    assert all(750 <= layout.height <= 1100 for layout in layouts)
    assert all(11 <= layout.text_size <= 15 for layout in layouts)
    assert all(layout.sections == THERMAL_SECTIONS for layout in layouts)


def test_thermal_content_is_english_and_uses_us_tax() -> None:
    """Thermal receipts use US dates, phones, tender labels, and 8.25% tax."""
    data = ReceiptGenerator(_thermal_config(), seed=0).generate().data

    assert data.store.isascii()
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", data.date)
    assert re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", data.phone)
    assert data.payment_method in {"CASH", "VISA", "MASTERCARD", "AMEX", "DEBIT"}
    assert 4 <= len(data.items) <= 12
    assert data.subtotal == round(sum(item.total for item in data.items), 2)
    assert data.vat == round(data.subtotal * 0.0825, 2)
    assert data.total == round(data.subtotal + data.vat, 2)


def test_thermal_items_include_grocery_pricing_styles() -> None:
    """Thermal receipts mix weighed produce with multi-unit packaged goods."""
    generator = ReceiptGenerator(_thermal_config(), seed=3)
    items = [item for seed in range(20) for item in generator.generate(seed=seed).data.items]

    assert any(item.weighed for item in items)
    assert any(not item.weighed and item.quantity > 1 for item in items)
    assert all(item.total == round(item.quantity * item.unit_price, 2) for item in items)


def test_thermal_defaults_to_flat_with_noise_and_rotation() -> None:
    """The thermal template stays flat unless the camera pass is requested."""
    config = ReceiptConfig(layout=LayoutConfig.thermal())

    receipt = ReceiptGenerator(config, seed=1).generate()

    assert receipt.photo is False
    assert receipt.noisy is True
    assert receipt.rotated is True


def test_thermal_photo_pass_is_opt_in() -> None:
    """Explicitly enabling the camera pass uses the bundled tabletop."""
    config = _thermal_config(photo=PhotoConfig())

    receipt = ReceiptGenerator(config, seed=1).generate()

    assert receipt.photo is True
    assert receipt.noisy is False
    assert receipt.rotated is False
    assert receipt.image.mode == "RGB"
    assert receipt.image.width > receipt.layout.width


def test_thermal_photo_pass_can_be_disabled() -> None:
    """Explicitly disabling the camera pass keeps a flat grayscale receipt."""
    receipt = ReceiptGenerator(_thermal_config(photo=PhotoConfig(enabled=False)), seed=1).generate()

    assert receipt.photo is False
    assert receipt.image.mode == "L"


def test_thermal_flat_receipt_keeps_white_paper_margins() -> None:
    """The flat thermal page has blank rows above and below the print."""
    receipt = ReceiptGenerator(_thermal_config(), seed=2).generate()
    pixels = np.asarray(receipt.image)

    assert np.all(pixels[0] == 255)
    assert np.all(pixels[-1] == 255)
    assert (pixels < 128).any()
