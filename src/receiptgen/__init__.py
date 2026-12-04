"""ReceiptGen: synthetic supermarket receipts as images and data.

Example:
    >>> from receiptgen import ReceiptConfig, ReceiptGenerator
    >>> receipt = ReceiptGenerator(ReceiptConfig(), seed=7).generate()
    >>> receipt.image.save("receipt.png")
    >>> receipt.data.total > 0
    True
"""

from __future__ import annotations

from .config import (
    CameraConfig,
    CameraNoiseConfig,
    FastFoodConfig,
    NoiseConfig,
    ReceiptConfig,
    RotationConfig,
    WrinkleConfig,
)
from .data.catalog import Catalog, FontBook
from .generator import ReceiptGenerator, generate_receipt
from .layout import (
    FAST_FOOD_SECTIONS,
    KIOSK_SECTIONS,
    RANDOM_PRESETS,
    InfiniteLayout,
    IntRange,
    Layout,
    LayoutConfig,
    LayoutPreset,
    Section,
)
from .models import GeneratedReceipt, ItemModifier, KioskCheck, LineItem, ReceiptData
from .rendering.noise import apply_noise
from .rendering.rotation import apply_rotation

__version__ = "2.5.0"

__all__ = [
    "FAST_FOOD_SECTIONS",
    "KIOSK_SECTIONS",
    "RANDOM_PRESETS",
    "CameraConfig",
    "CameraNoiseConfig",
    "Catalog",
    "FastFoodConfig",
    "FontBook",
    "GeneratedReceipt",
    "InfiniteLayout",
    "IntRange",
    "ItemModifier",
    "KioskCheck",
    "Layout",
    "LayoutConfig",
    "LayoutPreset",
    "LineItem",
    "NoiseConfig",
    "ReceiptConfig",
    "ReceiptData",
    "ReceiptGenerator",
    "RotationConfig",
    "Section",
    "WrinkleConfig",
    "__version__",
    "apply_noise",
    "apply_rotation",
    "generate_receipt",
]
