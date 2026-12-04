"""The shared wood composition is seeded and preserves fast-food print color."""

from __future__ import annotations

import numpy as np

from receiptgen import (
    CameraConfig,
    CameraNoiseConfig,
    LayoutConfig,
    ReceiptConfig,
    generate_receipt,
)


def test_wood_background_replays_and_keeps_the_edge_legend_gold() -> None:
    """The realistic background pass repeats exactly and retains colored ink."""
    config = ReceiptConfig(layout=LayoutConfig.fast_food(), camera=CameraConfig(enabled=True))

    first = generate_receipt(config, seed=2204)
    repeated = generate_receipt(config, seed=2204)
    pixels = np.asarray(first.image)
    gold_ink = (pixels[..., 0] > pixels[..., 1] * 1.22) & (pixels[..., 1] > pixels[..., 2] * 1.45)

    assert first.image.mode == "RGB"
    assert first.image.size == repeated.image.size
    assert first.image.tobytes() == repeated.image.tobytes()
    assert gold_ink.sum() > 100


def test_camera_noise_is_independent_and_seeded() -> None:
    """Camera-level grain is reproducible and separate from document noise."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        camera=CameraConfig(enabled=True, noise=CameraNoiseConfig(enabled=True, seed=11)),
    )
    first = generate_receipt(config, seed=7)
    repeated = generate_receipt(config, seed=7)

    assert first.noisy is False
    assert first.image.tobytes() == repeated.image.tobytes()
