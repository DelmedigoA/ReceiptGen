"""Test the self-order kiosk ticket and card slip."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.layout import KIOSK_SECTIONS, LayoutPreset


def test_kiosk_defaults_are_inclusive_and_deterministic() -> None:
    """The kiosk prints menu prices with GST already included in the total."""
    config = ReceiptConfig(layout=LayoutConfig.kiosk())
    first = ReceiptGenerator(config).generate(seed=22)
    second = ReceiptGenerator(config).generate(seed=22)
    data = first.data
    kiosk = data.kiosk

    assert first.layout.preset is LayoutPreset.KIOSK
    assert first.layout.sections == KIOSK_SECTIONS
    assert isinstance(first.image, Image.Image)
    assert first.image.mode == "L"
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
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
    assert first.noisy is False and first.rotated is False


def test_kiosk_cli_writes_order_and_card_fields(tmp_path: Path) -> None:
    """The CLI saves queue, kiosk, and terminal data in its JSON sidecar."""
    output = tmp_path / "kiosk.png"
    assert (
        main(["--layout", "kiosk", "--seed", "22", "--items", "3", "--json", "-o", str(output)])
        == 0
    )

    metadata = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert metadata["layout"]["preset"] == "kiosk"
    assert "card_slip" in metadata["layout"]["sections"]
    assert metadata["subtotal"] == metadata["total"]
    assert metadata["vat_rate"] == 0.09
    assert metadata["kiosk"]["buzz_number"]
    assert metadata["kiosk"]["merchant_id"]
