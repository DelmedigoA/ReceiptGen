"""Exercise the English fuel-pump receipt family."""

from __future__ import annotations

import json
import random
from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import SemanticConfig
from receiptgen.layout import FUEL_SECTIONS, RANDOM_PRESETS, LayoutPreset
from receiptgen.models import FuelCheckout, ReceiptData


def test_fuel_defaults_are_english_and_single_fill() -> None:
    """The preset prints one English fuel line from a deterministic layout."""
    config = ReceiptConfig(layout=LayoutConfig.fuel())
    assert config.faker_locale.startswith("en_")
    assert config.vat_rate == 0.0
    assert config.min_items == config.max_items == 1
    assert LayoutPreset.FUEL in RANDOM_PRESETS

    layout = config.sample_layout(random.Random(3))
    assert layout.preset is LayoutPreset.FUEL
    assert layout.sections == FUEL_SECTIONS


def test_fuel_volume_and_price_reconcile() -> None:
    """Dispensed volume times the posted price equals the printed total."""
    result = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.fuel()), seed=22).generate()
    data = result.data
    assert data.fuel is not None
    assert len(data.items) == 1
    item = data.items[0]
    assert item.name == data.fuel.grade
    assert item.quantity == data.fuel.gallons

    expected = (
        Decimal(str(data.fuel.gallons)) * Decimal(str(data.fuel.price_per_gallon))
    ).quantize(Decimal("0.01"))
    assert Decimal(str(data.subtotal)) == expected
    assert Decimal(str(data.total)) == expected
    assert data.vat == 0.0
    assert len(data.fuel.card_last_four) == 4
    assert len(data.fuel.approval) == 6
    assert data.fuel.points_balance >= data.fuel.points_earned


def test_fuel_seed_reproduces_the_same_receipt() -> None:
    """One seed rebuilds identical data and pixels."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.fuel()), seed=22)
    first = generator.generate(seed=7)
    second = generator.generate(seed=7)
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()


def test_fuel_renders_at_both_width_ends() -> None:
    """The grid stays inside the paper at narrow and wide sampled widths."""
    for width in (360, 396):
        config = ReceiptConfig(layout=LayoutConfig.fuel(), width=width)
        result = ReceiptGenerator(config, seed=5).generate()
        assert result.image.width == width
        assert result.image.height > width
        assert result.image.getbbox() is not None


def test_fuel_rejects_incompatible_content() -> None:
    """Fuel owns its content and does not use merchant semantic profiles."""
    with pytest.raises(ValueError):
        ReceiptConfig(layout=LayoutConfig.fuel(), semantic=SemanticConfig(enabled=True))


def test_fuel_model_rejects_mismatched_totals() -> None:
    """The model keeps the printed volume, price, and total consistent."""
    fuel = FuelCheckout(
        store_number="123456",
        city="Marion",
        region="IA",
        postal="50613",
        pump="04",
        grade="Regular",
        gallons=10.0,
        price_per_gallon=3.0,
        card_last_four="9042",
        terminal="0050004412001",
        approval="7F21C9",
        trans_type="CAPTURE",
        entry_method="ICR",
        points_earned=100,
        points_balance=1000,
    )
    common = {
        "store": "OPENROAD",
        "date": "3/14/2018",
        "receipt_id": "5174928",
        "branch": "123456",
        "checkout": "1",
        "phone": "(202) 555-0100",
        "fax": "(202) 555-0100",
        "address": "Marion, IA 50613",
        "email": "support@fuel.example",
        "domain": "www.fuel.example",
        "subtotal": 30.0,
        "vat_rate": 0.0,
        "vat": 0.0,
        "total": 30.0,
        "barcode": "123456789012",
        "fuel": fuel,
    }
    with pytest.raises(ValueError):
        ReceiptData(**{**common, "items": ()})  # type: ignore[arg-type]


def test_fuel_cli_writes_metadata_without_a_catalogue_item(tmp_path: Path) -> None:
    """The CLI writes one fuel line, its pump block, and the JSON sidecar."""
    target = tmp_path / "fuel.png"
    assert main(["--layout", "fuel", "--seed", "22", "--json", "-o", str(target)]) == 0

    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "fuel"
    assert payload["vat_rate"] == 0.0
    assert len(payload["items"]) == 1
    assert payload["fuel"]["pump"]
    assert payload["fuel"]["grade"] == payload["items"][0]["name"]
    assert payload["fuel"]["gallons"] == payload["items"][0]["quantity"]

    with Image.open(target) as image:
        assert image.mode == "L"
        assert image.width == payload["layout"]["width"]
