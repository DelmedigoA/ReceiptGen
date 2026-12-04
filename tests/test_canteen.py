"""Check the UK canteen transaction contract and bilingual public entry points."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from PIL import Image

from receiptgen import LayoutConfig, ReceiptConfig, generate_receipt
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import LayoutPreset


@pytest.mark.parametrize("language", ["english", "hebrew"])
@pytest.mark.parametrize("count", [1, 21])
def test_canteen_reconciles_gross_prices_in_both_languages(language: str, count: int) -> None:
    """Gross rows, rounded VAT, and a paid tender share one transaction."""
    config = ReceiptConfig(
        layout=LayoutConfig.canteen_uk(),
        language=language,
        min_items=count,
        max_items=count,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    result = generate_receipt(config, seed=22)
    checkout = result.data.canteen
    assert result.layout.preset is LayoutPreset.CANTEEN_UK
    assert checkout is not None
    assert checkout.language == language
    assert checkout.currency == "GBP"
    assert checkout.prices_include_vat is True
    assert len(result.data.items) == count

    gross = Decimal(0)
    for item in result.data.items:
        amount = Decimal(str(item.total))
        assert amount == int(item.quantity) * Decimal(str(item.unit_price))
        gross += amount
    vat = (gross / 6).quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert Decimal(str(result.data.total)) == gross
    assert Decimal(str(result.data.vat)) == vat
    assert Decimal(str(result.data.subtotal)) == gross - vat
    assert checkout.cashless_tendered == result.data.total
    assert len(checkout.card_last_four) == 4 and checkout.card_last_four.isascii()
    repeated = generate_receipt(config, seed=22)
    assert repeated.data == result.data
    assert repeated.image.tobytes() == result.image.tobytes()


def test_canteen_width_and_camera_leave_transaction_intact() -> None:
    """Changing independent appearance settings preserves all order data."""
    config = ReceiptConfig(
        layout=LayoutConfig.canteen_uk(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    flat = generate_receipt(config, seed=22)
    narrow = generate_receipt(config.model_copy(update={"width": 200}), seed=22)
    photo = generate_receipt(
        config.model_copy(update={"photo": PhotoConfig(enabled=True)}), seed=22
    )
    assert flat.data == narrow.data == photo.data
    assert narrow.image.width == 200
    assert photo.photo and not photo.noisy and not photo.rotated


def test_canteen_hebrew_cli_alias(tmp_path: Path) -> None:
    """The CLI alias writes localized metadata and a valid receipt PNG."""
    target = tmp_path / "canteen.png"
    assert (
        main(
            [
                "--layout",
                "canteen-uk-hebrew",
                "--seed",
                "22",
                "--items",
                "5",
                "--json",
                "--no-photo",
                "--no-noise",
                "--no-rotation",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    metadata = json.loads(target.with_suffix(".json").read_text())
    assert metadata["canteen"]["language"] == "hebrew"
    assert any("\u0590" <= char <= "\u05ff" for char in metadata["store"])
    assert metadata["image"] == target.name
    with Image.open(target) as image:
        assert image.width == metadata["layout"]["width"]
