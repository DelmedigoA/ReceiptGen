"""ReceiptGen: synthetic supermarket receipts as images and data.

Example:
    >>> from receiptgen import ReceiptConfig, ReceiptGenerator
    >>> receipt = ReceiptGenerator(ReceiptConfig(), seed=7).generate()
    >>> receipt.image.save("receipt.png")
    >>> receipt.data.total > 0
    True
"""

from __future__ import annotations

from .backgrounds import BackgroundKind, make_background
from .catalog import Catalog, FontBook
from .config import FastFoodConfig, NoiseConfig, PhotoConfig, ReceiptConfig, RotationConfig
from .generator import ReceiptGenerator, generate_receipt
from .layout import (
    CLASSIC_SECTIONS,
    FAST_FOOD_HEBREW_SECTIONS,
    FAST_FOOD_SECTIONS,
    KIOSK_HEBREW_SECTIONS,
    KIOSK_SECTIONS,
    LEGACY_SECTIONS,
    RANDOM_PRESETS,
    THERMAL_SECTIONS,
    InfiniteLayout,
    IntRange,
    Layout,
    LayoutConfig,
    LayoutPreset,
    Section,
)
from .models import GeneratedReceipt, ItemModifier, KioskCheck, LineItem, ReceiptData
from .noise import apply_noise
from .photo import apply_photo
from .rotation import apply_rotation

__version__ = "2.5.0"

__all__ = [
    "CLASSIC_SECTIONS",
    "FAST_FOOD_HEBREW_SECTIONS",
    "FAST_FOOD_SECTIONS",
    "KIOSK_HEBREW_SECTIONS",
    "KIOSK_SECTIONS",
    "LEGACY_SECTIONS",
    "RANDOM_PRESETS",
    "THERMAL_SECTIONS",
    "BackgroundKind",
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
    "PhotoConfig",
    "ReceiptConfig",
    "ReceiptData",
    "ReceiptGenerator",
    "RotationConfig",
    "Section",
    "__version__",
    "apply_noise",
    "apply_photo",
    "apply_rotation",
    "generate_receipt",
    "make_background",
]
