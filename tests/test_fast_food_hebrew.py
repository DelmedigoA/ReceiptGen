"""Hebrew fast-food receipt layout, localization, and CLI output."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from receiptgen import (
    FAST_FOOD_SECTIONS,
    RANDOM_PRESETS,
    FastFoodConfig,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen import generator as generator_module
from receiptgen.cli import main
from receiptgen.generator import (
    _HEBREW_DEFAULT_FONT,
    _HEBREW_FAST_FOOD_FONT_CANDIDATES,
    _HEBREW_FAST_FOOD_FONT_FILES,
)
from receiptgen.resources import language_dir


def _flat_config(**overrides: object) -> ReceiptConfig:
    """Return a fast, deterministic Hebrew fast-food configuration."""
    settings = {
        "layout": LayoutConfig.fast_food_hebrew(),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        "photo": PhotoConfig(enabled=False),
        "fast_food": FastFoodConfig(variations=()),
    }
    settings.update(overrides)
    return ReceiptConfig(**settings)


def test_hebrew_fast_food_defaults_and_photo_are_seeded() -> None:
    """The preset opts into Hebrew RTL content and a reproducible camera pass."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food_hebrew())
    generator = ReceiptGenerator(config)
    receipt = generator.generate(seed=22)
    repeated = generator.generate(seed=22)

    assert LayoutPreset.FAST_FOOD_HEBREW not in RANDOM_PRESETS
    assert config.layout.preset is LayoutPreset.FAST_FOOD_HEBREW
    assert (config.language, config.faker_locale, config.direction) == (
        "hebrew",
        "he_IL",
        "rtl",
    )
    assert receipt.layout.sections == FAST_FOOD_SECTIONS
    assert 340 <= receipt.layout.width <= 390
    assert receipt.photo and receipt.noisy and not receipt.rotated
    assert receipt.image.mode == "RGB"
    assert receipt.data == repeated.data
    assert receipt.layout == repeated.layout
    assert receipt.image.tobytes() == repeated.image.tobytes()
    assert re.fullmatch(r"[1-9]\d{2}", receipt.data.order_number or "")
    assert receipt.data.order_number != receipt.data.receipt_id
    assert re.fullmatch(r"\d{1,2}[/-]\d{1,2}[/-]\d{4}", receipt.data.date)
    assert re.fullmatch(r"\d{2}:\d{2}:\d{2}", receipt.data.time or "")
    assert re.fullmatch(r"\d{2}-\d{7}", receipt.data.phone)
    assert receipt.data.payment_method in {"CASH", "VISA", "MASTERCARD", "AMEX", "DEBIT"}


def test_hebrew_fast_food_menu_and_totals_are_localized() -> None:
    """Menu rows, modifiers, and shekel prices come from the Hebrew catalogue."""
    receipt = ReceiptGenerator(_flat_config()).generate(seed=20)
    data = receipt.data
    modifiers = [modifier for item in data.items for modifier in item.modifiers]

    assert data.store in {
        "המזללה",
        "פינת הגריל",
        "חוף המבורגר",
        "תחנת טעם",
        "הסניף הכתום",
    }
    assert all(re.search(r"[\u0590-\u05ff]", item.name) for item in data.items)
    assert any(item.name.endswith("קומבו") and item.modifiers for item in data.items)
    assert all(re.search(r"[\u0590-\u05ff]", modifier.name) for modifier in modifiers)
    assert any(modifier.total is None for modifier in modifiers)
    assert any(modifier.total is not None and modifier.total > 0 for modifier in modifiers)
    assert all(not item.weighed and item.quantity.is_integer() for item in data.items)
    assert all(item.total == round(item.quantity * item.unit_price, 2) for item in data.items)
    expected_subtotal = sum(item.total for item in data.items) + sum(
        modifier.total or 0 for modifier in modifiers
    )
    assert data.vat_rate == 0.18
    assert data.subtotal == round(expected_subtotal, 2)
    assert data.vat == round(data.subtotal * 0.18, 2)
    assert data.total == round(data.subtotal + data.vat, 2)


