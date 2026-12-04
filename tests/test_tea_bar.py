"""Exercise the English Singapore tea-bar queue ticket."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.layout import RANDOM_PRESETS, LayoutPreset


def test_tea_bar_replays_and_reconciles() -> None:
    """Seed replay preserves clean output and printed transaction arithmetic."""
    config = ReceiptConfig(layout=LayoutConfig.tea_bar())
    first = ReceiptGenerator(config).generate(seed=22)
    second = ReceiptGenerator(config).generate(seed=22)
    check = first.data.tea_bar

    assert first.layout.preset is LayoutPreset.TEA_BAR
    assert LayoutPreset.TEA_BAR in RANDOM_PRESETS
    assert check is not None
    assert first.image.width == 530
    assert 1080 <= first.image.height <= 1140
    assert first.noisy is False and first.rotated is False
    assert first.image.getpixel((0, 0)) == 255
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
    assert check.queue_no.isdigit() and len(check.queue_no) == 3
    assert check.discount_rate in {5, 10}
    assert 1 <= check.shift <= 3
    assert len(check.footer) == 2
    assert check.order_type in {"Take Away", "Dine In"}
    assert first.data.vat_rate == 0.09

    cents = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in first.data.items), Decimal(0))
    discount = (subtotal * check.discount_rate / 100).quantize(cents, rounding=ROUND_HALF_UP)
    taxable = subtotal - discount
    tax = (taxable * Decimal(str(first.data.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
    assert Decimal(str(first.data.subtotal)) == subtotal
    assert Decimal(str(check.discount)) == discount
    assert Decimal(str(check.subtotal_after_discount)) == taxable
    assert Decimal(str(first.data.vat)) == tax
    assert Decimal(str(first.data.total)) == taxable + tax


def test_tea_bar_cli_sidecar_and_item_range(tmp_path: Path) -> None:
    """The CLI writes a clean sidecar with the requested number of tea rows."""
    target = tmp_path / "tea-bar.png"
    assert (
        main(["--layout", "tea-bar", "--seed", "22", "--items", "3", "--json", "-o", str(target)])
        == 0
    )
    sidecar = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["layout"]["preset"] == "tea-bar"
    assert len(sidecar["items"]) == 3
    assert sidecar["tea_bar"]["discount_rate"] in {5, 10}
    assert sidecar["noisy"] is False
    assert sidecar["rotated"] is False
    assert target.is_file()
