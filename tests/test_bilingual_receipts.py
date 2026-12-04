"""Exercise generation and transaction consistency of the four consolidated layouts."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from receiptgen import (
    LayoutConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen.cli import main
from receiptgen.layout import RANDOM_PRESETS
from receiptgen.models import ReceiptData

_CENT = Decimal("0.01")
_EXAMPLES = (
    (LayoutConfig.split_seat(), "split_seat", 50),
    (LayoutConfig.grocery_vat(), "grocery_vat", 108),
    (LayoutConfig.cafe_note(), "cafe_note", 62),
    (LayoutConfig.closed_bill(), "closed_bill", 3850),
)


def _generator(layout: LayoutConfig, language: str, count: int) -> ReceiptGenerator:
    return ReceiptGenerator(
        ReceiptConfig(
            layout=layout,
            language=language,
            min_items=count,
            max_items=count,
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
        )
    )


def _decimal(amount: float) -> Decimal:
    return Decimal(str(amount))


@pytest.mark.parametrize(("layout", "details_key", "seed"), _EXAMPLES)
@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_bilingual_presets_replay_and_grow(
    layout: LayoutConfig, details_key: str, seed: int, language: str
) -> None:
    """Check repeatability, RTL content, and canvas growth at both ends of a basket range."""
    generator = _generator(layout, language, 1)
    short = generator.generate(seed=seed)
    replay = generator.generate(seed=seed, layout=short.layout)
    long = _generator(layout, language, 18).generate(seed=seed)

    assert short.layout.preset not in RANDOM_PRESETS
    assert details_key in short.data.as_dict()
    assert ReceiptData.model_validate(short.data.as_dict()) == short.data
    assert short.data == replay.data
    assert short.image.tobytes() == replay.image.tobytes()
    assert len(short.data.items) == 1
    assert len(long.data.items) == 18
    assert short.data.receipt_id == long.data.receipt_id
    assert short.image.width == long.image.width
    assert long.image.height > short.image.height
    if language == "hebrew":
        assert any("\u0590" <= char <= "\u05ff" for char in short.data.items[0].name)
    for image in (short.image, long.image):
        ink = ImageChops.difference(image, Image.new("L", image.size, 255)).getbbox()
        assert ink is not None
        assert 0 < ink[0] < ink[2] < image.width
        assert 0 < ink[1] < ink[3] < image.height


@pytest.mark.parametrize(("layout", "details_key", "seed"), _EXAMPLES)
def test_bilingual_cli_saves_receipt_and_details(
    layout: LayoutConfig, details_key: str, seed: int, tmp_path: Path
) -> None:
    """Use the normal command entry point and confirm the layout-specific sidecar."""
    assert layout.preset is not None
    output = tmp_path / "receipt.png"
    assert (
        main(
            [
                "--layout",
                layout.preset.value,
                "--language",
                "hebrew",
                "--seed",
                str(seed),
                "--no-noise",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    metadata = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert output.is_file()
    assert metadata["layout"]["preset"] == layout.preset.value
    assert metadata["seed"] == seed
    assert metadata["photo"] is False
    assert details_key in metadata


def test_split_seat_totals_include_order_modifiers_and_rounded_seat_tax() -> None:
    """Balance due is the sum of seat totals after rounding each seat's tax."""
    data = _generator(LayoutConfig.split_seat(), "english", 9).generate(seed=50).data
    assert data.split_seat is not None
    offset = 0
    for seat in data.split_seat.seats:
        stop = offset + seat.item_count
        subtotal = sum(
            _decimal(item.total) + sum(_decimal(mod.total or 0) for mod in item.modifiers)
            for item in data.items[offset:stop]
        )
        tax = (subtotal * _decimal(data.vat_rate)).quantize(_CENT, rounding=ROUND_HALF_UP)
        assert _decimal(seat.subtotal) == subtotal
        assert _decimal(seat.tax) == tax
        assert _decimal(seat.total) == subtotal + tax
        offset = stop
    assert offset == len(data.items)
    assert _decimal(data.total) == sum(_decimal(seat.total) for seat in data.split_seat.seats)


