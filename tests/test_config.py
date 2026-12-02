"""Receipt configuration defaults and validation."""

from __future__ import annotations

import random

import pytest
from pydantic import ValidationError

from receiptgen import LayoutConfig, NoiseConfig, PhotoConfig, ReceiptConfig


def test_defaults_are_randomized_and_noisy() -> None:
    """A default config samples layouts and enables scanner noise."""
    config = ReceiptConfig()

    assert config.width is None
    assert config.height is None
    assert config.text_size is None
    assert config.layout == LayoutConfig()
    assert config.vat_rate == 0.18
    assert config.min_items == 1
    assert config.max_items == 8
    assert config.noise.enabled is True


def test_explicit_layout_overrides_are_applied() -> None:
    """Exact width, height, and text size win over sampled ranges."""
    config = ReceiptConfig(width=448, height=888, text_size=18)

    layout = config.sample_layout(random.Random(0))

    assert layout.width == 448
    assert layout.height == 888
    assert layout.text_size == 18


def test_classic_layout_is_fixed() -> None:
    """The classic preset keeps the original 448x888 dimensions."""
    layout = LayoutConfig.classic().sample(random.Random(0))

    assert layout.width == 448
    assert layout.height == 888
    assert layout.text_size == 14


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"width": 100}, "greater than or equal to 200"),
        ({"height": 100}, "greater than or equal to 200"),
        ({"vat_rate": 1.0}, "less than 1"),
        ({"text_size": 5}, "greater than or equal to 6"),
        ({"min_items": 4, "max_items": 3}, "max_items"),
    ],
)
def test_invalid_settings_are_rejected(kwargs: dict[str, object], message: str) -> None:
    """Invalid numeric ranges fail with a useful validation message."""
    with pytest.raises(ValidationError, match=message):
        ReceiptConfig(**kwargs)


def test_unknown_settings_are_rejected() -> None:
    """Typos in configuration keys fail instead of being silently ignored."""
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        ReceiptConfig(colour="black")


def test_config_is_frozen() -> None:
    """Configuration cannot be mutated after construction."""
    config = ReceiptConfig()

    with pytest.raises(ValidationError):
        config.width = 500


def test_noise_settings_are_validated() -> None:
    """Noise probabilities stay inside [0, 1]."""
    assert NoiseConfig(enabled=False).enabled is False
    with pytest.raises(ValidationError):
        NoiseConfig(probability=1.5)
    with pytest.raises(ValidationError):
        NoiseConfig(letterpress_probability=-0.1)


@pytest.mark.parametrize(
    "layout",
    [
        LayoutConfig(),
        LayoutConfig.legacy(),
        LayoutConfig.classic(),
        LayoutConfig.thermal(),
        LayoutConfig.restaurant(),
        LayoutConfig.produce(),
    ],
)
def test_camera_pass_is_fast_food_only(layout: LayoutConfig) -> None:
    """Only the fast-food layouts may enable the camera pass."""
    with pytest.raises(ValidationError, match="fast-food"):
        ReceiptConfig(layout=layout, photo=PhotoConfig())
