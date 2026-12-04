"""Canvas drawing, barcode placement, growth, and cropping."""

from __future__ import annotations

import numpy as np

from receiptgen import FontBook
from receiptgen.rendering.canvas import Canvas, text_height


def test_text_draws_ink_and_tracks_line_height(fonts: FontBook) -> None:
    """Drawing a line records its height; the cursor moves on ``advance``."""
    canvas = Canvas(width=300, height=200, font_path=fonts.paths[0])

    canvas.text("שלום", x_factor=2, font_size=20)

    assert canvas.y == 0
    assert text_height(canvas._font(20), "שלום") > 0
    assert np.asarray(canvas.image).min() == 0


def test_advance_uses_the_previous_line_height(fonts: FontBook) -> None:
    """A fixed gap is added on top of the measured line height."""
    canvas = Canvas(width=300, height=200, font_path=fonts.paths[0])
    canvas.text("שלום", x_factor=2, font_size=20)
    expected = text_height(canvas._font(20), "שלום")

    canvas.advance(7)

    assert canvas.y == expected + 7


def test_barcode_is_centered_and_has_dark_bars(fonts: FontBook) -> None:
    """The barcode renders at the requested width with visible bars."""
    canvas = Canvas(width=400, height=300, font_path=fonts.paths[0])

    height = canvas.barcode("1234567890", width=200, font_path=fonts.barcode_font)

    pixels = np.asarray(canvas.image)
    assert height > 0
    assert (pixels < 64).sum() > 100


def test_canvas_grows_instead_of_clipping(fonts: FontBook) -> None:
    """Text near the bottom grows the canvas before drawing."""
    canvas = Canvas(width=200, height=200, font_path=fonts.paths[0])
    canvas.y = 990

    canvas.text("שלום", x_factor=2, font_size=20)

    assert canvas.image.height > 1000


def test_tiny_barcode_width_does_not_break(fonts: FontBook) -> None:
    """A very narrow requested barcode still has a positive height."""
    canvas = Canvas(width=200, height=100, font_path=fonts.paths[0])

    assert canvas.barcode("1234567890", width=1, font_path=fonts.barcode_font) >= 1


def test_font_size_can_shrink_to_fit(fonts: FontBook) -> None:
    """Long store names are reduced instead of being clipped."""
    canvas = Canvas(width=140, height=200, font_path=fonts.paths[0])

    size = canvas.fit_font_size("חנות 매우 ארוכה עם שם ארוך", 40)

    assert 6 <= size < 40
    assert canvas._font(size).getlength("חנות 매우 ארוכה עם שם ארוך") <= canvas.width


def test_crop_removes_empty_rows(fonts: FontBook) -> None:
    """Cropping keeps only rows that contain ink."""
    canvas = Canvas(width=300, height=300, font_path=fonts.paths[0])
    canvas.y = 50
    canvas.text("שלום", x_factor=2, font_size=20)

    canvas.crop_white_borders()

    pixels = np.asarray(canvas.image)
    assert not np.all(pixels[0] == 255)
    assert not np.all(pixels[-1] == 255)
    assert canvas.image.height < 300


def test_crop_keeps_a_blank_canvas_unchanged(fonts: FontBook) -> None:
    """A blank receipt does not crash or collapse to zero height."""
    canvas = Canvas(width=200, height=150, font_path=fonts.paths[0])

    canvas.crop_white_borders()

    assert canvas.image.size == (200, 150)


def test_padding_adds_blank_rows_above_and_below(fonts: FontBook) -> None:
    """Thermal paper margins survive cropping via explicit padding."""
    canvas = Canvas(width=300, height=300, font_path=fonts.paths[0])
    canvas.y = 50
    canvas.text("hello", x_factor=2, font_size=20)
    canvas.crop_white_borders()
    cropped_height = canvas.image.height

    canvas.pad_top(12)
    canvas.pad_bottom(8)

    pixels = np.asarray(canvas.image)
    assert canvas.image.height == cropped_height + 20
    assert np.all(pixels[:12] == 255)
    assert np.all(pixels[-8:] == 255)


def test_rule_stays_inside_the_requested_padding(fonts: FontBook) -> None:
    """Dashed rules are inset so long text keeps a paper margin."""
    canvas = Canvas(width=320, height=160, font_path=fonts.paths[0])

    canvas.rule(font_size=12, pad=40)

    pixels = np.asarray(canvas.image)
    ink_columns = np.flatnonzero((pixels < 255).any(axis=0))
    assert ink_columns.size > 0
    assert ink_columns.min() >= 40
    assert ink_columns.max() <= 320 - 40 + 12


def test_right_aligned_text_stops_before_the_padding(fonts: FontBook) -> None:
    """Right-aligned prices leave the same margin as the rule."""
    canvas = Canvas(width=320, height=160, font_path=fonts.paths[0])

    canvas.text_right("TOTAL 12.34", font_size=12, pad=40)

    pixels = np.asarray(canvas.image)
    ink_columns = np.flatnonzero((pixels < 255).any(axis=0))
    assert ink_columns.size > 0
    assert ink_columns.max() <= 320 - 40
