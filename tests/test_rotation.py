"""2D rotation, perspective tilt, and generator wiring."""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image, ImageDraw

from receiptgen import (
    Catalog,
    FontBook,
    LayoutConfig,
    NoiseConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen.rendering.rotation import apply_rotation


def _sample_receipt() -> Image.Image:
    """Return a small receipt-like image with high-contrast content."""
    image = Image.new("L", (240, 360), 255)
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 220, 80), fill=0)
    for y in range(120, 320, 24):
        draw.line((20, y, 220, y), fill=0, width=2)
    return image


def test_disabled_rotation_returns_the_original() -> None:
    """Disabling rotation is a true no-op."""
    image = _sample_receipt()

    assert apply_rotation(image, RotationConfig(enabled=False)) is image


def test_zero_effects_return_the_original() -> None:
    """Zero angle and zero perspective leave the image untouched."""
    image = _sample_receipt()
    config = RotationConfig(max_angle=0.0, max_perspective=0.0)

    assert apply_rotation(image, config, seed=1) is image


def test_2d_rotation_expands_the_canvas_and_is_seeded() -> None:
    """In-plane rotation adds scan margins and repeats for the same seed."""
    image = _sample_receipt()
    config = RotationConfig(enabled=True, max_angle=5.0, max_perspective=0.0)

    first = apply_rotation(image, config, seed=2)
    second = apply_rotation(image, config, seed=2)

    assert first.size != image.size
    assert first.mode == image.mode
    assert first.tobytes() == second.tobytes()


def test_perspective_tilt_changes_pixels_and_is_seeded() -> None:
    """Perspective warping adds a white border and repeats for the same seed."""
    image = _sample_receipt()
    config = RotationConfig(
        enabled=True,
        max_angle=0.0,
        perspective_probability=1.0,
        max_perspective=0.03,
    )

    first = apply_rotation(image, config, seed=3)
    second = apply_rotation(image, config, seed=3)

    assert first.size != image.size
    assert np.asarray(first).min() == 0
    assert first.tobytes() == second.tobytes()


def test_generator_default_skips_rotation(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Basic generation keeps the document unrotated."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        noise=NoiseConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config, seed=4, catalog=catalog, fonts=fonts).generate()

    assert receipt.rotated is False
    assert receipt.image.mode == "L"


def test_generator_can_skip_rotation(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Disabling rotation restores the untransformed page dimensions."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = ReceiptGenerator(config, seed=4, catalog=catalog, fonts=fonts).generate()

    assert receipt.rotated is False
    assert receipt.image.width == receipt.layout.width


def test_generator_can_enable_rotation(
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Explicit rotation transforms the page and records the setting."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        noise=NoiseConfig(
            enabled=True,
            rotation=RotationConfig(enabled=True, max_angle=4.0, seed=7),
            seed=7,
        ),
    )
    receipt = ReceiptGenerator(config, seed=4, catalog=catalog, fonts=fonts).generate()
    assert receipt.rotated is True
    assert receipt.image.width >= receipt.layout.width


def test_rotation_settings_are_validated() -> None:
    """Angles and probabilities stay within supported bounds."""
    with pytest.raises(ValueError):
        RotationConfig(max_angle=20)
    with pytest.raises(ValueError):
        RotationConfig(perspective_probability=1.5)
    with pytest.raises(ValueError):
        RotationConfig(max_perspective=0.5)
