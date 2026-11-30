"""Optional scanner-style degradation, using only Pillow.

Synthetic receipts look too clean to train or evaluate a document pipeline on.
The effects here are deliberately mild: a small rotation, a little blur, sensor
noise, a contrast wobble, and a JPEG round-trip. Each is applied probabilistically
from a seeded RNG, so the same seed always produces the same degradation.
"""

from __future__ import annotations

import io
import random

from PIL import Image, ImageChops, ImageEnhance, ImageFilter


def degrade(image: Image.Image, rng: random.Random, *, strength: float = 1.0) -> Image.Image:
    """Return a distorted grayscale copy of ``image``.

    Args:
        image: Source receipt, normally mode ``L``.
        rng: Seeded source of all choices.
        strength: Multiplier for effect intensity. ``0`` is effectively a no-op.
    """
    if strength < 0:
        raise ValueError("strength cannot be negative")

    result = image.convert("L").copy()
    if strength == 0:
        return result

    if rng.random() < 0.7:
        result = result.rotate(
            rng.uniform(-1.5, 1.5) * strength,
            resample=Image.Resampling.BICUBIC,
            expand=False,
            fillcolor=255,
        )

    if rng.random() < 0.45:
        result = result.filter(ImageFilter.GaussianBlur(rng.uniform(0.2, 0.8) * strength))

    if rng.random() < 0.6:
        # Image.effect_noise uses an unseeded global RNG, so build the grain
        # from our seeded generator instead: same seed, same speckle.
        width, height = result.size
        grain = Image.frombytes("L", result.size, rng.randbytes(width * height))
        grain = grain.filter(ImageFilter.GaussianBlur(0.4))
        result = ImageChops.blend(result, grain, rng.uniform(0.02, 0.06) * strength)

    if rng.random() < 0.5:
        result = ImageEnhance.Contrast(result).enhance(rng.uniform(0.85, 1.15))
        result = ImageEnhance.Brightness(result).enhance(rng.uniform(0.90, 1.05))

    if rng.random() < 0.7:
        buffer = io.BytesIO()
        result.convert("RGB").save(buffer, format="JPEG", quality=rng.randint(35, 85))
        buffer.seek(0)
        with Image.open(buffer) as compressed:
            result = compressed.convert("L")

    return result
