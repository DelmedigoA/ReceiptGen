"""Noise configuration, no-op behavior, and seeded determinism."""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from receiptgen import Catalog, FontBook, LayoutConfig, NoiseConfig, ReceiptConfig, ReceiptGenerator
from receiptgen import generator as generator_module
from receiptgen.rendering.noise import apply_noise


def _blank_receipt() -> Image.Image:
    """Return a small white grayscale image with a little printed content."""
    return Image.new("L", (200, 120), 255)


def test_disabled_noise_returns_the_original_image() -> None:
    """Disabling noise is a true no-op, not a copy or conversion."""
    source = _blank_receipt()

    result = apply_noise(source, NoiseConfig(enabled=False))

    assert result is source


def test_zero_probability_is_a_noop() -> None:
    """Zero probabilities skip every effect and preserve pixels."""
    source = _blank_receipt()
    config = NoiseConfig(probability=0.0, letterpress_probability=0.0)

    result = apply_noise(source, config, seed=1)

    assert np.array_equal(np.asarray(result.convert("L")), np.asarray(source))


def test_large_seed_is_reduced_for_opencv() -> None:
    """Seeds above OpenCV's C-int range do not crash the pipeline."""
    source = _blank_receipt()
    config = NoiseConfig(probability=0.0, letterpress_probability=0.0)

    result = apply_noise(source, config, seed=2**40)

    assert result.size == source.size


def test_config_seed_makes_noise_reproducible() -> None:
    """``NoiseConfig.seed`` seeds the pass when no explicit seed is passed."""
    source = _blank_receipt()
    config = NoiseConfig(enabled=True, probability=1.0, letterpress_probability=1.0, seed=5)

    first = apply_noise(source, config)
    second = apply_noise(source, config)

    assert np.array_equal(np.asarray(first), np.asarray(second))


def test_noise_changes_the_image_and_is_seeded() -> None:
    """Enabled noise changes pixels and repeats exactly with the same seed."""
    source = _blank_receipt()
    config = NoiseConfig(enabled=True, probability=1.0, letterpress_probability=1.0)

    first = apply_noise(source, config, seed=3)
    second = apply_noise(source, config, seed=3)

    assert np.asarray(first).min() < 250
    assert np.array_equal(np.asarray(first), np.asarray(second))


def test_generator_noise_is_explicitly_enabled(
    monkeypatch: pytest.MonkeyPatch,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Opting into noise calls the pass and marks the result as noisy."""
    calls: list[int | None] = []

    def fake_noise(
        image: Image.Image,
        config: NoiseConfig | None = None,
        *,
        seed: int | None = None,
    ) -> Image.Image:
        """Record the seed and return an RGB copy like Augraphy does."""
        assert config is not None and config.enabled
        calls.append(seed)
        return image.convert("RGB")

    monkeypatch.setattr(generator_module, "apply_noise", fake_noise)
    generator = ReceiptGenerator(
        ReceiptConfig(layout=LayoutConfig.retail(), noise=NoiseConfig(enabled=True)),
        seed=21,
        catalog=catalog,
        fonts=fonts,
    )

    receipt = generator.generate()

    assert receipt.noisy is True
    assert receipt.image.mode == "RGB"
    assert calls


def test_generator_skips_noise_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
    clean_config: ReceiptConfig,
    catalog: Catalog,
    fonts: FontBook,
) -> None:
    """Disabling noise prevents the pipeline from being called at all."""
    calls: list[object] = []

    def fake_noise(
        image: Image.Image,
        config: NoiseConfig | None = None,
        *,
        seed: int | None = None,
    ) -> Image.Image:
        """Fail the test if the noise pass is reached."""
        calls.append((image, config, seed))
        return image

    monkeypatch.setattr(generator_module, "apply_noise", fake_noise)
    generator = ReceiptGenerator(clean_config, seed=21, catalog=catalog, fonts=fonts)

    receipt = generator.generate()

    assert receipt.noisy is False
    assert receipt.image.mode == "L"
    assert calls == []
