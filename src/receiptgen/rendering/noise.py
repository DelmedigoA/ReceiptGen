"""Augraphy scanner-noise pass applied after a receipt is rendered."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image

from ..config import NoiseConfig

if TYPE_CHECKING:
    from augraphy.base.augmentationpipeline import AugraphyPipeline

# OpenCV's setRNGSeed accepts a C int. Reduce larger seeds into that range.
_MAX_CV_SEED = 2**31 - 1


def _build_pipeline(
    config: NoiseConfig,
    rng: random.Random,
    *,
    seed: int | None,
) -> AugraphyPipeline:
    """Build the original Augraphy ink pipeline from ``config``.

    Augraphy reads Python, NumPy, and OpenCV global random state. Passing a
    seed to the pipeline makes those effects reproducible; the two direction
    choices are drawn from ``rng`` before construction.
    """
    from augraphy import DirtyDrum, Letterpress, NoiseTexturize, NoisyLines, Scribbles
    from augraphy.base.augmentationpipeline import AugraphyPipeline

    probability = config.probability
    ink_phase = [
        NoiseTexturize(
            sigma_range=(1, 3),
            turbulence_range=(1, 4),
            texture_width_range=(10, 300),
            texture_height_range=(10, 300),
            p=probability,
        ),
        Scribbles(
            scribbles_type="random",
            scribbles_ink="random",
            scribbles_location="random",
            scribbles_size_range=(100, 600),
            scribbles_count_range=(1, 6),
            scribbles_thickness_range=(1, 3),
            scribbles_brightness_change=[8, 16],
            scribbles_skeletonize=0,
            scribbles_skeletonize_iterations=(2, 3),
            scribbles_color="random",
            scribbles_text="random",
            scribbles_text_font="random",
            scribbles_text_rotate_range=(0, 360),
            scribbles_lines_stroke_count_range=(1, 6),
            p=probability,
        ),
        NoisyLines(
            noisy_lines_direction=rng.choice([0, 1]),
            noisy_lines_location="random",
            noisy_lines_number_range=(3, 5),
            noisy_lines_color=(0, 0, 0),
            noisy_lines_thickness_range=(2, 2),
            noisy_lines_random_noise_intensity_range=(0.01, 0.1),
            noisy_lines_length_interval_range=(0, 100),
            noisy_lines_gaussian_kernel_value_range=(3, 3),
            noisy_lines_overlay_method="ink_to_paper",
            p=probability,
        ),
        DirtyDrum(
            line_width_range=(5, 10),
            line_concentration=0.3,
            direction=rng.choice([0, 1]),
            noise_intensity=0.2,
            noise_value=(0, 10),
            ksize=(3, 3),
            sigmaX=0,
            p=probability,
        ),
        Letterpress(
            n_samples=(50, 100),
            n_clusters=(10, 10),
            std_range=(100, 400),
            value_range=(200, 255),
            blur=0.1,
            p=config.letterpress_probability,
        ),
    ]
    return AugraphyPipeline(ink_phase=ink_phase, random_seed=seed)


def apply_noise(
    image: Image.Image,
    config: NoiseConfig | None = None,
    *,
    seed: int | None = None,
) -> Image.Image:
    """Apply scanner noise to ``image`` and return a new image.

    Args:
        image: Receipt image. Grayscale and RGB inputs are accepted.
        config: Noise settings. Defaults to disabled with the original
            probabilities available when enabled.
        seed: Seed for Augraphy's global random state. Passing the same seed
            twice produces the same noisy image. When omitted, ``config.seed``
            is used if it is set.

    Returns:
        The input image unchanged when ``config.enabled`` is false; otherwise
        the Augraphy result, which is typically RGB.
    """
    config = config or NoiseConfig()
    if not config.enabled:
        return image

    seed = config.seed if seed is None else seed
    rng = random.Random(seed)
    pipeline_seed = None if seed is None else (seed % _MAX_CV_SEED) or 1
    pipeline = _build_pipeline(config, rng, seed=pipeline_seed)
    return Image.fromarray(pipeline(np.asarray(image)))


def apply_camera_noise(
    image: Image.Image, *, strength: float, seed: int | None = None
) -> Image.Image:
    """Add seeded sensor noise to the complete camera image."""
    if strength <= 0:
        return image
    source = np.asarray(image.convert("RGB"), dtype=np.float32)
    rng = np.random.default_rng(seed)
    noisy = np.clip(source + rng.normal(0.0, strength * 255, source.shape), 0, 255)
    return Image.fromarray(noisy.astype(np.uint8), mode="RGB")
