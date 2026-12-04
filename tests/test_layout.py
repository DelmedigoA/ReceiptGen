"""Layout registry, seeded sampling, and section customization."""

from __future__ import annotations

import random

import pytest
from pydantic import ValidationError

from receiptgen import RANDOM_PRESETS, IntRange, Layout, LayoutConfig, LayoutPreset, Section


def test_int_range_samples_inclusively() -> None:
    """Ranges validate order and sample only within their bounds."""
    value_range = IntRange(minimum=3, maximum=5)
    assert {value_range.sample(random.Random(seed)) for seed in range(20)} == {3, 4, 5}
    assert IntRange.exact(7).sample(random.Random(0)) == 7
    with pytest.raises(ValidationError, match="maximum"):
        IntRange(minimum=5, maximum=3)


def test_random_sampler_uses_the_supported_layout_registry() -> None:
    """Default layouts select supported families but keep the meta-layout opt-in."""
    expected = tuple(preset for preset in LayoutPreset if preset is not LayoutPreset.INFINITE)
    assert expected == RANDOM_PRESETS

    config = LayoutConfig()
    layouts = [config.sample(random.Random(seed)) for seed in range(100)]
    assert {layout.preset for layout in layouts} <= set(RANDOM_PRESETS)
    assert all(layout.width >= 200 and layout.height >= 200 for layout in layouts)
    assert len({layout.preset for layout in layouts}) > 10


def test_infinite_layout_is_explicit() -> None:
    """Infinite has its own compatible sampler and does not enter random defaults."""
    layout = LayoutConfig.infinite().sample(random.Random(11))
    assert layout.preset is LayoutPreset.INFINITE
    assert layout.preset not in RANDOM_PRESETS


def test_custom_ranges_and_sections_are_respected() -> None:
    """Callers can choose exact geometry and a custom section pipeline."""
    sections = (Section.DATE, Section.ITEMS, Section.SUMMARY)
    config = LayoutConfig(
        preset=LayoutPreset.RETAIL,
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
    sections = (Section.STORE, Section.DATE, Section.ITEMS, Section.SUMMARY)
    baseline = LayoutConfig(preset=LayoutPreset.RETAIL, sections=sections).sample(random.Random(0))
    shuffled = LayoutConfig(
        preset=LayoutPreset.RETAIL,
        sections=sections,
        shuffle_probability=1.0,
    ).sample(random.Random(0))
    assert set(shuffled.sections) == set(baseline.sections)
    assert shuffled.sections != baseline.sections


def test_sections_can_be_omitted() -> None:
    """An inclusion probability of zero produces a blank page layout."""
    layout = LayoutConfig(preset=LayoutPreset.RETAIL, include_probability=0.0).sample(
        random.Random(0)
    )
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
            preset=LayoutPreset.RETAIL,
            width=100,
            height=800,
            text_size=12,
            sections=(Section.ITEMS,),
        )
