"""Exercise the discounted English table-service receipt."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, RotationConfig
from receiptgen.layout import LayoutConfig, LayoutPreset


def _config() -> ReceiptConfig:
    """Return a clean table-service layout."""
    return ReceiptConfig(
        layout=LayoutConfig.table_service(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )


def test_table_service_totals_and_replay() -> None:
    """Seed replay preserves the receipt layout and correct discount arithmetic."""
    first = ReceiptGenerator(_config()).generate(seed=22)
    second = ReceiptGenerator(_config()).generate(seed=22)
    data = first.data
    check = data.table_service
    assert check is not None
    assert first.layout.preset is LayoutPreset.TABLE_SERVICE
    assert first.image.size == (530, 1050)
    assert not first.noisy and not first.rotated
    assert first.image.getpixel((0, 0)) == 255
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()

    cents = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in data.items), Decimal(0))
    discount = (subtotal * check.discount_rate / 100).quantize(cents, rounding=ROUND_HALF_UP)
    after_discount = subtotal - discount
    assert Decimal(str(data.subtotal)) == subtotal
    assert Decimal(str(check.discount)) == discount
    assert Decimal(str(check.saved)) == discount
    assert check.discount_rate == 50 and not check.vat_included
    tax = (after_discount * Decimal(str(data.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
    assert Decimal(str(data.total)) == after_discount + tax
    assert Decimal(str(data.vat)) == tax


def test_table_service_defaults_to_flat_clean_rendering() -> None:
    """The family inherits clean document-only generation defaults."""
    receipt = ReceiptGenerator(
        ReceiptConfig(layout=LayoutConfig.table_service()), seed=7
    ).generate()
    assert receipt.noisy is False
    assert receipt.rotated is False
    assert receipt.data.table_service is not None


def test_table_service_expands_for_long_baskets() -> None:
    """The item and totals sections grow together when the basket exceeds three rows."""
    config = ReceiptConfig(
        layout=LayoutConfig.table_service(),
        min_items=8,
        max_items=8,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config, seed=4).generate()
    assert len(receipt.data.items) == 8
    assert receipt.image.height > 1050


def test_table_service_cli_metadata_and_font_override(tmp_path: Path) -> None:
    """The CLI renders a JSON sidecar with a caller-selected bundled typeface."""
    target = tmp_path / "check.png"
    font = Path("src/receiptgen/resources/english/fonts/cour.ttf").resolve()
    assert (
        main(
            [
                "--layout",
                "table-service",
                "--table-service-font",
                str(font),
                "--seed",
                "22",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    sidecar = json.loads(target.with_suffix(".json").read_text())
    assert sidecar["layout"]["preset"] == "table-service"
    assert "photo" not in sidecar
    assert sidecar["table_service"]["discount_rate"] == 50
    assert sidecar["table_service"]["vat_included"] is False
    assert target.is_file()
