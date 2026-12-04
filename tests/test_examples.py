"""Documented example artifacts stay readable and internally consistent."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

_EXAMPLES = Path(__file__).resolve().parents[1] / "docs" / "examples"


def test_daily_basket_extraction_is_arithmetically_consistent() -> None:
    """The recorded Pydantic AI output adds up to its printed totals."""
    payload = json.loads((_EXAMPLES / "daily-basket.json").read_text(encoding="utf-8"))

    item_total = round(sum(item["total_price"] for item in payload["items"]), 2)
    tax = round(payload["total_before_tax"] * payload["tax_info"]["rate"] / 100, 2)

    assert item_total == payload["total_before_tax"]
    assert tax == 4.52
    assert payload["total_before_tax"] + tax == payload["total_final"]
    assert payload["has_greeting"] is True


def test_daily_basket_example_image_is_readable() -> None:
    """The walkthrough image is a full-size receipt, not a placeholder."""
    with Image.open(_EXAMPLES / "daily-basket.png") as image:
        assert image.size == (1208, 1590)
        assert image.mode in {"RGB", "RGBA"}


def test_kiosk_examples_are_tax_inclusive_and_readable() -> None:
    """Both kiosk examples print tax inside the total and keep their card slip."""
    for name, preset, rate in (
        ("english", "kiosk", 0.09),
        ("hebrew", "kiosk-hebrew", 0.18),
    ):
        directory = _EXAMPLES / "kiosk"
        payload = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
        modifier_total = sum(
            modifier["total"] or 0
            for item in payload["items"]
            for modifier in item.get("modifiers", [])
        )
        gross = round(sum(item["total"] for item in payload["items"]) + modifier_total, 2)

        assert payload["layout"]["preset"] == preset
        assert "card_slip" in payload["layout"]["sections"]
        assert payload["subtotal"] == payload["total"] == gross
        assert payload["vat"] == round(gross * rate / (1 + rate), 2)
        assert payload["vat_rate"] == rate
        assert payload["kiosk"]["buzz_number"]
        assert payload["kiosk"]["kiosk_ref"]

        with Image.open(directory / f"{name}.png") as image:
            assert image.width >= 390
            assert image.height > image.width
            assert image.mode in {"L", "RGB"}
