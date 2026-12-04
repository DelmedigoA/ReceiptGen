"""Receipt configuration defaults and validation."""

from __future__ import annotations

import random

import pytest
from pydantic import ValidationError

from receiptgen import CameraConfig, LayoutConfig, NoiseConfig, ReceiptConfig, RotationConfig


def test_defaults_are_randomized_clean_english_documents() -> None:
    """The basic SDK config samples a layout and disables image effects."""
    config = ReceiptConfig()

    assert config.width is None
    assert config.height is None
    assert config.text_size is None
    assert config.layout == LayoutConfig()
    assert config.faker_locale == "en_US"
    assert config.noise == NoiseConfig(enabled=False)
    assert config.rotation == RotationConfig(enabled=False)
    assert config.camera == CameraConfig()
    assert config.noise.rotation.enabled is True
    assert config.noise.wrinkles.enabled is True


def test_explicit_layout_overrides_are_applied() -> None:
    """Exact width, height, and text size win over sampled ranges."""
    config = ReceiptConfig(width=448, height=888, text_size=18)
    layout = config.sample_layout(random.Random(0))

    assert layout.width == 448
    assert layout.height == 888
    assert layout.text_size == 18


def test_invalid_settings_are_rejected() -> None:
    """Invalid numeric ranges fail with a useful validation message."""
    cases = [
        ({"width": 100}, "greater than or equal to 200"),
        ({"height": 100}, "greater than or equal to 200"),
        ({"vat_rate": 1.0}, "less than 1"),
        ({"text_size": 5}, "greater than or equal to 6"),
        ({"min_items": 4, "max_items": 3}, "max_items"),
        ({"faker_locale": "fr_FR"}, "English locales only"),
    ]
    for kwargs, message in cases:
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


def test_noise_and_rotation_settings_are_validated() -> None:
    """Document-effect probabilities stay inside their supported bounds."""
    assert NoiseConfig(enabled=False).enabled is False
    assert RotationConfig(enabled=False).enabled is False
    with pytest.raises(ValidationError):
        NoiseConfig(probability=1.5)
    with pytest.raises(ValidationError):
        NoiseConfig(letterpress_probability=-0.1)
    with pytest.raises(ValidationError):
        RotationConfig(max_perspective=0.5)
