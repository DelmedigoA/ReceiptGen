"""ReceiptGen: synthetic Israeli supermarket receipts as images and data.

Example:
    >>> from receiptgen import ReceiptConfig, ReceiptGenerator
    >>> receipt = ReceiptGenerator(ReceiptConfig(), seed=7).generate()
    >>> receipt.image.save("receipt.png")
    >>> receipt.data.total > 0
    True
"""

from __future__ import annotations

from .catalog import Catalog, FontBook
from .config import NoiseConfig, ReceiptConfig, RotationConfig
from .generator import ReceiptGenerator, generate_receipt
from .layout import (
    CLASSIC_SECTIONS,
    LEGACY_SECTIONS,
    IntRange,
    Layout,
    LayoutConfig,
    LayoutPreset,
    Section,
)
from .models import GeneratedReceipt, LineItem, ReceiptData
from .noise import apply_noise
from .rotation import apply_rotation

__version__ = "2.2.0"

__all__ = [
    "CLASSIC_SECTIONS",
    "LEGACY_SECTIONS",
    "Catalog",
    "FontBook",
    "GeneratedReceipt",
    "IntRange",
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
    "__version__",
    "apply_noise",
    "apply_rotation",
    "generate_receipt",
]
