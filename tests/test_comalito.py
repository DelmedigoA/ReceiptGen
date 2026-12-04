"""Tests for the Comalito dine-in receipt preset."""

from __future__ import annotations

from decimal import Decimal

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.layout import LayoutPreset


def test_comalito_replays_and_reconciles() -> None:
    """The clean receipt repeats exactly and all printed charges add up."""
    config = ReceiptConfig(layout=LayoutConfig.comalito())
    first = ReceiptGenerator(config).generate(seed=22)
    repeated = ReceiptGenerator(config).generate(seed=22)
    check = first.data.comalito

    assert first.layout.preset is LayoutPreset.COMALITO
    assert first.image.tobytes() == repeated.image.tobytes()
    assert first.noisy is False and first.rotated is False
    assert check is not None and check.guests >= 1
    subtotal = Decimal(str(first.data.subtotal))
    service = Decimal(str(check.service_charge))
    gst = Decimal(str(first.data.vat))
    total = Decimal(str(first.data.total))
    assert subtotal + service + gst == total
    assert first.data.service_charge == check.service_charge
