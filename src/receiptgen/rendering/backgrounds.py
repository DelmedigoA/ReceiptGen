"""The single bundled wood surface and the smooth noise used for paper."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from ..data.resources import background_path


def smooth_noise(height: int, width: int, scale: int, rng: np.random.Generator) -> np.ndarray:
    """Return deterministic smooth value noise in roughly ``[-1, 1]``."""
    small_height = max(2, height // max(2, scale))
    small_width = max(2, width // max(2, scale))
    small = rng.normal(0.0, 1.0, (small_height, small_width)).astype(np.float32)
    resized = Image.fromarray(small, "F").resize((width, height), Image.Resampling.BICUBIC)
    values = np.array(resized, dtype=np.float32, copy=True)
    values -= values.mean()
    deviation = float(values.std())
    return values / deviation if deviation > 1e-6 else values


def load_tabletop() -> Image.Image:
    """Load the approved tabletop photograph from packaged resources."""
    with Image.open(Path(background_path())) as image:
        return image.convert("RGB")
