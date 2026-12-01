"""The bundled light-wood tabletop and smooth noise used by the camera pass."""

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


def make_worn_tabletop(size: tuple[int, int], rng: random.Random) -> Image.Image:
    """Turn the bundled wood texture into a dark table of horizontal boards."""
    width, height = size
    texture = load_tabletop()
    crop = Image.Resampling.LANCZOS
    zoom = rng.uniform(1.05, 1.24)
    crop_width, crop_height = texture.width / zoom, texture.height / zoom
    left = rng.uniform(0, texture.width - crop_width)
    top = rng.uniform(0, texture.height - crop_height)
    texture = texture.resize(size, crop, box=(left, top, left + crop_width, top + crop_height))
    surface = np.asarray(texture, dtype=np.float32) * (0.55, 0.50, 0.47)

    noise = np.random.default_rng(rng.getrandbits(32))
    for columns, rows, strength in ((14, 73, 7.0), (29, 260, 7.0), (66, 480, 3.0)):
        grain = noise.normal(0.0, 1.0, (rows, columns)).astype(np.float32)
        grain = Image.fromarray(grain).resize(size, Image.Resampling.BICUBIC)
        surface += strength * np.asarray(grain)[..., None]

    boards = rng.choice((7, 8))
    pitch = height / boards
    rows = np.arange(height, dtype=np.float32)[:, None]
    columns = np.linspace(-1.0, 1.0, width, dtype=np.float32)
    slope = rng.uniform(-0.005, 0.005) * height
    for board in range(boards):
        center = (board + rng.uniform(0.14, 0.66)) * pitch
        seam = center + slope * columns + rng.uniform(-1.9, 1.9) * columns**2
        distance = rows - seam
        gap = pitch * rng.uniform(0.012, 0.061)
        shade = np.exp(-((distance / gap) ** 4))
        edge = np.exp(-(((distance + 1.25 * gap) / (0.35 * gap)) ** 2))
        surface += np.where(distance > 0, rng.uniform(-6.0, 6.0), 0)[..., None]
        surface *= (1.0 - rng.uniform(0.48, 0.76) * shade + 0.11 * edge)[..., None]
    return Image.fromarray(np.clip(surface, 0, 255).astype(np.uint8))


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
