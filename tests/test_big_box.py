"""Verify the big-box gift-card transaction and flat register rendering."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from PIL import ImageOps

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator


def test_big_box_reconciles_gift_card_tax_and_cash() -> None:
    """Sales tax excludes the gift-card activation amount and cash balances."""
    config = ReceiptConfig(layout=LayoutConfig.big_box(), min_items=4, max_items=4)
    receipt = ReceiptGenerator(config).generate(seed=22)
    data = receipt.data
    checkout = data.big_box

    assert checkout is not None
    assert len(data.items) == 4
    assert receipt.image.mode == "L"
    card, *merchandise = data.items
    assert card.name == "GIFT CARD"
    assert not card.weighed
    assert card.total == checkout.activation_amount == checkout.ending_balance
    assert checkout.beginning_balance == 0
    assert len(checkout.account_last_four) == 4 and checkout.account_last_four.isdigit()
    assert checkout.currency == "USD"

    taxable = sum(Decimal(str(item.total)) for item in merchandise)
    tax = (taxable * Decimal("0.075")).quantize(Decimal("0.01"), ROUND_HALF_UP)
    subtotal = taxable + Decimal(str(card.total))
    assert Decimal(str(data.subtotal)) == subtotal
    assert Decimal(str(data.vat)) == tax
    assert Decimal(str(data.total)) == subtotal + tax
    assert Decimal(str(checkout.cash_tendered)) - (subtotal + tax) == Decimal(str(checkout.change))
    assert data.barcode == f"{data.branch}{data.checkout}{data.receipt_id}"

    bounds = ImageOps.invert(receipt.image).getbbox()
    assert bounds is not None
    assert 0 < bounds[0] < bounds[2] < receipt.layout.width
    assert 0 < bounds[1] < bounds[3] <= receipt.image.height
