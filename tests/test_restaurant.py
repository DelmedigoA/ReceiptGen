"""Tests for the opt-in table-service check."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from PIL import Image, ImageOps

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import RANDOM_PRESETS, RESTAURANT_SECTIONS, LayoutConfig, LayoutPreset


def test_restaurant_photo_preserves_the_full_order() -> None:
    """The camera pass is opt-in and preserves data and geometry."""
    layout = LayoutConfig.restaurant()
    photographed = ReceiptGenerator(ReceiptConfig(layout=layout, photo=PhotoConfig())).generate(
        seed=6
    )
    repeated = ReceiptGenerator(ReceiptConfig(layout=layout, photo=PhotoConfig())).generate(seed=6)
    flat = ReceiptGenerator(
        ReceiptConfig(
            layout=layout,
            photo=PhotoConfig(enabled=False),
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
        )
    ).generate(seed=6)
    default = ReceiptGenerator(ReceiptConfig(layout=layout)).generate(seed=6)

    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert flat.layout.sections == RESTAURANT_SECTIONS
    assert photographed.data == flat.data
    assert photographed.layout == flat.layout
    assert photographed.image.tobytes() == repeated.image.tobytes()
    assert photographed.photo and not photographed.noisy and not photographed.rotated
    assert not flat.photo
    assert not default.photo and default.noisy and default.rotated


@pytest.mark.parametrize("item_count", [2, 6, 35])
def test_restaurant_grows_and_reconciles(item_count: int) -> None:
    """Short and long orders keep their margins and exact monetary arithmetic."""
    config = ReceiptConfig(
        layout=LayoutConfig.restaurant(),
        min_items=item_count,
        max_items=item_count,
        photo=PhotoConfig(enabled=False),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config).generate(seed=6)
    data = receipt.data
    assert len(data.items) == item_count
    assert data.payment_method is None and data.restaurant is not None
    to_cents = Decimal("0.01")
    subtotal = sum(Decimal(str(item.total)) for item in data.items)
    tax = (subtotal * Decimal(str(data.vat_rate))).quantize(to_cents, rounding=ROUND_HALF_UP)
    assert (subtotal, tax, subtotal + tax) == tuple(
        Decimal(str(value)) for value in (data.subtotal, data.vat, data.total)
    )
    assert [suggestion.rate for suggestion in data.restaurant.suggested_gratuity] == [18, 20, 22]
    for suggestion in data.restaurant.suggested_gratuity:
        tip = (subtotal * suggestion.rate / 100).quantize(to_cents, rounding=ROUND_HALF_UP)
        assert Decimal(str(suggestion.tip)) == tip
        assert Decimal(str(suggestion.total)) == subtotal + tax + tip
    assert isinstance(receipt.image, Image.Image)
    bounding_box = ImageOps.invert(receipt.image).getbbox()
    assert bounding_box is not None
    left, top, right, bottom = bounding_box
    assert left >= round(receipt.layout.width * 0.04) and right < receipt.layout.width * 0.97
    assert top >= receipt.layout.width * 0.12
    assert receipt.image.height - bottom >= receipt.layout.width * 0.20
    if item_count == 35:
        assert receipt.image.height > receipt.layout.height


def test_restaurant_cli_writes_metadata(tmp_path: Path) -> None:
    """The normal CLI accepts the preset and writes restaurant detail fields."""
    output = tmp_path / "check.png"
    assert (
        main(
            [
                "--layout",
                "restaurant",
                "--seed",
                "6",
                "--items",
                "3",
                "--no-photo",
                "--no-noise",
                "--no-rotation",
                "--json",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    data = json.loads(output.with_suffix(".json").read_text())
    assert data["layout"]["preset"] == "restaurant"
    assert data["restaurant"]["table"] == "14"
    assert data["restaurant"]["suggested_gratuity"][0]["rate"] == 18
    assert len(data["items"]) == 3
