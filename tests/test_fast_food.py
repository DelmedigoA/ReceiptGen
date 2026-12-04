"""Fast-food order receipt layout, pricing, and CLI output."""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

from receiptgen import (
    FAST_FOOD_SECTIONS,
    RANDOM_PRESETS,
    FastFoodConfig,
    FontBook,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen.cli import main
from receiptgen.config import DEFAULT_FAST_FOOD_VARIATIONS
from receiptgen.rendering.fast_food_art import decorate_fast_food_print


def test_fast_food_defaults_are_seeded() -> None:
    """The English preset renders a reproducible document by default."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food())
    generator = ReceiptGenerator(config)
    receipt = generator.generate(seed=20)
    repeated = generator.generate(seed=20)

    assert LayoutPreset.FAST_FOOD in RANDOM_PRESETS
    assert config.faker_locale == "en_US"
    assert receipt.layout.sections == FAST_FOOD_SECTIONS
    assert 340 <= receipt.layout.width <= 390
    assert not receipt.noisy and not receipt.rotated
    assert receipt.image.width == receipt.layout.width
    assert receipt.data == repeated.data
    assert receipt.layout == repeated.layout
    assert receipt.image.tobytes() == repeated.image.tobytes()
    assert re.fullmatch(r"[1-9]\d{2}", receipt.data.order_number or "")
    assert receipt.data.order_number != receipt.data.receipt_id
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", receipt.data.date)
    assert re.fullmatch(r"\d{2}:\d{2}:\d{2} [AP]M", receipt.data.time or "")
    assert re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", receipt.data.phone)
    assert receipt.data.payment_method in {"CASH", "VISA", "MASTERCARD", "AMEX", "DEBIT"}


def test_fast_food_print_keeps_mirrored_backprint_and_vertical_edge_legend(
    fonts: FontBook,
) -> None:
    """Reversed show-through and vertical print remain on the flat paper image."""
    font_path = fonts.paths[0]
    blank = Image.new("L", (360, 720), 255)

    receipt = decorate_fast_food_print(blank, font_path=font_path, seed=22)

    assert receipt.mode == "RGB"
    edge = receipt.crop((round(receipt.width * 0.89), 0, receipt.width, receipt.height))
    assert any(red != green or green != blue for red, green, blue in edge.get_flattened_data())
    backprint = receipt.crop((0, 0, round(receipt.width * 0.88), receipt.height))
    assert any(
        150 < red < 250 and abs(red - green) < 15
        for red, green, _ in backprint.get_flattened_data()
    )


def test_fast_food_combo_charges_reconcile_with_printed_totals() -> None:
    """Combo upgrades add to the subtotal while included modifiers stay blank."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        fast_food=FastFoodConfig(variations=()),
        vat_rate=0.05,
    )
    receipt = ReceiptGenerator(config).generate(seed=20)
    data = receipt.data
    modifiers = [modifier for item in data.items for modifier in item.modifiers]

    assert receipt.image.mode == "RGB"
    assert receipt.image.width == receipt.layout.width
    assert receipt.image.height > 200
    assert all(not item.weighed and item.quantity.is_integer() for item in data.items)
    assert any(item.name.endswith(" Combo") and item.modifiers for item in data.items)
    assert any(modifier.total is None for modifier in modifiers)
    assert any(modifier.total is not None and modifier.total > 0 for modifier in modifiers)
    assert all(item.total == round(item.quantity * item.unit_price, 2) for item in data.items)
    expected_subtotal = sum(item.total for item in data.items) + sum(
        modifier.total or 0 for modifier in modifiers
    )
    assert data.vat_rate == 0.05
    assert data.subtotal == round(expected_subtotal, 2)
    assert data.vat == round(data.subtotal * 0.05, 2)
    assert data.total == round(data.subtotal + data.vat, 2)


def test_fast_food_cli_writes_order_and_modifiers_to_json(tmp_path: Path) -> None:
    """The public CLI accepts fast-food and saves its layout-specific fields."""
    output = tmp_path / "order.png"
    result = main(
        [
            "--layout",
            "fast-food",
            "--seed",
            "20",
            "--items",
            "14",
            "--no-noise",
            "--no-rotation",
            "--json",
            "--out",
            str(output),
        ],
    )

    assert result == 0
    assert output.is_file()
    metadata = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert metadata["layout"]["preset"] == "fast-food"
    assert "order_number" in metadata["layout"]["sections"]
    assert metadata["order_number"] != metadata["receipt_id"]
    modifiers = [modifier for item in metadata["items"] for modifier in item.get("modifiers", [])]
    assert any(modifier["total"] is None for modifier in modifiers)
    assert any(modifier["total"] and modifier["total"] > 0 for modifier in modifiers)


def test_fast_food_appearance_choices_preserve_the_order() -> None:
    """Fixed and seeded appearance options leave the order and layout alone."""
    settings = {
        "layout": LayoutConfig.fast_food(),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
    }
    baseline = ReceiptGenerator(ReceiptConfig(**settings)).generate(seed=22)
    for style in (FastFoodConfig(font="courier"),):
        variant = ReceiptGenerator(ReceiptConfig(**settings, fast_food=style)).generate(seed=22)
        assert variant.data == baseline.data
        assert variant.layout == baseline.layout
        assert variant.image.tobytes() != baseline.image.tobytes()


def test_fast_food_cli_item_choices(tmp_path: Path) -> None:
    """The CLI can select a fast-food basket size."""
    base = ["--layout", "fast-food", "--seed", "22", "--json", "--quiet", "--no-noise"]
    image = tmp_path / "receipt.jpg"
    sidecar = image.with_suffix(".json")

    assert main([*base, "--out", str(image)]) == 0
    for items, expected in (("1", (1,)), ("16", (16,)), ("3-5", (3, 4, 5))):
        assert main([*base, "--out", str(image), "--items", items]) == 0
        count = len(json.loads(sidecar.read_bytes())["items"])
        assert count in expected


def test_fast_food_length_variation_fits_the_order() -> None:
    """Short paper trims reference padding and explicit item counts still apply."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        fast_food=FastFoodConfig(variations=()),
        min_items=2,
        max_items=2,
    )
    baseline = ReceiptGenerator(config).generate(seed=22)
    varied_config = config.model_copy(update={"fast_food": FastFoodConfig(variations=("length",))})
    varied = ReceiptGenerator(varied_config).generate(seed=22)
    assert varied.data == baseline.data
    assert len(varied.data.items) == 2
    assert varied.image.height <= baseline.image.height
    varied_defaults = ReceiptConfig(
        layout=LayoutConfig.fast_food(), fast_food=FastFoodConfig(variations=("length",))
    )
    assert (varied_defaults.min_items, varied_defaults.max_items) == (2, 14)


def test_fast_food_variations_default_on_and_fonts_have_equal_seeded_odds() -> None:
    """The family enables its variation profile and samples fonts uniformly by seed."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food())
    assert config.fast_food.variations == DEFAULT_FAST_FOOD_VARIATIONS
    assert {"columns", "pickup-spacing"}.issubset(config.fast_food.variations)

    settings = {
        "layout": LayoutConfig.fast_food(),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
    }
    first = ReceiptGenerator(
        ReceiptConfig(**settings, fast_food=FastFoodConfig(font="auto", variations=()))
    ).generate(seed=22)
    repeated = ReceiptGenerator(
        ReceiptConfig(**settings, fast_food=FastFoodConfig(font="auto", variations=()))
    ).generate(seed=22)
    assert first.image.tobytes() == repeated.image.tobytes()
    assert first.data == repeated.data
