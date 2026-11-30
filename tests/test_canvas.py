"""Canvas geometry: anchors, cursor flow, growth, cropping, barcode, rules."""

from __future__ import annotations

import pytest
from PIL import features

from receiptgen.assets import FontBook
from receiptgen.canvas import Canvas

FONT = FontBook.load().paths[0]


def make_canvas(**overrides) -> Canvas:
    options = {"width": 300, "font_path": FONT, "height": 400}
    options.update(overrides)
    return Canvas(**options)


def dark_pixels(image) -> int:
    """Count ink pixels in a grayscale image."""
    return sum(image.histogram()[:128])


def test_rtl_without_raqm_fails_with_guidance(monkeypatch) -> None:
    monkeypatch.setattr(features, "check", lambda feature: False)
    with pytest.raises(RuntimeError, match="Raqm"):
        make_canvas(direction="rtl")


def test_right_anchor_ends_at_x() -> None:
    canvas = make_canvas()
    box = canvas.text("אבג", size=24, x=250, anchor="ra")
    assert box[0] > 50
    assert box[2] <= 250


def test_left_and_centre_anchors() -> None:
    canvas = make_canvas()
    left = canvas.text("שלום", size=20, x=30, anchor="la")
    assert left[0] >= 29

    centre = canvas.text("שלום", size=20, x=150, anchor="ma")
    assert centre[0] < 150 < centre[2]


def test_cursor_advances_and_explicit_y_leaves_it_alone() -> None:
    canvas = make_canvas()
    start = canvas.y
    canvas.text("שורה", size=20)
    assert canvas.y > start

    held = canvas.y
    canvas.text("עוד", size=20, y=held)
    assert canvas.y == held


def test_canvas_grows_instead_of_clipping() -> None:
    canvas = make_canvas(height=80)
    for _ in range(40):
        canvas.text("שורה", size=14)
    assert canvas.image.height > 80
    assert dark_pixels(canvas.image) > 0


def test_crop_trims_to_content_but_keeps_minimum() -> None:
    canvas = make_canvas(height=900)
    canvas.text("קצר", size=20)
    cropped = canvas.crop(min_height=260)
    assert cropped.size == (300, 260)

    for _ in range(40):
        canvas.text("שורה", size=20)
    taller = canvas.crop(min_height=260)
    assert 260 < taller.height <= canvas.image.height


def test_rule_draws_ink() -> None:
    canvas = make_canvas()
    before = dark_pixels(canvas.image)
    canvas.rule(dashed=True)
    assert dark_pixels(canvas.image) > before


def test_barcode_is_rendered_without_touching_disk(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    canvas = make_canvas(width=400)
    before = dark_pixels(canvas.image)
    height = canvas.barcode("1234567890123456")
    assert height > 0
    assert dark_pixels(canvas.image) > before
    assert list(tmp_path.iterdir()) == []
