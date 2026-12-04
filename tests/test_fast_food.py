"""Fast-food order receipt layout, pricing, and CLI output."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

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
from receiptgen.cli import main
from receiptgen.config import DEFAULT_FAST_FOOD_VARIATIONS
from receiptgen.generator import _FAST_FOOD_FONT_CANDIDATES


def test_fast_food_defaults_and_photo_are_seeded() -> None:
    """The new preset opts into US content and a reproducible camera pass."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food())
    generator = ReceiptGenerator(config)
    receipt = generator.generate(seed=20)
    repeated = generator.generate(seed=20)

    assert LayoutPreset.FAST_FOOD not in RANDOM_PRESETS
    assert (config.language, config.faker_locale, config.direction) == ("english", "en_US", "ltr")
    assert receipt.layout.sections == FAST_FOOD_SECTIONS
    assert 340 <= receipt.layout.width <= 390
    assert receipt.photo and receipt.noisy and not receipt.rotated
    assert receipt.image.mode == "RGB"
    assert receipt.image.size == (1060, 1484)
    assert receipt.data == repeated.data
    assert receipt.layout == repeated.layout
    assert receipt.image.tobytes() == repeated.image.tobytes()
    assert re.fullmatch(r"[1-9]\d{2}", receipt.data.order_number or "")
    assert receipt.data.order_number != receipt.data.receipt_id
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", receipt.data.date)
    assert re.fullmatch(r"\d{2}:\d{2}:\d{2} [AP]M", receipt.data.time or "")
    assert re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", receipt.data.phone)
    assert receipt.data.payment_method in {"CASH", "VISA", "MASTERCARD", "AMEX", "DEBIT"}


def test_fast_food_combo_charges_reconcile_with_printed_totals() -> None:
    """Combo upgrades add to the subtotal while included modifiers stay blank."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        photo=PhotoConfig(enabled=False),
        fast_food=FastFoodConfig(variations=()),
        vat_rate=0.05,
    )
    receipt = ReceiptGenerator(config).generate(seed=20)
    data = receipt.data
    modifiers = [modifier for item in data.items for modifier in item.modifiers]

    assert receipt.image.mode == "RGB"
    assert receipt.image.width == receipt.layout.width
    assert receipt.image.height >= round(receipt.image.width * 2.82)
    pixels = np.asarray(receipt.image, dtype=np.int16)
    row, column = pixels.shape[:2]
    r, g, b = np.moveaxis(pixels, -1, 0)
    stamps = (r - g > 90) & (g < 80)
    edge_ink = (r - b > 100) & (g > 140)
    show_through = (r >= 215) & (r < 249) & (b - r >= 1)
    assert stamps[: row // 8, :].sum() > 300
    assert edge_ink[row // 8 :, -column // 10 :].sum() > 1000
    assert show_through[row // 4 :, : -column // 10].sum() > 100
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
    assert metadata["layout"]["preset"] == "fast-food"
    assert metadata["photo"] is False
    assert "order_number" in metadata["layout"]["sections"]
    assert metadata["order_number"] != metadata["receipt_id"]
    modifiers = [modifier for item in metadata["items"] for modifier in item.get("modifiers", [])]
    assert any(modifier["total"] is None for modifier in modifiers)
    assert any(modifier["total"] and modifier["total"] > 0 for modifier in modifiers)


def test_photo_noise_scope_preserves_or_changes_tabletop() -> None:
    """Receipt noise leaves exposed wood pixels intact until image noise is selected."""
    from receiptgen.resources import language_dir

    with Image.open(language_dir("english") / "fast_food" / "art" / "tabletop.png") as source:
        wood = source.convert("RGB").crop((0, 0, 100, 100)).tobytes()
    for scope in ("receipt", "image"):
        config = ReceiptConfig(
            layout=LayoutConfig.fast_food(),
            noise=NoiseConfig(scope=scope),
            fast_food=FastFoodConfig(variations=()),
        )
        photo = ReceiptGenerator(config).generate(seed=22)
        assert (photo.image.crop((0, 0, 100, 100)).tobytes() == wood) == (scope == "receipt")


def test_fast_food_appearance_choices_preserve_the_order() -> None:
    """Fixed and seeded appearance options leave the order and layout alone."""
    settings = {
        "layout": LayoutConfig.fast_food(),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        "photo": PhotoConfig(enabled=False),
    }
    baseline = ReceiptGenerator(ReceiptConfig(**settings)).generate(seed=22)
    for style in (
        FastFoodConfig(font="courier"),
        FastFoodConfig(stickers=False),
        FastFoodConfig(edge_print=False),
    ):
        variant = ReceiptGenerator(ReceiptConfig(**settings, fast_food=style)).generate(seed=22)
        assert variant.data == baseline.data
        assert variant.layout == baseline.layout
        assert variant.image.tobytes() != baseline.image.tobytes()

    def generate(feature: str, option: str | bool, seed: int) -> bytes:
        style = FastFoodConfig.model_validate({feature: option})
        generator = ReceiptGenerator(ReceiptConfig(**settings, fast_food=style))
        return generator.generate(seed=seed).image.tobytes()

    for feature, choices in (
        ("font", _FAST_FOOD_FONT_CANDIDATES),
        ("stickers", (False, True)),
        ("edge_print", (False, True)),
    ):
        picked = set()
        for seed in range(32):
            sampled = generate(feature, "auto", seed)
            expected = {generate(feature, choice, seed): choice for choice in choices}
            assert sampled in expected
            picked.add(expected[sampled])
            if len(picked) == len(choices):
                break
        assert picked == set(choices)


def test_fast_food_cli_tabletop_and_item_choices(tmp_path: Path) -> None:
    """The CLI uses the bundled tabletop by default and can select basket size."""
    base = ["--layout", "fast-food", "--seed", "22", "--json", "--quiet", "--no-noise"]
    image = tmp_path / "receipt.jpg"
    sidecar = image.with_suffix(".json")

    assert main([*base, "--out", str(image)]) == 0
    default_pixels = image.read_bytes()
    default_data = sidecar.read_bytes()
    assert main([*base, "--out", str(image), "--background", "light-wood"]) == 0
    assert image.read_bytes() == default_pixels
    assert sidecar.read_bytes() == default_data

    for items, expected in (("1", (1,)), ("16", (16,)), ("3-5", (3, 4, 5))):
        assert main([*base, "--out", str(image), "--no-photo", "--items", items]) == 0
        count = len(json.loads(sidecar.read_bytes())["items"])
        assert count in expected


def test_fast_food_photo_and_print_variations_keep_the_order() -> None:
    """Each appearance option changes pixels while preserving the structured order."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        fast_food=FastFoodConfig(variations=()),
    )
    baseline = ReceiptGenerator(config).generate(seed=22)
    for component in (
        "background",
        "angle",
        "shadow",
        "bend",
        "edge",
        "reverse",
        "columns",
        "pickup-spacing",
    ):
        varied_config = config.model_copy(
            update={"fast_food": FastFoodConfig(variations=(component,))}
        )
        varied = ReceiptGenerator(varied_config).generate(seed=22)
        assert varied.data == baseline.data
        assert varied.layout == baseline.layout
        assert varied.image.tobytes() != baseline.image.tobytes()

    repeated = ReceiptGenerator(varied_config).generate(seed=22)
    assert varied.image.tobytes() == repeated.image.tobytes()


