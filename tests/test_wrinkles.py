"""Paper wrinkles stay seeded, bounded, and independent from the backdrop."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from receiptgen.rendering.wrinkles import apply_wrinkles


def test_wrinkles_are_repeatable_and_keep_the_document_shape() -> None:
    """A seed repeats the same paper finish without changing its mode or size."""
    source = Image.new("L", (240, 420), 255)
    ImageDraw.Draw(source).text((35, 120), "SAMPLE RECEIPT", fill=0)

    first = apply_wrinkles(source, seed=7)
    second = apply_wrinkles(source, seed=7)

    assert first.mode == source.mode
    assert first.size == source.size
    assert np.array_equal(np.asarray(first), np.asarray(second))
    assert not np.array_equal(np.asarray(first), np.asarray(source))
    assert not np.array_equal(np.asarray(first)[:, 150:], np.asarray(source)[:, 150:])


def test_wrinkles_leave_a_blank_page_untouched() -> None:
    """A blank canvas receives no artificial paper folds."""
    source = Image.new("L", (240, 420), 255)

    assert apply_wrinkles(source, seed=7) is source
