"""Tests for the opt-in self-order kiosk ticket and card slip."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, RotationConfig
from receiptgen.layout import (
    KIOSK_HEBREW_SECTIONS,
    KIOSK_SECTIONS,
    RANDOM_PRESETS,
    LayoutConfig,
    LayoutPreset,
)


def _flat(**overrides: object) -> ReceiptConfig:
    """Return a kiosk configuration without camera, noise, or rotation."""
    settings = {
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        **overrides,
    }
    return ReceiptConfig(**settings)


def test_kiosk_defaults_are_opt_in_and_inclusive() -> None:
    """The English kiosk prints menu prices with GST already inside the total."""
    config = _flat(layout=LayoutConfig.kiosk())
    receipt = ReceiptGenerator(config).generate(seed=22)
    data = receipt.data
    kiosk = data.kiosk

    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert (config.language, config.faker_locale, config.direction) == ("english", "en_US", "ltr")
    assert receipt.layout.preset is LayoutPreset.KIOSK
    assert receipt.layout.sections == KIOSK_SECTIONS
    assert isinstance(receipt.image, Image.Image)
    assert kiosk is not None
    assert kiosk.order_type in {"TO STAY", "TAKE AWAY"}
    assert len(kiosk.buzz_number) <= 3
    assert len(kiosk.kiosk_ref) == 8
    assert kiosk.card_brand in {"MASTER", "VISA"}
    assert len(kiosk.card_last4) == 4
    assert kiosk.approval.startswith("F")
    assert len(kiosk.merchant_id) == 15
    assert len(kiosk.terminal_id) == 8

    modifier_total = sum(modifier.total or 0 for item in data.items for modifier in item.modifiers)
    gross = round(sum(item.total for item in data.items) + modifier_total, 2)
    assert data.subtotal == data.total == gross
    assert data.vat == round(gross * data.vat_rate / (1 + data.vat_rate), 2)
    assert data.vat_rate == 0.09


def test_kiosk_hebrew_is_rtl_and_mirrored() -> None:
    """The Hebrew kiosk keeps the same sections and inclusive VAT rule."""
    config = _flat(layout=LayoutConfig.kiosk_hebrew())
    receipt = ReceiptGenerator(config).generate(seed=22)
    data = receipt.data
    kiosk = data.kiosk

    assert (config.language, config.faker_locale, config.direction) == ("hebrew", "he_IL", "rtl")
    assert receipt.layout.preset is LayoutPreset.KIOSK_HEBREW
    assert receipt.layout.sections == KIOSK_HEBREW_SECTIONS
    assert kiosk is not None
    assert kiosk.transaction_type == "רכישה באשראי"
    assert kiosk.order_type in {"לאכילה במקום", "לקחת"}
    assert data.vat_rate == 0.18
    assert data.subtotal == data.total
    assert data.vat == round(data.total * 0.18 / 1.18, 2)


def test_kiosk_cli_writes_order_and_card_fields(tmp_path: Path) -> None:
    """The CLI accepts the preset and saves queue, kiosk, and terminal data."""
    output = tmp_path / "kiosk.png"
    result = main(
        [
            "--layout",
            "kiosk",
            "--seed",
            "22",
            "--items",
            "3",
            "--no-photo",
            "--no-noise",
            "--no-rotation",
            "--json",
            "--out",
            str(output),
        ],
    )

    assert result == 0
    metadata = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert metadata["layout"]["preset"] == "kiosk"
    assert "card_slip" in metadata["layout"]["sections"]
    assert metadata["subtotal"] == metadata["total"]
    assert metadata["vat_rate"] == 0.09
    assert metadata["kiosk"]["buzz_number"]
    assert metadata["kiosk"]["merchant_id"]
    assert metadata["photo"] is False


def test_kiosk_is_deterministic_for_a_seed() -> None:
    """The flat kiosk render and data repeat exactly for one seed."""
    config = _flat(layout=LayoutConfig.kiosk())
    first = ReceiptGenerator(config).generate(seed=22)
    second = ReceiptGenerator(config).generate(seed=22)

    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
    assert not first.photo and not first.noisy and not first.rotated
