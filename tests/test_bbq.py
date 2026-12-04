"""Exercise the English barbecue receipt and its transaction arithmetic."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import pytest
from PIL import ImageOps

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator


@pytest.mark.parametrize("count", [1, 20])
def test_bbq_replay_and_totals(count: int) -> None:
    """Keep seeded pixels and arithmetic stable for short and long orders."""
    config = ReceiptConfig(layout=LayoutConfig.bbq(), min_items=count, max_items=count)
    generator = ReceiptGenerator(config)
    result = generator.generate(seed=22)
    repeat = generator.generate(seed=22)

    assert result.data == repeat.data
    assert result.image.tobytes() == repeat.image.tobytes()
    assert len(result.data.items) == count
    assert all(
        round(item.quantity * item.unit_price, 2) == item.total for item in result.data.items
    )
    subtotal = sum(Decimal(str(item.total)) for item in result.data.items)
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    assert Decimal(str(result.data.total)) == subtotal + tax
    bounds = ImageOps.invert(result.image).getbbox()
    assert bounds is not None and bounds[0] > 0 and bounds[2] < result.layout.width
    assert bounds[3] < result.image.height
