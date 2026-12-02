"""Seeded sampling, rendering, and CLI behavior for infinite receipts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from receiptgen import (
    RANDOM_PRESETS,
    InfiniteLayout,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen.cli import main


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_infinite_layout_language_pin_and_seed_replay(language: str) -> None:
    """A pinned language yields a concrete, repeatable design and receipt."""
    config = ReceiptConfig(
        layout=LayoutConfig.infinite(language=language),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    generator = ReceiptGenerator(config)

    first_layout = generator.sample_layout(seed=28)
    repeated_layout = generator.sample_layout(seed=28)
    assert isinstance(first_layout, InfiniteLayout)
    assert first_layout == repeated_layout
    assert first_layout.language == language

    first = generator.generate(seed=28, layout=first_layout)
    repeated = generator.generate(seed=28, layout=repeated_layout)
    assert first.data == repeated.data
    assert first.image.tobytes() == repeated.image.tobytes()
    assert first.layout == repeated.layout
    assert first.image.getbbox() is not None
    assert first.image.width == first.layout.width
    subtotal_cents = sum(round(item.total * 100) for item in first.data.items)
    subtotal_cents += sum(
        round(modifier.total * 100)
        for item in first.data.items
        for modifier in item.modifiers
        if modifier.total is not None
    )
    assert round(first.data.subtotal * 100) == subtotal_cents
    assert first.data.total == round(first.data.subtotal + first.data.vat, 2)


def test_infinite_default_covers_supported_transaction_languages() -> None:
    """A broad deterministic batch samples each supported transaction and language pair."""
    config = ReceiptConfig(layout=LayoutConfig.infinite())
    generator = ReceiptGenerator(config)

    pairs = {
        (
            generator.sample_layout(seed=seed).transaction_preset,
            generator.sample_layout(seed=seed).language,
        )
        for seed in range(512)
    }

    assert pairs == {
        (LayoutPreset.LEGACY, "hebrew"),
        (LayoutPreset.CLASSIC, "hebrew"),
        (LayoutPreset.THERMAL, "english"),
        (LayoutPreset.FAST_FOOD, "english"),
        (LayoutPreset.FAST_FOOD_HEBREW, "hebrew"),
        (LayoutPreset.RESTAURANT, "english"),
        (LayoutPreset.PRODUCE, "english"),
    }
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)


def test_infinite_sampling_varies_visual_components() -> None:
    """A fixed batch explores several component combinations."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
    layouts = [generator.sample_layout(seed=seed) for seed in range(64)]

    assert len({layout.header_style for layout in layouts}) > 1
    assert len({layout.items_style for layout in layouts}) > 1
    assert len({layout.totals_style for layout in layouts}) > 1
    assert len({layout.spacing for layout in layouts}) > 1
    assert len({layout.rule_style for layout in layouts}) > 1
    assert len({layout.font_index for layout in layouts}) > 1


def test_infinite_width_range_respects_a_fixed_text_size() -> None:
    """A compatible fixed text size fits every sampled width."""
    layout = LayoutConfig.infinite()
    generator = ReceiptGenerator(ReceiptConfig(layout=layout, text_size=40))

    for seed in range(32):
        design = generator.sample_layout(seed=seed)
        assert design.text_size == 40
        assert 400 <= design.width <= 448

    with pytest.raises(ValueError, match="text size is too large"):
        ReceiptConfig(layout=layout, width=300, text_size=40)


def test_infinite_sections_keep_required_order_and_optional_presence() -> None:
    """Sampled designs always include core sections and gate transaction sections."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
    optional_section_sets: set[tuple[str, ...]] = set()

    for seed in range(64):
        layout = generator.sample_layout(seed=seed)
        section_names = tuple(section.value for section in layout.sections)
        assert "store" in section_names
        assert "items" in section_names
        assert "summary" in section_names
        assert section_names.index("store") < section_names.index("items")
        assert section_names.index("items") < section_names.index("summary")
        assert 300 <= layout.width <= 448
        assert layout.text_size >= 6
        if layout.transaction_preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
            assert "order_number" in section_names
        if layout.transaction_preset is LayoutPreset.RESTAURANT and "gratuity" in section_names:
            assert "payment" in section_names
        optional_section_sets.add(section_names)

    assert len(optional_section_sets) >= 8


def test_infinite_layout_reuse_keeps_design_and_changes_transaction() -> None:
    """A serialized sampled layout keeps its choices while new seeds build new orders."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite(language="english")))
    sampled = generator.sample_layout(seed=13)
    restored = InfiniteLayout.model_validate(sampled.model_dump(mode="json"))

    first = generator.generate(seed=14, layout=restored)
    second = generator.generate(seed=15, layout=restored)
    assert first.layout == second.layout == restored
    assert first.data != second.data
    assert first.layout.sections == second.layout.sections
    assert first.layout.header_style == second.layout.header_style
    assert first.layout.items_style == second.layout.items_style
    assert first.layout.totals_style == second.layout.totals_style