def test_hebrew_fast_food_cli_writes_order_and_modifiers(tmp_path: Path) -> None:
    """The public CLI accepts the Hebrew preset and saves its specific fields."""
    output = tmp_path / "order.png"
    result = main(
        [
            "--layout",
            "fast-food-hebrew",
            "--seed",
            "20",
            "--no-photo",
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
    assert metadata["layout"]["preset"] == "fast-food-hebrew"
    assert metadata["photo"] is False
    assert "order_number" in metadata["layout"]["sections"]
    assert re.fullmatch(r"[1-9]\d{2}", metadata["order_number"])
    assert metadata["order_number"] != metadata["receipt_id"]
    assert re.fullmatch(r"\d{2}-\d{7}", metadata["phone"])
    assert metadata["time"] and len(metadata["time"].split(":")) == 3
    modifiers = [modifier for item in metadata["items"] for modifier in item.get("modifiers", [])]
    assert any(modifier["total"] is None for modifier in modifiers)


def test_hebrew_fast_food_fonts_are_seeded_and_language_checked() -> None:
    """Auto font selection is reproducible and English faces are rejected."""
    default = ReceiptGenerator(_flat_config()).generate(seed=22)
    explicit_default = ReceiptGenerator(
        _flat_config(fast_food=FastFoodConfig(font="assistant", variations=()))
    ).generate(seed=22)
    assert default.image.tobytes() == explicit_default.image.tobytes()

    for seed in range(12):
        selected = random.Random(f"{seed}:font").choice(_HEBREW_FAST_FOOD_FONT_CANDIDATES)
        auto = ReceiptGenerator(
            _flat_config(fast_food=FastFoodConfig(font="auto", variations=()))
        ).generate(seed=seed)
        explicit = ReceiptGenerator(
            _flat_config(fast_food=FastFoodConfig(font=selected, variations=()))
        ).generate(seed=seed)
        assert auto.image.tobytes() == explicit.image.tobytes()

    generator = ReceiptGenerator(
        _flat_config(fast_food=FastFoodConfig(font="share-tech-mono", variations=()))
    )
    with pytest.raises(ValueError, match="not available for fast-food-hebrew"):
        generator.generate(seed=22)


def test_standard_hebrew_receipts_default_to_assistant(monkeypatch: pytest.MonkeyPatch) -> None:
    """The default Hebrew renderer passes Assistant to the receipt renderer."""
    receipt = Mock()
    constructor = Mock(return_value=receipt)
    monkeypatch.setattr(generator_module, "Receipt", constructor)

    config = ReceiptConfig(
        layout=LayoutConfig.legacy(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        photo=PhotoConfig(enabled=False),
    )
    ReceiptGenerator(config).generate(seed=22)

    assert constructor.call_args.kwargs["font_path"] == (
        language_dir("hebrew") / _HEBREW_DEFAULT_FONT
    )


def test_every_hebrew_fast_food_font_candidate_renders() -> None:
    """Every Hebrew font can be selected explicitly and renders the same order."""
    assert (language_dir("hebrew") / _HEBREW_DEFAULT_FONT).is_file()
    baseline = None
    for font in _HEBREW_FAST_FOOD_FONT_FILES:
        receipt = ReceiptGenerator(
            _flat_config(fast_food=FastFoodConfig(font=font, variations=()))
        ).generate(seed=22)
        if baseline is None:
            baseline = receipt.data
        assert receipt.data == baseline


def test_hebrew_fast_food_component_variations_preserve_the_order() -> None:
    """Column and pickup-spacing variations change pixels, not the order."""
    baseline = ReceiptGenerator(_flat_config()).generate(seed=22)
    for component in ("columns", "pickup-spacing"):
        varied = ReceiptGenerator(
            _flat_config(fast_food=FastFoodConfig(variations=(component,)))
        ).generate(seed=22)
        assert varied.data == baseline.data
        assert varied.layout == baseline.layout
        assert varied.image.tobytes() != baseline.image.tobytes()


def test_hebrew_fast_food_length_variation_fits_the_order() -> None:
    """The Hebrew preset uses the same paper-fitting item range as fast food."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food_hebrew())
    assert (config.min_items, config.max_items) == (2, 14)

    short = ReceiptConfig(
        layout=LayoutConfig.fast_food_hebrew(),
        photo=PhotoConfig(enabled=False),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        fast_food=FastFoodConfig(variations=()),
        min_items=2,
        max_items=2,
    )
    receipt = ReceiptGenerator(short).generate(seed=22)
    assert len(receipt.data.items) == 2
    assert receipt.image.height >= round(receipt.image.width * 2.82)
