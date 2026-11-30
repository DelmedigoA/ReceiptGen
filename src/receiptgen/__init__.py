"""ReceiptGen — realistic synthetic Israeli receipts, rendered as images.

The package has a small public surface: build a :class:`ReceiptGenerator`,
call :meth:`ReceiptGenerator.generate`, and save the returned image and
metadata. Everything else (layout, catalogues, barcodes) is internal.

Example
-------
>>> from receiptgen import ReceiptGenerator
>>> receipt = ReceiptGenerator(seed=7).generate()
>>> receipt.image.save("receipt.png")
>>> receipt.data.total
87.42
"""

from __future__ import annotations

from .config import ReceiptConfig
from .generator import GeneratedReceipt, ReceiptGenerator

__all__ = ["GeneratedReceipt", "ReceiptConfig", "ReceiptGenerator"]
__version__ = "2.0.0"
