"""Layout sampling, presets, and section customization."""

from __future__ import annotations

import random

import pytest
from pydantic import ValidationError

from receiptgen import (
    CLASSIC_SECTIONS,
    LEGACY_SECTIONS,
    IntRange,
    Layout,
    LayoutConfig,
    LayoutPreset,
    Section,
)


def test_int_range_samples_inclusively() -> None:
    """Ranges validate order and sample only within their bounds."""
    value_range = IntRange(minimum=3, maximum=5)

    assert {value_range.sample(random.Random(seed)) for seed in range(20)} == {3, 4, 5}
    assert IntRange.exact(7).sample(random.Random(0)) == 7
    with pytest.raises(ValidationError, match="maximum"):
        IntRange(minimum=5, maximum=3)


def test_default_sampling_chooses_a_realistic_preset() -> None:
    """Default layouts vary geometry but stay within realistic bounds."""
    config = LayoutConfig()

    layouts = [config.sample(random.Random(seed)) for seed in range(12)]

    assert {layout.preset for layout in layouts} == {
        LayoutPreset.LEGACY,
        LayoutPreset.CLASSIC,
    }
    assert all(350 <= layout.width <= 448 for layout in layouts)
    assert all(800 <= layout.height <= 1100 for layout in layouts)
    assert all(10 <= layout.text_size <= 14 for layout in layouts)


def test_legacy_preset_uses_original_ranges_and_sections() -> None:
    """The legacy preset matches the notebook's page and section defaults."""
    layout = LayoutConfig.legacy().sample(random.Random(1))

    assert layout.preset is LayoutPreset.LEGACY
    assert 350 <= layout.width <= 400
    assert 800 <= layout.height <= 1000
    assert 10 <= layout.text_size <= 13
    assert layout.sections == LEGACY_SECTIONS


def test_classic_preset_is_fixed_and_uses_classic_sections() -> None:
    """The classic preset preserves the single-receipt layout."""
    layout = LayoutConfig.classic().sample(random.Random(1))

    assert layout.preset is LayoutPreset.CLASSIC
    assert (layout.width, layout.height, layout.text_size) == (448, 888, 14)
    assert layout.sections == CLASSIC_SECTIONS


def test_custom_ranges_and_sections_are_respected() -> None:
    """Callers can choose exact geometry and a custom section pipeline."""
    sections = (Section.DATE, Section.ITEMS, Section.SUMMARY)
    config = LayoutConfig(
        preset=LayoutPreset.LEGACY,
        width=IntRange.exact(360),
        height=IntRange(minimum=700, maximum=720),
        text_size_divisor=IntRange.exact(30),
        sections=sections,
    )

    layout = config.sample(random.Random(2))

    assert layout.width == 360
    assert 700 <= layout.height <= 720
    assert layout.text_size == 12
    assert layout.sections == sections


def test_section_shuffling_is_opt_in() -> None:
    """Shuffling keeps the same sections but changes their order."""
    config = LayoutConfig(
        preset=LayoutPreset.LEGACY,
        shuffle_probability=1.0,
    )

    layout = config.sample(random.Random(0))

    assert set(layout.sections) == set(LEGACY_SECTIONS)
    assert layout.sections != LEGACY_SECTIONS


def test_sections_can_be_omitted() -> None:
    """An inclusion probability of zero produces a blank page layout."""
    layout = LayoutConfig(include_probability=0.0).sample(random.Random(0))

    assert layout.sections == ()


def test_invalid_section_overrides_are_rejected() -> None:
    """Empty or duplicate custom pipelines fail at configuration time."""
    with pytest.raises(ValidationError, match="at least one"):
        LayoutConfig(sections=())
    with pytest.raises(ValidationError, match="unique"):
        LayoutConfig(sections=(Section.ITEMS, Section.ITEMS))
    with pytest.raises(ValidationError, match="divisor"):
        LayoutConfig(text_size_divisor=IntRange.exact(5))


def test_layout_rejects_unusable_geometry() -> None:
    """Concrete layouts cannot have a canvas below the supported minimum."""
    with pytest.raises(ValidationError):
        Layout(
            preset=LayoutPreset.CLASSIC,
            width=100,
            height=800,
            text_size=12,
            sections=CLASSIC_SECTIONS,
        )
