"""Seeded 2D and perspective (3D-style) rotation for scanned receipts."""

from __future__ import annotations

import random

import numpy as np
from PIL import Image

from .config import RotationConfig


def _background(image: Image.Image) -> int | tuple[int, ...]:
    """Return a white fill value matching the image mode."""
    if image.mode in {"L", "1"}:
        return 255
    return tuple([255] * len(image.getbands()))


def _perspective_coefficients(
    destination: list[tuple[float, float]],
    source: list[tuple[float, float]],
) -> tuple[float, ...]:
    """Return Pillow perspective coefficients mapping destination to source."""
    matrix: list[list[float]] = []
    vector: list[float] = []
    for (x, y), (u, v) in zip(destination, source, strict=True):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        vector.append(u)
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        vector.append(v)

    solved = np.linalg.solve(np.asarray(matrix, dtype=float), np.asarray(vector, dtype=float))
    return tuple(float(value) for value in solved)


def _perspective(
    image: Image.Image,
    max_perspective: float,
    rng: random.Random,
) -> Image.Image:
    """Warp the page with a small random four-corner tilt.

    The receipt is placed inside a padded canvas and each corner is nudged,
    which produces a believable keystone effect without clipping the content.
    """
    width, height = image.size
    padding = max(2, round(min(width, height) * 0.04))
    strength = min(width, height) * max_perspective
    source = [(0.0, 0.0), (float(width), 0.0), (float(width), float(height)), (0.0, float(height))]
    base = [
        (padding, padding),
        (padding + width, padding),
        (padding + width, padding + height),
        (padding, padding + height),
    ]
    destination = [
        (x + rng.uniform(-strength, strength), y + rng.uniform(-strength, strength))
        for x, y in base
    ]
    coefficients = _perspective_coefficients(destination, source)
    return image.transform(
        (width + 2 * padding, height + 2 * padding),
        Image.Transform.PERSPECTIVE,
        coefficients,
        resample=Image.Resampling.BICUBIC,
        fillcolor=_background(image),
    )


def apply_rotation(
    image: Image.Image,
    config: RotationConfig | None = None,
    *,
    seed: int | None = None,
) -> Image.Image:
    """Apply configurable 2D and 3D-style rotation to ``image``.

    A slight in-plane rotation is always possible. With
    ``perspective_probability``, a random perspective tilt is applied first,
    simulating a page photographed at a small angle. The same seed always
    produces the same transform.

    Args:
        image: Rendered receipt.
        config: Rotation settings. Defaults to enabled with subtle angles.
        seed: Seed for rotation choices. When omitted, fresh randomness is used.

    Returns:
        The transformed image, or the original when rotation is disabled or
        both effects are configured to zero.
    """
    config = config or RotationConfig()
    if not config.enabled:
        return image

    rng = random.Random(seed)
    angle = rng.uniform(-config.max_angle, config.max_angle) if config.max_angle else 0.0
    result = image

    if config.max_perspective > 0 and rng.random() < config.perspective_probability:
        result = _perspective(result, config.max_perspective, rng)

    if angle:
        result = result.rotate(
            angle,
            resample=Image.Resampling.BICUBIC,
            expand=True,
            fillcolor=_background(result),
        )
    return result
