"""Data models: unit labels, rounding, and JSON friendliness."""

from __future__ import annotations

import json

from receiptgen import ReceiptGenerator
from receiptgen.models import LineItem


def test_line_item_unit_labels() -> None:
    weighed = LineItem("7", "עגבניה", 1.2, 9.9, 11.88, weighed=True)
    unit = LineItem("7", "לחם", 2.0, 7.5, 15.0, weighed=False)
    assert weighed.unit == "ק״ג"
    assert unit.unit == "יח׳"


def test_line_item_dict_rounds() -> None:
    item = LineItem("7", "x", 1.23456, 2.5, 3.0864, weighed=True)
    payload = item.as_dict()
    assert payload["quantity"] == 1.235
    assert payload["unit_price"] == 2.5
    assert payload["total"] == 3.09
    assert payload["unit"] == "ק״ג"


def test_receipt_dict_is_json_serialisable(generator: ReceiptGenerator) -> None:
    payload = generator.generate(seed=4).data.as_dict()
    encoded = json.dumps(payload, ensure_ascii=False)
    assert "items" in payload
    assert payload["total"] == round(payload["subtotal"] + payload["vat"], 2)
    assert "\\" not in encoded  # Hebrew is kept as characters, not escapes
