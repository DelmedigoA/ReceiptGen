"""Exercise the English retail preset through the generator and CLI."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from PIL import ImageOps

from receiptgen import Catalog, LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main


@pytest.mark.parametrize("count", [1, 60])
def test_retail_register_arithmetic_and_fit(count: int) -> None:
    """Render narrow orders at both length extremes with coherent repeat purchases."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        width=200,
        height=200,
        min_items=count,
        max_items=count,
    )
    catalog = Catalog.load("english/retail", max_product_name_length=24)
    generator = ReceiptGenerator(config, catalog=Catalog(catalog.products[:1], catalog.stores))
    result = generator.generate(seed=22)
    repeated = generator.generate(seed=22)
    assert result.data == repeated.data
    assert result.image.tobytes() == repeated.image.tobytes()
    assert len(result.data.items) == count
    assert len({(item.code, item.unit_price) for item in result.data.items}) == 1
    assert all(item.quantity == 1 and item.total == item.unit_price for item in result.data.items)
    subtotal = sum(Decimal(str(item.total)) for item in result.data.items)
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert Decimal(str(result.data.subtotal)) == subtotal
    assert Decimal(str(result.data.vat)) == tax
    assert Decimal(str(result.data.total)) == subtotal + tax
    bounds = ImageOps.invert(result.image).getbbox()
    assert bounds is not None
    assert 0 < bounds[0] < bounds[2] < result.layout.width
    assert bounds[3] < result.image.height
    if count == 60:
        assert result.image.height > result.layout.height


def test_retail_cli_writes_clean_metadata(tmp_path: Path) -> None:
    """The CLI writes the retail card details and matching image metadata."""
    target = tmp_path / "retail.jpg"
    assert main(["--layout", "retail", "--seed", "22", "--json", "-o", str(target)]) == 0
    data = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert target.is_file()
    assert data["layout"]["preset"] == "retail"
    assert data["noisy"] is False and data["rotated"] is False
    assert data["image"] == target.name
    assert data["payment_method"] in {"VISA", "MASTERCARD"}
    assert len(data["retail"]["card_last_four"]) == 4
    assert len(data["retail"]["approval"]) == 6
