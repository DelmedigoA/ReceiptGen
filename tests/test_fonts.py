"""Curated English font selection, replay, and glyph coverage."""

from __future__ import annotations

import random
from pathlib import Path

import pytest
from PIL import ImageFont

from receiptgen import FontBook, ReceiptConfig, ReceiptGenerator
from receiptgen.config import FastFoodConfig
from receiptgen.data.fonts import font_choices, missing_glyphs, require_glyph_coverage, select_font
from receiptgen.data.resources import resource_dir
from receiptgen.layout import LayoutConfig, LayoutPreset
from receiptgen.rendering.canvas import Canvas


def test_font_sampling_is_seeded_and_layout_scoped() -> None:
    """Curated English font palettes use a repeatable family-specific sampler."""
    choices = font_choices(LayoutPreset.RESTAURANT)
    assert "noto-sans-mono" in choices
    assert select_font(LayoutPreset.RESTAURANT, "auto", 44) == select_font(
        LayoutPreset.RESTAURANT, "auto", 44
    )
    assert select_font(LayoutPreset.RESTAURANT, "auto", 44) in {
        select_font(LayoutPreset.RESTAURANT, name, 44) for name in choices
    }
    with pytest.raises(ValueError, match="not available"):
        select_font(LayoutPreset.RESTAURANT, "not-a-font", 44)
    with pytest.raises(ValueError, match="no curated fonts"):
        font_choices(LayoutPreset.RETAIL)
    with pytest.raises(ValueError, match="matching layout"):
        ReceiptConfig(layout=LayoutConfig.retail(), restaurant_font="noto-sans-mono")


def test_noto_sans_mono_is_bundled_and_renders_english_receipt(tmp_path: Path) -> None:
    """An explicit bundled family face loads without a system font installation."""
    config = ReceiptConfig(
        layout=LayoutConfig.restaurant(),
        restaurant_font="noto-sans-mono",
    )
    first = ReceiptGenerator(config).generate(seed=47)
    second = ReceiptGenerator(config).generate(seed=47)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data
    path = resource_dir("english") / "fast_food/fonts/NotoSansMono[wdth,wght].ttf"
    assert path.is_file()
    assert first.image.width > 200
    first.save_metadata(tmp_path / "noto.png")
    assert first.settings is not None
    assert first.settings.restaurant_font == "noto-sans-mono"


def test_noto_numeric_glyphs_have_equal_width() -> None:
    """Monospaced numerals keep amount and quantity columns aligned."""
    path = resource_dir("english") / "fast_food/fonts/NotoSansMono[wdth,wght].ttf"
    font = ImageFont.truetype(str(path), 16)
    assert len({font.getlength(str(digit)) for digit in range(10)}) == 1


def test_noto_long_line_fits_without_horizontal_clipping() -> None:
    """The shared canvas fitting logic keeps long text within its column."""
    path = resource_dir("english") / "fast_food/fonts/NotoSansMono[wdth,wght].ttf"
    text = "EXTRAORDINARILY-LONG-FICTIONAL-PRODUCT-NAME"
    canvas = Canvas(width=200, height=200, font_path=path, direction="ltr")
    size = canvas.fit_font_size(text, 16, max_width=200)
    assert canvas._font(size).getlength(text) <= 200


def test_required_english_glyphs_are_reported() -> None:
    """Bundled font coverage accepts the printable English receipt alphabet."""
    path = resource_dir("english") / "fast_food/fonts/NotoSansMono[wdth,wght].ttf"
    sample = "MILK 012345 $ 8.90"
    assert missing_glyphs(path, sample) == ()
    require_glyph_coverage(path, sample)


def test_explicit_font_selection_keeps_seeded_content() -> None:
    """A family font override leaves receipt content reproducible."""
    config = ReceiptConfig(
        layout=LayoutConfig.restaurant(),
        restaurant_font="noto-sans-mono",
    )
    first = ReceiptGenerator(config).generate(seed=19)
    second = ReceiptGenerator(config).generate(seed=19)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_infinite_auto_samples_an_english_font_deterministically() -> None:
    """Infinite layouts choose their font from a seeded stream."""
    config = ReceiptConfig(layout=LayoutConfig.infinite(), infinite_font="auto")
    first = ReceiptGenerator(config).generate(seed=31)
    second = ReceiptGenerator(config).generate(seed=31)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_fast_food_auto_font_and_variations_are_reproducible() -> None:
    """Print-level variations and automatic font selection replay by seed."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        fast_food=FastFoodConfig(font="auto", variations=()),
    )
    first = ReceiptGenerator(config).generate(seed=31)
    second = ReceiptGenerator(config).generate(seed=31)
    assert first.image.tobytes() == second.image.tobytes()
    assert first.data == second.data


def test_font_book_accepts_an_explicit_bundled_path() -> None:
    """Callers can supply a one-font palette without relying on fallback."""
    font = resource_dir("english") / "fast_food/fonts/ShareTechMono-Regular.ttf"
    book = FontBook(paths=(font,))
    assert book.choose(random.Random(2)) == font
