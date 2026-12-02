"""Tests for the paid English and Hebrew restaurant-check layouts."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from receiptgen import FontBook, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, RotationConfig, SemanticConfig
from receiptgen.layout import RANDOM_PRESETS, LayoutConfig, LayoutPreset


def test_english_paid_check_reconciles_and_replays() -> None:
    """The approved six-item English sample has an exact, repeatable settlement."""
    layout = LayoutConfig.restaurant_check()
    config = ReceiptConfig(
        layout=layout,
        min_items=6,
        max_items=6,
        rotation=RotationConfig(enabled=False),
    )
    generator = ReceiptGenerator(config)
    receipt = generator.generate(seed=104)
    again = generator.generate(seed=104)
    data = receipt.data

    assert config.language == "english" and config.direction == "ltr"
    assert config.noise.enabled is False
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert len(data.items) == 6
    assert data.store == "Cinder Fig Kitchen"
    assert Decimal(str(data.subtotal)) == Decimal("96.50")
    assert Decimal(str(data.vat)) == Decimal("8.56")
    assert Decimal(str(data.total)) == Decimal("105.06")
    assert data.restaurant is None
    assert data.paid_restaurant is not None
    assert data.paid_restaurant.tip_rate == 20
    assert Decimal(str(data.paid_restaurant.tip)) == Decimal("19.30")
    assert Decimal(str(data.paid_restaurant.final_total)) == Decimal("124.36")
    assert data.payment_method == "VISA"
    assert "paid_restaurant" in data.as_dict()
    assert "restaurant" not in data.as_dict()
    assert receipt.image.tobytes() == again.image.tobytes()
    assert not receipt.noisy and not receipt.photo


def test_hebrew_paid_check_has_rtl_localized_content() -> None:
    """The Hebrew variant uses translated menu data and right-to-left settings."""
    config = ReceiptConfig(
        layout=LayoutConfig.restaurant_check_hebrew(),
        min_items=3,
        max_items=3,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config).generate(seed=27)
    data = receipt.data

    assert config.language == "hebrew" and config.direction == "rtl"
    assert data.store == "מטבח תאנת הגחלת"
    assert all(any("\u0590" <= char <= "\u05ff" for char in item.name) for item in data.items)
    assert data.paid_restaurant is not None
    assert data.paid_restaurant.card_brand == "VISA"
    assert receipt.image.width == receipt.layout.width
    assert not receipt.noisy and not receipt.photo


def test_paid_check_rejects_inconsistent_amounts() -> None:
    """Metadata cannot claim a tip or card total that conflicts with the sale."""
    receipt = ReceiptGenerator(
        ReceiptConfig(
            layout=LayoutConfig.restaurant_check(),
            min_items=2,
            max_items=2,
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
        )
    ).generate(seed=18)
    payload = receipt.data.model_dump()
    payload["paid_restaurant"]["tip"] += 0.01

    with pytest.raises(ValidationError, match="tip must match"):
        type(receipt.data).model_validate(payload)


def test_paid_check_is_not_supported_by_semantic_mode() -> None:
    """The paid layout cannot silently inherit the unpaid semantic transaction."""
    with pytest.raises(ValidationError, match="semantic mode"):
        ReceiptConfig(
            layout=LayoutConfig.restaurant_check(),
            semantic=SemanticConfig(enabled=True),
        )


def test_unpaid_restaurant_json_keeps_its_existing_shape() -> None:
    """The new paid fields remain absent from the old unpaid check schema."""
    receipt = ReceiptGenerator(
        ReceiptConfig(
            layout=LayoutConfig.restaurant(),
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
        )
    ).generate(seed=6)

    assert receipt.data.restaurant is not None
    assert "restaurant" in receipt.data.as_dict()
    assert "paid_restaurant" not in receipt.data.as_dict()


def test_paid_check_keeps_its_section_order_fixed() -> None:
    """The dedicated renderer rejects options it cannot visually honor."""
    with pytest.raises(ValidationError, match="section order is fixed"):
        ReceiptConfig(
            layout=LayoutConfig.restaurant_check().model_copy(update={"shuffle_probability": 0.2})
        )


def test_font_override_does_not_change_paid_transaction_data() -> None:
    """A custom typeface uses its own seed stream and leaves receipt values fixed."""
    config = ReceiptConfig(
        layout=LayoutConfig.restaurant_check(),
        min_items=6,
        max_items=6,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    original = ReceiptGenerator(config).generate(seed=104)
    override = ReceiptGenerator(config, fonts=FontBook.load("english")).generate(seed=104)

    assert override.data == original.data
    assert override.image.tobytes() != original.image.tobytes()


def test_paid_check_cli_defaults_to_clean_and_writes_metadata(tmp_path: Path) -> None:
    """The CLI produces the requested flat, noise-free mockup by default."""
    output = tmp_path / "paid-check.png"
    assert (
        main(
            [
                "--layout",
                "restaurant-check",
                "--seed",
                "104",
                "--items",
                "6",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    payload = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "restaurant-check"
    assert payload["noisy"] is False
    assert payload["paid_restaurant"]["final_total"] == 124.36
    assert output.is_file()
