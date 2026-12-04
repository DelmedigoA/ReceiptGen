"""Exercise the clean English pharmacy pickup slip."""

from __future__ import annotations

import json
import random
from decimal import Decimal
from pathlib import Path

from PIL import Image

from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import SemanticConfig
from receiptgen.layout import PHARMACY_SECTIONS, RANDOM_PRESETS, LayoutPreset


def test_pharmacy_defaults_are_english_and_clean() -> None:
    """The preset is a registered English family with clean defaults."""
    config = ReceiptConfig(layout=LayoutConfig.pharmacy())
    assert config.noise.enabled is False
    assert config.rotation.enabled is False
    assert config.vat_rate == 0.0
    assert LayoutPreset.PHARMACY in RANDOM_PRESETS

    layout = config.sample_layout(random.Random(3))
    assert layout.preset is LayoutPreset.PHARMACY
    assert layout.sections == PHARMACY_SECTIONS


def test_pharmacy_totals_and_flags_are_consistent() -> None:
    """Insurance, patient share, and row totals agree on a clean grayscale slip."""
    result = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.pharmacy()), seed=22).generate()
    data = result.data
    assert result.noisy is False
    assert result.rotated is False
    assert result.image.mode == "L"
    assert result.image.width == result.layout.width
    assert result.image.getbbox() is not None

    assert data.pharmacy is not None
    assert data.vat_rate == data.vat == 0.0
    subtotal = sum(Decimal(str(item.total)) for item in data.items)
    insurance = Decimal(str(data.pharmacy.insurance_paid))
    assert Decimal(str(data.subtotal)) == subtotal
    assert Decimal(str(data.total)) == subtotal - insurance
    assert data.total >= 0
    assert data.pharmacy.rx_count == len(data.items)
    assert all(item.rx_number for item in data.items)
    assert all(item.days_supply is not None for item in data.items)
    assert all(item.refills is not None for item in data.items)
    assert len(data.pharmacy.card_last_four) == 4
    assert len(data.pharmacy.approval) == 6


def test_pharmacy_seed_reproduces_the_same_slip() -> None:
    """One seed rebuilds identical data and pixels."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.pharmacy()), seed=22)
    first = generator.generate(seed=7)
    second = generator.generate(seed=7)
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()


def test_pharmacy_self_pay_keeps_the_full_cash_price() -> None:
    """Self-pay fills show no insurance credit and the whole subtotal due."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.pharmacy()), seed=0)
    receipts = [generator.generate(seed=seed) for seed in range(40)]
    cash = [
        receipt
        for receipt in receipts
        if receipt.data.pharmacy is not None and receipt.data.pharmacy.plan == "CASH"
    ]
    assert cash
    for receipt in cash:
        assert receipt.data.pharmacy is not None
        assert receipt.data.pharmacy.insurance_paid == 0
        subtotal = sum(Decimal(str(item.total)) for item in receipt.data.items)
        assert Decimal(str(receipt.data.total)) == subtotal


def test_pharmacy_renders_at_the_minimum_width() -> None:
    """A narrow page with the maximum prescription count stays inside the paper."""
    config = ReceiptConfig(layout=LayoutConfig.pharmacy(), width=250, min_items=4, max_items=4)
    result = ReceiptGenerator(config, seed=5).generate()
    assert result.image.width == 250
    assert result.image.getbbox() is not None
    assert result.image.height > 200


def test_pharmacy_rejects_incompatible_semantic_content() -> None:
    """Pharmacy content is built from its own transaction model."""
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        ReceiptConfig(layout=LayoutConfig.pharmacy(), semantic=SemanticConfig(enabled=True))


def test_pharmacy_cli_writes_a_clean_slip_and_metadata(tmp_path: Path) -> None:
    """The CLI generates a flat print with prescription and plan metadata."""
    target = tmp_path / "pharmacy.png"
    assert main(["--layout", "pharmacy", "--seed", "22", "--json", "-o", str(target)]) == 0

    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "pharmacy"
    assert payload["noisy"] is False
    assert payload["rotated"] is False
    assert payload["vat_rate"] == 0.0
    assert payload["payment_method"] in {"VISA", "MASTERCARD", "DEBIT"}
    assert payload["pharmacy"]["patient"]
    assert payload["pharmacy"]["plan"]
    assert payload["pharmacy"]["rx_count"] == len(payload["items"])
    assert all(item["rx_number"] for item in payload["items"])

    with Image.open(target) as image:
        assert image.mode == "L"