def test_fast_food_length_variation_fits_the_order() -> None:
    """Short paper trims reference padding and explicit item counts still apply."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        photo=PhotoConfig(enabled=False),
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
    assert varied.image.height < baseline.image.height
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
        "photo": PhotoConfig(enabled=False),
    }
    for seed in range(24):
        selected = random.Random(f"{seed}:font").choice(_FAST_FOOD_FONT_CANDIDATES)
        auto = ReceiptGenerator(
            ReceiptConfig(**settings, fast_food=FastFoodConfig(variations=()))
        ).generate(seed=seed)
        explicit = ReceiptGenerator(
            ReceiptConfig(
                **settings,
                fast_food=FastFoodConfig(font=selected, variations=()),
            )
        ).generate(seed=seed)
        assert auto.image.tobytes() == explicit.image.tobytes()


def test_fast_food_stamps_stay_opt_in_and_reproducible() -> None:
    """Stamps are off by default, seeded, and leave the order untouched."""
    from receiptgen import fast_food_art as art

    assert "stamps" not in DEFAULT_FAST_FOOD_VARIATIONS
    settings = {
        "layout": LayoutConfig.fast_food(),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        "photo": PhotoConfig(enabled=False),
        "fast_food": FastFoodConfig(font="share-tech-mono", variations=("stamps",)),
    }
    baseline_settings = {
        **settings,
        "fast_food": FastFoodConfig(font="share-tech-mono", variations=()),
    }
    baseline = ReceiptGenerator(ReceiptConfig(**baseline_settings)).generate(seed=22)
    first = ReceiptGenerator(ReceiptConfig(**settings)).generate(seed=22)
    second = ReceiptGenerator(ReceiptConfig(**settings)).generate(seed=22)

    assert first.data == baseline.data == second.data
    assert first.layout == baseline.layout == second.layout
    assert first.image.tobytes() == second.image.tobytes()
    assert first.image.tobytes() != baseline.image.tobytes()

    calls: list[int] = []
    original = art._random_stamps

    def tracked(*args: object, **kwargs: object) -> None:
        calls.append(1)
        original(*args, **kwargs)  # type: ignore[arg-type]

    art._random_stamps = tracked
    try:
        ReceiptGenerator(ReceiptConfig(**baseline_settings)).generate(seed=22)
    finally:
        art._random_stamps = original
    assert calls == []


def test_fast_food_stamp_layout_keeps_the_pickup_number_clear() -> None:
    """Every stamp count stays above the pickup band with one fully visible."""
    from receiptgen.fast_food_art import _sample_stamp_layout

    width = 380
    counts = set()
    for seed in range(400):
        stamps = _sample_stamp_layout(seed, width)
        counts.add(len(stamps))
        assert 1 <= len(stamps) <= 4
        assert any(int(stamp["y"]) >= 0 for stamp in stamps)
        for stamp in stamps:
            bottom = int(stamp["y"]) + round(int(stamp["size"]) * 1.18)
            assert bottom <= round(width * 0.335)
            assert int(stamp["x"]) + int(stamp["size"]) <= width

    assert {1, 2, 3, 4} <= counts


def test_fast_food_bend_surface_is_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only the bend variation uses the surface warp; other paths stay unchanged."""
    from receiptgen import photo

    calls: list[int] = []
    original = photo._bend_surface

    def spy(*args: object, **kwargs: object) -> tuple[Image.Image, Image.Image]:
        calls.append(1)
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(photo, "_bend_surface", spy)
    base = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        photo=PhotoConfig(scale=1.0),
        fast_food=FastFoodConfig(variations=()),
    )

    ReceiptGenerator(base).generate(seed=20)
    assert calls == []

    varied = base.model_copy(update={"fast_food": FastFoodConfig(variations=("bend",))})
    receipt = ReceiptGenerator(varied).generate(seed=20)

    assert calls
    assert receipt.image.mode == "RGB"
