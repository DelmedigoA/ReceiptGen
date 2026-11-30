"""Configuration validation and derived values."""

from __future__ import annotations

import pytest

from receiptgen import ReceiptConfig


def test_defaults_are_self_consistent() -> None:
    config = ReceiptConfig()
    assert config.base_font_size == 14
    assert config.content_width == 400
    assert config.width - 2 * config.margin_x == config.content_width


def test_font_size_can_be_overridden() -> None:
    assert ReceiptConfig(width=600, font_size=21).base_font_size == 21


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"width": 100}, "at least 200"),
        ({"margin_x": -1}, "cannot be negative"),
        ({"width": 300, "margin_x": 150}, "no room"),
        ({"vat_rate": 1.5}, r"\[0, 1\)"),
        ({"min_items": 0}, "at least 1"),
        ({"min_items": 5, "max_items": 3}, "smaller than min_items"),
        ({"font_size": 3}, "at least 6"),
        ({"direction": "diagonal"}, "rtl"),
        ({"max_product_name_length": 2}, "too small"),
    ],
)
def test_invalid_values_are_rejected(kwargs: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ReceiptConfig(**kwargs)


def test_config_is_frozen() -> None:
    config = ReceiptConfig()
    with pytest.raises(AttributeError):
        config.width = 999  # type: ignore[misc]
