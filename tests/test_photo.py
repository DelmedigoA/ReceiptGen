"""Photo-realistic camera pass, the bundled tabletop, and settings."""

from __future__ import annotations

import random

import numpy as np
import pytest
from PIL import Image
from pydantic import ValidationError

from receiptgen import (
    BackgroundKind,
    PhotoConfig,
    apply_photo,
    make_background,
)


def _flat_receipt() -> Image.Image:
    """Return a small grayscale stand-in with text-like dark rows."""
    image = Image.new("L", (240, 320), 255)
    pixels = np.asarray(image).copy()
    for y in range(40, 280, 18):
        pixels[y : y + 4, 30:210] = 20
    return Image.fromarray(pixels, "L")


def test_background_is_fixed_and_exact_size() -> None:
    """The bundled tabletop fills the requested canvas and ignores the seed."""
    first = make_background(BackgroundKind.LIGHT_WOOD, (160, 120), random.Random(7))
    second = make_background("light-wood", (160, 120), random.Random(12))

    assert first.mode == "RGB"
    assert first.size == (160, 120)
    assert first.tobytes() == second.tobytes()


@pytest.mark.parametrize("kind", ["auto", "wood", "fabric", "desk", "tile", "paper"])
def test_procedural_backgrounds_are_rejected(kind: str) -> None:
    """The photo settings and background helper accept only the bundled tabletop."""
    with pytest.raises(ValidationError):
        PhotoConfig(background=kind)
    with pytest.raises(ValueError, match="BackgroundKind"):
        make_background(kind, (120, 90), random.Random(0))


def test_background_rejects_an_empty_canvas() -> None:
    """A non-positive background size fails with an actionable error."""
    with pytest.raises(ValueError, match="positive"):
        make_background(BackgroundKind.LIGHT_WOOD, (0, 120), random.Random(0))


def test_photo_pass_is_deterministic() -> None:
    """The same seed produces the same photograph."""
    config = PhotoConfig(scale=1.0, margin=0.2)

    first = apply_photo(_flat_receipt(), config, seed=11)
    second = apply_photo(_flat_receipt(), config, seed=11)

    assert first.mode == "RGB"
    assert first.size != (240, 320)
    assert first.tobytes() == second.tobytes()


def test_photo_pass_uses_the_configured_seed() -> None:
    """A seed stored in the config is used when no call-time seed is given."""
    config = PhotoConfig(scale=1.0, seed=5)

    first = apply_photo(_flat_receipt(), config)
    second = apply_photo(_flat_receipt(), config)

    assert first.tobytes() == second.tobytes()


def test_disabled_photo_pass_returns_the_input() -> None:
    """Disabling the pass leaves the rendered image untouched."""
    image = _flat_receipt()

    assert apply_photo(image, PhotoConfig(enabled=False), seed=1) is image


def test_photo_pass_ignores_degenerate_images() -> None:
    """A one-pixel image is returned instead of crashing the camera pass."""
    image = Image.new("L", (1, 1), 255)

    assert apply_photo(image, PhotoConfig(), seed=1) is image


def test_photo_pass_changes_paper_color_and_geometry() -> None:
    """The result is a larger, colored scene rather than a flat scan."""
    image = _flat_receipt()

    photo = apply_photo(image, PhotoConfig(scale=1.0), seed=3)

    pixels = np.asarray(photo)
    assert photo.width > image.width
    assert photo.height > image.height
    assert pixels[..., 0].mean() != pixels[..., 2].mean()


def test_photo_settings_are_validated() -> None:
    """Invalid surfaces and out-of-range strengths are rejected."""
    with pytest.raises(ValidationError):
        PhotoConfig(background="marble")
    with pytest.raises(ValidationError):
        PhotoConfig(scale=0.5)
    with pytest.raises(ValidationError):
        PhotoConfig(margin=0.9)
    with pytest.raises(ValidationError):
        PhotoConfig(jpeg_quality=101)
    with pytest.raises(ValidationError):
        PhotoConfig(grain=-1)
