"""Seeded sampling, rendering, and CLI behavior for infinite receipts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from receiptgen import (
    InfiniteLayout,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen.cli import main


def test_infinite_layout_seed_replay() -> None:
    """A sampled design and its receipt replay from the same seed."""
    config = ReceiptConfig(
        layout=LayoutConfig.infinite(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    generator = ReceiptGenerator(config)

    first_layout = generator.sample_layout(seed=28)
    repeated_layout = generator.sample_layout(seed=28)
    assert isinstance(first_layout, InfiniteLayout)
    assert first_layout == repeated_layout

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
    assert not first.noisy and not first.rotated


def test_infinite_samples_all_supported_transaction_families() -> None:
    """The meta-layout samples the three supported semantic transaction families."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
    families = {generator.sample_layout(seed=seed).transaction_preset for seed in range(512)}

    assert families == {
        LayoutPreset.FAST_FOOD,
        LayoutPreset.RESTAURANT,
        LayoutPreset.PRODUCE,
    }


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
    """Sampled designs include required sections and compatible family details."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
    optional_section_sets: set[tuple[str, ...]] = set()

    for seed in range(64):
        layout = generator.sample_layout(seed=seed)
        section_names = tuple(section.value for section in layout.sections)
        assert {"store", "date", "receipt_id", "items", "summary", "payment"} <= set(section_names)
        assert section_names.index("store") < section_names.index("items")
        assert section_names.index("items") < section_names.index("summary")
        assert 300 <= layout.width <= 448
        assert layout.text_size >= 6
        if layout.transaction_preset is LayoutPreset.FAST_FOOD:
            assert "order_number" in section_names
        if layout.transaction_preset is LayoutPreset.RESTAURANT:
            assert "details" in section_names
        if "gratuity" in section_names:
            assert layout.transaction_preset is LayoutPreset.RESTAURANT
        optional_section_sets.add(section_names)

    assert len(optional_section_sets) >= 8


def test_infinite_layout_reuse_keeps_design_and_changes_transaction() -> None:
    """A serialized sampled layout keeps its choices while new seeds build new orders."""
    generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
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
        layout=LayoutConfig.infinite(),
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
    replayed = ReceiptGenerator(saved_config).generate(seed=payload["seed"], layout=saved_layout)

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

    restaurant_layout = next(
        layout
        for sample_seed in range(100)
        if (layout := generator.sample_layout(seed=sample_seed)).transaction_preset
        is LayoutPreset.RESTAURANT
    )
    restaurant = generator.generate(seed=0, layout=restaurant_layout)
    assert restaurant.data.restaurant is not None
    assert restaurant.data.payment_method is None
    for suggestion in restaurant.data.restaurant.suggested_gratuity:
        expected_tip = round(restaurant.data.subtotal * suggestion.rate / 100, 2)
        assert suggestion.tip == expected_tip
        assert suggestion.total == round(restaurant.data.total + suggestion.tip, 2)

    produce_layout = next(
        layout
        for sample_seed in range(100)
        if (layout := generator.sample_layout(seed=sample_seed)).transaction_preset
        is LayoutPreset.PRODUCE
    )
    produce = generator.generate(seed=1, layout=produce_layout)
    assert produce.data.produce is not None
    expected_item_count = sum(
        1 if item.weighed else int(item.quantity) for item in produce.data.items
    )
    assert produce.data.produce.item_count == expected_item_count
    assert round(produce.data.produce.cash_tendered * 100) >= round(produce.data.total * 100)
    expected_change = round(produce.data.produce.cash_tendered - produce.data.total, 2)
    assert produce.data.produce.change == expected_change


def test_infinite_cli_writes_concrete_design(tmp_path: Path) -> None:
    """The public CLI saves an infinite receipt and its sampled design metadata."""
    target = tmp_path / "receipt.png"
    assert (
        main(
            [
                "--layout",
                "infinite",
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
    assert payload["layout"]["transaction_preset"] in {
        "fast-food",
        "restaurant",
        "produce",
    }


@pytest.mark.parametrize(
    "arguments",
    [
        ["--layout", "infinite", "--shuffle-sections", "1"],
        ["--layout", "infinite", "--width", "250"],
        ["--layout", "infinite", "--fast-food-font", "courier"],
        ["--layout", "infinite", "--semantic", "--profile", "market-1"],
    ],
)
def test_infinite_cli_rejects_incompatible_options(arguments: list[str], tmp_path: Path) -> None:
    """Options that bypass compatible section/layout choices fail clearly."""
    with pytest.raises(SystemExit) as error:
        main([*arguments, "--quiet", "-o", str(tmp_path / "receipt.png")])

    assert error.value.code == 2
    assert not (tmp_path / "receipt.png").exists()