def test_infinite_sidecar_replays_the_complete_receipt(tmp_path: Path) -> None:
    """Saved settings, seed, and concrete layout reproduce image and transaction."""
    config = ReceiptConfig(
        layout=LayoutConfig.infinite(language="english"),
        min_items=4,
        max_items=6,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    generator = ReceiptGenerator(config)
    layout = generator.sample_layout(seed=37)
    original = generator.generate(seed=37, layout=layout)
    image_path = tmp_path / "infinite.png"
    original.save(image_path)
    original.save_metadata(image_path)

    payload = json.loads(image_path.with_suffix(".json").read_text(encoding="utf-8"))
    saved_config = ReceiptConfig.model_validate(payload["settings"])
    saved_layout = InfiniteLayout.model_validate(payload["layout"])
    replayed = ReceiptGenerator(saved_config).generate(
        seed=payload["seed"],
        layout=saved_layout,
    )

    assert replayed.image.tobytes() == original.image.tobytes()
    assert replayed.data.as_dict() == original.data.as_dict()


def test_infinite_produce_and_restaurant_settlements_reconcile() -> None:
    """Produce cash and restaurant balance/tip fields agree with receipt totals."""
    generator = ReceiptGenerator(
        ReceiptConfig(
            layout=LayoutConfig.infinite(),
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
        )
    )

    restaurant = generator.generate(seed=0)
    assert restaurant.layout.transaction_preset is LayoutPreset.RESTAURANT
    assert restaurant.data.restaurant is not None
    assert restaurant.data.payment_method is None
    for suggestion in restaurant.data.restaurant.suggested_gratuity:
        expected_tip = round(restaurant.data.subtotal * suggestion.rate / 100, 2)
        assert suggestion.tip == expected_tip
        assert suggestion.total == round(restaurant.data.total + suggestion.tip, 2)

    produce = generator.generate(seed=1)
    assert produce.layout.transaction_preset is LayoutPreset.PRODUCE
    assert produce.data.produce is not None
    expected_item_count = sum(
        1 if item.weighed else int(item.quantity) for item in produce.data.items
    )
    assert produce.data.produce.item_count == expected_item_count
    assert round(produce.data.produce.cash_tendered * 100) >= round(produce.data.total * 100)
    expected_change = round(produce.data.produce.cash_tendered - produce.data.total, 2)
    assert produce.data.produce.change == expected_change


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_infinite_cli_can_pin_language_and_writes_concrete_design(
    language: str, tmp_path: Path
) -> None:
    """The public CLI accepts infinite with a language pin and saves design metadata."""
    target = tmp_path / "receipt.png"
    assert (
        main(
            [
                "--layout",
                "infinite",
                "--language",
                language,
                "--seed",
                "24",
                "--no-noise",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )

    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "infinite"
    assert payload["layout"]["language"] == language
    assert payload["layout"]["transaction_preset"] != "infinite"


def test_infinite_cli_default_mixes_languages(tmp_path: Path) -> None:
    """A seeded default batch includes both languages and records each choice."""
    output = tmp_path / "batch"
    assert (
        main(
            [
                "--layout",
                "infinite",
                "--seed",
                "0",
                "--count",
                "32",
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

    languages = {
        json.loads(path.read_text(encoding="utf-8"))["layout"]["language"]
        for path in output.glob("*.json")
    }
    assert languages == {"english", "hebrew"}


@pytest.mark.parametrize(
    "arguments",
    [
        ["--language", "english", "--layout", "classic"],
        ["--layout", "infinite", "--shuffle-sections", "1"],
        ["--layout", "infinite", "--width", "250"],
        ["--layout", "infinite", "--fast-food-font", "courier"],
        ["--layout", "infinite", "--background", "light-wood"],
        ["--layout", "infinite", "--photo"],
        ["--layout", "infinite", "--semantic", "--profile", "market-1"],
    ],
)
def test_infinite_cli_rejects_incompatible_options(arguments: list[str], tmp_path: Path) -> None:
    """Options that bypass seeded compatible section/layout choices fail clearly."""
    with pytest.raises(SystemExit) as error:
        main([*arguments, "--quiet", "-o", str(tmp_path / "receipt.png")])

    assert error.value.code == 2
    assert not (tmp_path / "receipt.png").exists()
