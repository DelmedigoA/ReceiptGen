"""Tests for the approved Comalito dine-in receipt preset."""

from __future__ import annotations

from decimal import Decimal

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import LayoutConfig, LayoutPreset


def test_comalito_replays_and_reconciles() -> None:
    """The flat receipt repeats exactly and all printed charges add up."""
    config = ReceiptConfig(
        layout=LayoutConfig.comalito(),
        photo=PhotoConfig(enabled=False),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    first = ReceiptGenerator(config).generate(seed=22)
    repeated = ReceiptGenerator(config).generate(seed=22)
    check = first.data.comalito

    assert first.layout.preset is LayoutPreset.COMALITO
    assert first.image.tobytes() == repeated.image.tobytes()
    assert check is not None and check.guests >= 1
    subtotal = Decimal(str(first.data.subtotal))
    service = Decimal(str(check.service_charge))
    gst = Decimal(str(first.data.vat))
    total = Decimal(str(first.data.total))
    assert subtotal + service + gst == total
    assert first.data.service_charge == check.service_charge
