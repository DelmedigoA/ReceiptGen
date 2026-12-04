"""Seeded paper creases that stay visible with or without a backdrop."""

from __future__ import annotations

import random

import numpy as np
from PIL import Image


def apply_wrinkles(image: Image.Image, *, seed: int) -> Image.Image:
    """Add a few subtle fold highlights and shadows without changing page size."""
    rng = random.Random(seed)
    mode = image.mode if image.mode in {"L", "RGB"} else "RGB"
    array = np.asarray(image.convert(mode), dtype=np.float32).copy()
    height, width = array.shape[:2]
    if array.min() >= 248:
        return image
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    edge_fade = np.minimum.reduce(
        (
            np.clip(xx / 8, 0, 1),
            np.clip((width - 1 - xx) / 8, 0, 1),
            np.clip(yy / 8, 0, 1),
            np.clip((height - 1 - yy) / 8, 0, 1),
        )
    )
    edge_fade[(xx < 8) | (xx >= width - 8) | (yy < 8) | (yy >= height - 8)] = 0
    channels = array.ndim == 3

    for _ in range(rng.randint(1, 3)):
        position = rng.uniform(0.12, 0.88) * height
        crease_width = rng.uniform(max(3.0, width * 0.015), max(5.0, width * 0.035))
        curve = np.sin(xx / width * rng.uniform(1.2, 2.8) + rng.random() * 6.28)
        fold_y = position + curve * width * 0.015
        dark = np.exp(-(((yy - fold_y) / crease_width) ** 2))
        light = np.exp(-(((yy - fold_y - crease_width * 2.4) / crease_width) ** 2))
        if channels:
            array *= 1.0 - 0.045 * (dark * edge_fade)[..., None]
            array += (4.5 * light * edge_fade)[..., None]
        else:
            array *= 1.0 - 0.045 * dark * edge_fade
            array += 4.5 * light * edge_fade

    if rng.random() < 0.3:
        position = rng.uniform(0.15, 0.85) * width
        crease_width = rng.uniform(max(1.2, width * 0.004), max(2.0, width * 0.012))
        dark = np.exp(-(((xx - position) / crease_width) ** 2))
        if channels:
            array *= 1.0 - 0.065 * (dark * edge_fade)[..., None]
        else:
            array *= 1.0 - 0.065 * dark * edge_fade

    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8), mode)
