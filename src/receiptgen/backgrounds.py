"""The bundled light-wood tabletop and smooth noise used by the camera pass.

The light-wood photograph is the only bundled surface. Do not add procedural
tabletops or scene props; the fast-food presets use this surface by default and
other presets use it only when the camera pass is explicitly requested.
"""

from __future__ import annotations

import random
from enum import StrEnum

import numpy as np
from PIL import Image

from .resources import language_dir


class BackgroundKind(StrEnum):
    """Surface placed under a photographed receipt."""

    LIGHT_WOOD = "light-wood"


def smooth_noise(
    height: int,
    width: int,
    scale: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Return smooth value noise in roughly ``[-1, 1]``."""
    small_height = max(2, height // max(2, scale))
    small_width = max(2, width // max(2, scale))
    small = rng.normal(0.0, 1.0, (small_height, small_width)).astype(np.float32)
    resized = Image.fromarray(small, "F").resize((width, height), Image.Resampling.BICUBIC)
    return np.array(resized, dtype=np.float32, copy=True)


def load_tabletop() -> Image.Image:
    """Load the supplied wood photograph at its original resolution."""
    with Image.open(language_dir("english") / "fast_food" / "art" / "tabletop.png") as photo:
        return photo.convert("RGB")


def make_background(
    kind: BackgroundKind | str,
    size: tuple[int, int],
    rng: random.Random,
) -> Image.Image:
    """Return the bundled light-wood tabletop resized to the requested dimensions.

    Args:
        kind: Surface name, currently only ``"light-wood"``.
        size: Output ``(width, height)`` in pixels.
        rng: Seeded generator accepted for compatibility with existing callers.

    Returns:
        An RGB image of exactly ``size``.
    """
    width, height = size
    if width < 1 or height < 1:
        raise ValueError("background size must be positive")

    BackgroundKind(kind)
    return load_tabletop().resize(size, Image.Resampling.LANCZOS)