def test_grocery_vat_reconciles_weighted_line_and_tax_codes() -> None:
    """The two tax groups and the weighted row reconcile to the printed total."""
    data = _generator(LayoutConfig.grocery_vat(), "english", 14).generate(seed=108).data
    assert data.grocery_vat is not None
    details = data.grocery_vat
    assert len(details.item_details) == len(data.items)
    assert {row.tax_code for row in details.vat_breakdown} == {"*", "A"}
    assert any(item.weight_unit == "kg" for item in data.items)
    for item in data.items:
        expected = (_decimal(item.unit_price) * _decimal(item.quantity)).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
        assert _decimal(item.total) == expected
    for row in details.vat_breakdown:
        gross = sum(
            _decimal(item.total)
            for item, item_detail in zip(data.items, details.item_details, strict=True)
            if item_detail.tax_code == row.tax_code
        )
        assert gross == _decimal(row.gross)
        assert gross == _decimal(row.net) + _decimal(row.vat)
    assert _decimal(data.vat) == sum(_decimal(row.vat) for row in details.vat_breakdown)
    assert _decimal(data.total) == sum(_decimal(item.total) for item in data.items)


def test_cafe_note_removes_included_tax_from_the_gross() -> None:
    """VAT is already in the euro prices, so net plus tax equals the item sum."""
    data = _generator(LayoutConfig.cafe_note(), "english", 3).generate(seed=62).data
    assert data.cafe_note is not None
    gross = sum((_decimal(item.total) for item in data.items), Decimal(0))
    rate = _decimal(data.vat_rate)
    tax = (gross * rate / (1 + rate)).quantize(_CENT, rounding=ROUND_HALF_UP)
    assert _decimal(data.total) == gross
    assert _decimal(data.vat) == tax
    assert _decimal(data.subtotal) + tax == gross


def test_grocery_vat_accepts_a_zero_standard_rate() -> None:
    """A configured zero rate preserves both printed tax codes."""
    config = _generator(LayoutConfig.grocery_vat(), "english", 14).config
    data = ReceiptGenerator(config.model_copy(update={"vat_rate": 0.0})).generate(seed=108).data
    assert data.grocery_vat is not None
    assert data.vat == 0
    assert data.total == data.subtotal
    assert {row.tax_code: row.rate for row in data.grocery_vat.vat_breakdown} == {
        "*": 0.0,
        "A": 0.0,
    }


def test_closed_bill_reconciles_cash_in_whole_rupiah() -> None:
    """The final IDR amount and change match the item and tender amounts."""
    data = _generator(LayoutConfig.closed_bill(), "english", 5).generate(seed=3850).data
    details = data.closed_bill
    assert details is not None
    assert data.vat == 0
    assert data.total == data.subtotal == sum(item.total for item in data.items)
    assert data.total == details.cash_tendered - details.change
    assert details.change > 0


@pytest.mark.parametrize(
    ("layout", "seed", "count"),
    [(LayoutConfig.closed_bill(), 3850, 5), (LayoutConfig.settled_ticket(), 208, 2)],
)
def test_capture_is_opt_in_and_keeps_the_transaction(
    layout: LayoutConfig, seed: int, count: int
) -> None:
    """Capture the same seeded paper using the bundled photo pass."""
    flat_generator = _generator(layout, "english", count)
    photo_config = flat_generator.config.model_copy(update={"photo": PhotoConfig(enabled=True)})
    photo_generator = ReceiptGenerator(photo_config)
    flat = flat_generator.generate(seed=seed)
    photo = photo_generator.generate(seed=seed)
    replay = photo_generator.generate(seed=seed)

    assert flat.layout.preset is layout.preset
    assert flat.photo is False
    assert photo.photo is True
    assert photo.data == flat.data
    assert photo.image.tobytes() == replay.image.tobytes()
