"""Curated font selection, replay, and Unicode coverage checks."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import ImageFont

from receiptgen.canvas import Canvas
from receiptgen.config import (
    FastFoodConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    RotationConfig,
)
from receiptgen.fonts import font_choices, missing_glyphs, require_glyph_coverage, select_font
from receiptgen.generator import ReceiptGenerator
from receiptgen.layout import LayoutConfig, LayoutPreset
from receiptgen.resources import language_dir


def test_opt_in_font_sampling_is_seeded_and_layout_scoped() -> None:
    """Each family has a reproducible pool that only includes matching scripts."""
    english = font_choices(LayoutPreset.THERMAL, "english")
    assert "noto-sans-mono" in english
    assert select_font(LayoutPreset.THERMAL, "english", "auto", 44) == select_font(
        LayoutPreset.THERMAL, "english", "auto", 44
    )
    assert select_font(LayoutPreset.THERMAL, "english", "auto", 44) in {
        select_font(LayoutPreset.THERMAL, "english", name, 44) for name in english
    }
    with pytest.raises(ValueError, match="not available"):
        select_font(LayoutPreset.THERMAL, "english", "not-a-font", 44)
    with pytest.raises(ValueError, match="no curated fonts"):
        font_choices(LayoutPreset.CLASSIC, "hebrew")
    with pytest.raises(ValueError, match="matching layout"):
        ReceiptConfig(layout=LayoutConfig.thermal(), classic_font="noto-sans-mono")


def test_noto_sans_mono_is_bundled_and_renders_english_receipt(tmp_path: Path) -> None:
    """An explicit bundled face loads without a system font installation."""
    config = ReceiptConfig(
        layout=LayoutConfig.thermal(),
        language="english",
        faker_locale="en_US",
        direction="ltr",
        thermal_font="noto-sans-mono",
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    first = ReceiptGenerator(config).generate(seed=47)
    second = ReceiptGenerator(config).generate(seed=47)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data
    assert (
        language_dir("english") / "fast_food" / "fonts" / "NotoSansMono[wdth,wght].ttf"
    ).is_file()
    assert first.image.width > 200
    first.save_metadata(tmp_path / "noto.png")
    assert first.settings is not None
    assert first.settings.thermal_font == "noto-sans-mono"


def test_noto_numeric_glyphs_have_equal_width() -> None:
    """Monospaced numerals keep amount and quantity columns aligned."""
    path = language_dir("english") / "fast_food" / "fonts" / "NotoSansMono[wdth,wght].ttf"
    font = ImageFont.truetype(str(path), 16)
    assert len({font.getlength(str(digit)) for digit in range(10)}) == 1


def test_noto_long_line_fits_without_horizontal_clipping() -> None:
    """The shared canvas fitting logic keeps long text within its column."""
    path = language_dir("english") / "fast_food" / "fonts" / "NotoSansMono[wdth,wght].ttf"
    text = "EXTRAORDINARILY-LONG-FICTIONAL-PRODUCT-NAME"
    canvas = Canvas(width=200, height=200, font_path=path, direction="ltr")
    size = canvas.fit_font_size(text, 16, max_width=200)
    assert canvas._font(size).getlength(text) <= 200


def test_missing_glyphs_are_reported() -> None:
    """Fonts lacking required script glyphs fail visibly before drawing text."""
    path = language_dir("english") / "fast_food" / "fonts" / "NotoSansMono[wdth,wght].ttf"
    assert missing_glyphs(path, "MILK 012345 $ 8.90") == ()
    assert missing_glyphs(path, "חלב") == ("ח", "ל", "ב")
    with pytest.raises(ValueError, match="lacks glyph coverage"):
        require_glyph_coverage(path, "חלב")


def test_explicit_font_selection_does_not_change_random_streams() -> None:
    """A layout font override leaves its receipt content seed reproducible."""
    config = ReceiptConfig(
        layout=LayoutConfig.classic(),
        language="english",
        faker_locale="en_US",
        direction="ltr",
        classic_font="noto-sans-mono",
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    first = ReceiptGenerator(config).generate(seed=19)
    second = ReceiptGenerator(config).generate(seed=19)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_infinite_auto_keeps_existing_hebrew_font_selection() -> None:
    """English auto sampling leaves Hebrew infinite layouts unchanged."""
    defaults = ReceiptConfig(
        layout=LayoutConfig.infinite(language="hebrew"),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    auto = defaults.model_copy(update={"infinite_font": "auto"})
    first = ReceiptGenerator(defaults).generate(seed=19)
    second = ReceiptGenerator(auto).generate(seed=19)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_infinite_auto_samples_english_font_deterministically() -> None:
    """English infinite layouts use their seed-derived font stream."""
    config = ReceiptConfig(
        layout=LayoutConfig.infinite(language="english"),
        infinite_font="auto",
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    first = ReceiptGenerator(config).generate(seed=31)
    second = ReceiptGenerator(config).generate(seed=31)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_fast_food_diverse_pool_is_opt_in_and_reproducible() -> None:
    """The expanded fast-food candidate pool is only used when requested."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        fast_food=FastFoodConfig(font="diverse", variations=()),
        photo=PhotoConfig(enabled=False),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    first = ReceiptGenerator(config).generate(seed=31)
    second = ReceiptGenerator(config).generate(seed=31)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_infinite_explicit_english_font_requires_language_pin() -> None:
    """An English face is rejected for a mixed-language infinite design."""
    with pytest.raises(ValueError, match="infinite_language='english'"):
        ReceiptConfig(layout=LayoutConfig.infinite(), infinite_font="noto-sans-mono")
