"""Apply the fixed, optional light-wood receipt photo treatment."""

from __future__ import annotations

from collections.abc import Callable

from PIL import Image

from .photo_effects import WoodPhotoProfile, apply_wood_photo

_WOOD_PROFILE = WoodPhotoProfile()


def apply_wood_background(
    image: Image.Image,
    *,
    seed: int,
    decorate: Callable[[Image.Image], Image.Image] | None = None,
) -> Image.Image:
    """Bend, shade, and compose the receipt on the one approved wood surface."""
    return apply_wood_photo(
        image,
        _WOOD_PROFILE,
        seed=seed,
        decorate=decorate,
        frame_aspect=0.75,
    )
