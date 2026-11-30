"""Optional degradation effects."""

from __future__ import annotations

import random

import pytest

from receiptgen import ReceiptGenerator
from receiptgen.degrade import degrade


def test_degrade_is_deterministic(generator: ReceiptGenerator) -> None:
    source = generator.generate(seed=3).image
    first = degrade(source, random.Random(9))
    second = degrade(source, random.Random(9))

    assert first.size == source.size
    assert first.mode == "L"
    assert first.tobytes() == second.tobytes()


def test_strength_zero_returns_an_unchanged_copy(generator: ReceiptGenerator) -> None:
    source = generator.generate(seed=3).image
    result = degrade(source, random.Random(1), strength=0)
    assert result.tobytes() == source.tobytes()
    assert result is not source


def test_negative_strength_is_rejected(generator: ReceiptGenerator) -> None:
    source = generator.generate(seed=3).image
    with pytest.raises(ValueError, match="negative"):
        degrade(source, random.Random(1), strength=-1)


def test_degraded_image_keeps_content(generator: ReceiptGenerator) -> None:
    source = generator.generate(seed=3).image
    result = degrade(source, random.Random(7), strength=1.5)
    assert result.getbbox() is not None
    assert sum(result.histogram()[:128]) > 0
