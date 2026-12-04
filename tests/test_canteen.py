"""Check the UK canteen transaction contract."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import pytest

from receiptgen import LayoutConfig, ReceiptConfig, generate_receipt
from receiptgen.layout import LayoutPreset


@pytest.mark.parametrize("count", [1, 21])
def test_canteen_reconciles_gross_prices(count: int) -> None:
    """Gross rows, rounded VAT, and a paid tender share one transaction."""
    config = ReceiptConfig(layout=LayoutConfig.canteen_uk(), min_items=count, max_items=count)
    result = generate_receipt(config, seed=22)
    checkout = result.data.canteen

    assert result.layout.preset is LayoutPreset.CANTEEN_UK
    assert checkout is not None
    assert checkout.currency == "GBP"
    assert checkout.prices_include_vat is True
    assert len(result.data.items) == count

    gross = Decimal(0)
    for item in result.data.items:
        amount = Decimal(str(item.total))
        assert amount == int(item.quantity) * Decimal(str(item.unit_price))
        gross += amount
    vat = (gross / 6).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert Decimal(str(result.data.total)) == gross
    assert Decimal(str(result.data.vat)) == vat
    assert Decimal(str(result.data.subtotal)) == gross - vat
    assert checkout.cashless_tendered == result.data.total
    assert len(checkout.card_last_four) == 4 and checkout.card_last_four.isascii()

    repeated = generate_receipt(config, seed=22)
    assert repeated.data == result.data
    assert repeated.image.tobytes() == result.image.tobytes()
