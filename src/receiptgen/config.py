"""Validated settings for receipt generation.

All knobs live in one frozen dataclass so callers can see the full range of
behaviour in one place. Sizes are in pixels; a typical receipt is 448 px wide,
which is roughly the width of a thermal-printer roll at 3x scale.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Printed on totals when a currency marker is shown.
DEFAULT_CURRENCY = "ש״ח"


@dataclass(frozen=True, slots=True)
class ReceiptConfig:
    """Everything that controls the look and contents of a receipt.

    Attributes:
        width: Canvas width in pixels.
        min_height: Shortest image we will return, so tiny receipts still look
            like receipts rather than strips.
        margin_x: Left and right white margins.
        margin_top: White space above the first line.
        margin_bottom: White space below the last line.
        font_size: Base text size. ``None`` derives it from ``width``.
        line_spacing: Extra space between lines, as a fraction of font size.
        language: Resource folder to read fonts, products, and stores from.
        direction: Text direction passed to Pillow (Raqm). Keep ``rtl`` for Hebrew.
        vat_rate: VAT added on top of the item subtotal.
        min_items: Fewest line items per receipt.
        max_items: Most line items per receipt.
        max_product_name_length: Longer catalogue names are skipped so a single
            row cannot overflow the page.
        currency: Currency label shown in the table header.
    """

    width: int = 448
    min_height: int = 260
    margin_x: int = 24
    margin_top: int = 20
    margin_bottom: int = 26
    font_size: int | None = None
    line_spacing: float = 0.35
    language: str = "hebrew"
    direction: str = "rtl"
    vat_rate: float = 0.18
    min_items: int = 3
    max_items: int = 8
    max_product_name_length: int = 20
    currency: str = DEFAULT_CURRENCY

    def __post_init__(self) -> None:
        if self.width < 200:
            raise ValueError("width must be at least 200 px")
        if self.margin_x < 0 or self.margin_top < 0 or self.margin_bottom < 0:
            raise ValueError("margins cannot be negative")
        if self.margin_x * 2 >= self.width:
            raise ValueError("horizontal margins leave no room for content")
        if self.min_height < 1:
            raise ValueError("min_height must be positive")
        if self.font_size is not None and self.font_size < 6:
            raise ValueError("font_size must be at least 6")
        if self.line_spacing < 0:
            raise ValueError("line_spacing cannot be negative")
        if not 0 <= self.vat_rate < 1:
            raise ValueError("vat_rate must be in [0, 1)")
        if self.min_items < 1:
            raise ValueError("min_items must be at least 1")
        if self.max_items < self.min_items:
            raise ValueError("max_items cannot be smaller than min_items")
        if self.max_product_name_length < 4:
            raise ValueError("max_product_name_length is too small to be useful")
        if self.direction not in {"rtl", "ltr"}:
            raise ValueError("direction must be 'rtl' or 'ltr'")

    @property
    def base_font_size(self) -> int:
        """Body text size, derived from width unless overridden."""
        if self.font_size is not None:
            return self.font_size
        # 448 px -> 14 px. The floor keeps narrow receipts legible.
        return max(10, round(self.width * 0.032))

    @property
    def content_width(self) -> int:
        """Usable width between the margins."""
        return self.width - 2 * self.margin_x
