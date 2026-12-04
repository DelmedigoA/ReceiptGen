"""Shared generation behavior for every registered English receipt family."""

from __future__ import annotations

import pytest
from PIL import Image

from receiptgen import (
    RANDOM_PRESETS,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    ReceiptConfig,
    RotationConfig,
    generate_receipt,
)


def _config_for(preset: LayoutPreset) -> ReceiptConfig:
    """Return the ordinary config for a registered family."""
    layout = (
        LayoutConfig.infinite() if preset is LayoutPreset.INFINITE else LayoutConfig(preset=preset)
    )
    return ReceiptConfig(layout=layout)


@pytest.mark.parametrize("preset", tuple(LayoutPreset), ids=lambda preset: preset.value)
def test_every_registered_layout_generates_a_document(preset: LayoutPreset) -> None:
    """Each registry entry reaches the shared API and returns image plus data."""
    receipt = generate_receipt(_config_for(preset), seed=2204)

    assert receipt.layout.preset is preset
    assert isinstance(receipt.image, Image.Image)
    assert receipt.image.mode in {"L", "RGB"}
    assert receipt.image.width == receipt.layout.width
    assert receipt.image.height > 0
    assert receipt.data.items
    assert receipt.noisy is False
    assert receipt.rotated is False
    assert receipt.wrinkles is False
    assert receipt.background is False


@pytest.mark.parametrize("preset", tuple(LayoutPreset), ids=lambda preset: preset.value)
def test_every_registered_layout_can_use_the_shared_background(preset: LayoutPreset) -> None:
    """The single optional tabletop composes around each registry entry."""
    config = _config_for(preset)
    plain = generate_receipt(config, seed=2204)
    config = config.model_copy(update={"background": True})

    receipt = generate_receipt(config, seed=2204)

    assert receipt.background is True
    assert receipt.image.mode == "RGB"
    assert receipt.image.width > plain.image.width
    assert receipt.image.height > plain.image.height


def test_default_sdk_generation_is_noise_free_and_unrotated() -> None:
    """The basic SDK path omits scanner noise and geometry changes by default."""
    config = ReceiptConfig()
    receipt = generate_receipt(seed=22)

    assert config.noise == NoiseConfig(enabled=False)
    assert config.rotation == RotationConfig(enabled=False)
    assert receipt.layout.preset in RANDOM_PRESETS
    assert receipt.noisy is False
    assert receipt.rotated is False
    assert receipt.wrinkles is False
    assert receipt.background is False
    assert receipt.image.mode == "L"


def test_document_effects_remain_available_when_enabled() -> None:
    """Noise and page transforms remain independent explicit options."""
    config = ReceiptConfig(
        layout=LayoutConfig.retail(),
        noise=NoiseConfig(enabled=True, seed=22),
        rotation=RotationConfig(enabled=True, max_angle=2.0, seed=22),
    )
    receipt = generate_receipt(config, seed=22)
    assert receipt.noisy is True
    assert receipt.rotated is True
