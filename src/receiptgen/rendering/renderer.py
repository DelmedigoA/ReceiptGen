"""Render the shared fast-food receipt layout as a flat document image."""

from __future__ import annotations

import random
from pathlib import Path

from ..config import ReceiptConfig
from ..layout import Layout, Section
from ..models import ReceiptData
from .canvas import Canvas
from .fast_food_art import pickup_number_mask


class ReceiptRenderer:
    """Draw one fast-food receipt using the common section layout."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        config: ReceiptConfig,
        rng: random.Random,
        canvas: Canvas,
        *,
        barcode_font_path: Path,
        variation_seed: int | None = None,
    ) -> None:
        """Store the content and drawing context for one fast-food receipt."""
        self._data = data
        self._layout = layout
        self._config = config
        self._rng = rng
        self._canvas = canvas
        self._barcode_font_path = barcode_font_path
        self._text_size = layout.text_size
        seed = repr(rng.getstate()) if variation_seed is None else str(variation_seed)
        self._column_shift = 0
        self._pickup_spacing = 0
        if "columns" in config.fast_food.variations:
            self._column_shift = round(
                random.Random(f"{seed}:columns").uniform(-0.012, 0.012) * layout.width
            )
        if "pickup-spacing" in config.fast_food.variations:
            self._pickup_spacing = round(
                random.Random(f"{seed}:pickup-spacing").uniform(-0.008, 0.008) * layout.width
            )

    def render(self) -> None:
        """Draw selected receipt sections, then crop to the printed content."""
        for section in self._layout.sections:
            self._draw_section(section)
        self._canvas.crop_white_borders()
        margin = max(8, self._layout.width // 26)
        self._canvas.pad_top(margin)
        self._canvas.pad_bottom(margin)

    def _draw_section(self, section: Section) -> None:
        match section:
            case Section.STORE:
                self._center(self._data.store.title(), bold=True)
            case Section.DETAILS:
                self._center(self._data.address)
                self._center(f"Tel: {self._data.phone}")
            case Section.DOMAIN:
                self._center(self._data.domain)
            case Section.RECEIPT_ID:
                self._line(f"SALE #{self._data.receipt_id}")
            case Section.BRANCH:
                self._line(f"Store #{self._data.branch}")
            case Section.CHECKOUT:
                self._line(f"Register {self._data.checkout}")
            case Section.DATE:
                self._canvas.advance(3)
                self._canvas.text_at(
                    f"{self._data.date} {self._data.time}",
                    x=self._margin,
                    font_size=self._text_size,
                )
            case Section.SEPARATOR:
                self._separator()
            case Section.ITEMS:
                self._items()
            case Section.SUMMARY:
                self._amount("SUBTOTAL", self._data.subtotal)
                self._amount(f"TAX {self._data.vat_rate * 100:.2f}%", self._data.vat)
                self._amount("TAKE-OUT TOTAL", self._data.total, bold=True)
            case Section.PAYMENT:
                method = self._data.payment_method or "CARD"
                if method.upper() != "CASH":
                    method = f"CARD SALE - {method}"
                self._amount(method, self._data.total)
                self._amount("CHANGE", 0.0)
            case Section.FOOTER:
                self._line(f"STORE REF #{self._data.branch}-{self._data.checkout}")
                self._center("THANK YOU! PLEASE COME AGAIN")
            case Section.BARCODE:
                self._canvas.advance(5)
                self._canvas.barcode(
                    self._data.barcode,
                    width=min(self._config.barcode_width, self._content_width),
                    font_path=self._barcode_font_path,
                )
            case Section.ORDER_NUMBER:
                if self._data.order_number is not None:
                    self._separator(self._pickup_spacing)
                    self._canvas.center_mask(
                        pickup_number_mask(
                            self._data.order_number,
                            height=round(self._layout.width * 0.20),
                        )
                    )
            case _:
                raise ValueError(f"unsupported fast-food section: {section.value}")

    @property
    def _margin(self) -> int:
        return max(6, round(self._layout.width * 0.055))

    @property
    def _right_margin(self) -> int:
        return round(self._layout.width * 0.115)

    @property
    def _content_width(self) -> int:
        return max(1, self._layout.width - self._margin - self._right_margin)

    def _center(self, text: str, *, bold: bool = False) -> None:
        size = self._canvas.fit_font_size(
            text,
            self._text_size + (1 if bold else 0),
            max_width=self._content_width,
        )
        self._canvas.advance(3)
        self._canvas.text(
            text,
            x_factor=2,
            x_offset=(self._margin - self._right_margin) // 2,
            font_size=size,
        )
        self._canvas.advance(2)

    def _line(self, text: str) -> None:
        self._canvas.advance(3)
        size = self._canvas.fit_font_size(text, self._text_size, max_width=self._content_width)
        self._canvas.text_at(text, x=self._margin, font_size=size)
        self._canvas.advance(3)

    def _separator(self, extra_gap: int = 0) -> None:
        self._canvas.advance(4)
        self._canvas.rule(
            font_size=self._text_size,
            pad=self._margin,
            right_pad=self._right_margin,
        )
        self._canvas.advance(max(4, self._layout.width // 30 + extra_gap))

    def _items(self) -> None:
        self._canvas.advance(4)
        self._row("QTY", "ITEM", "TOTAL", heading=True)
        for item in self._data.items:
            self._row(f"{item.quantity:g}", item.name, f"{item.total:.2f}")
            for modifier in item.modifiers:
                value = "" if modifier.total is None else f"{modifier.total:.2f}"
                self._row("", f"  {modifier.name}", value)

    def _row(self, quantity: str, name: str, amount: str, *, heading: bool = False) -> None:
        width = self._layout.width
        quantity_x = self._margin + round(width * 0.02)
        name_x = round(width * 0.18) + self._column_shift
        amount_width = round(width * 0.20)
        amount_right = width - self._right_margin
        gap = max(4, round(width * 0.012))
        available = (
            (quantity, quantity_x, max(1, name_x - quantity_x - gap)),
            (name, name_x, max(1, amount_right - amount_width - name_x - gap)),
            (amount, amount_right - amount_width, amount_width),
        )
        for text, x, max_width in available:
            if not text:
                continue
            size = self._canvas.fit_font_size(text, self._text_size, max_width=max_width)
            if x == amount_right - amount_width:
                self._canvas.text_right(text, font_size=size, pad=self._right_margin)
            else:
                self._canvas.text_at(text, x=x, font_size=size)
        self._canvas.advance(4 if heading else 3)

    def _amount(self, label: str, amount: float, *, bold: bool = False) -> None:
        size = self._text_size + (1 if bold else 0)
        self._canvas.advance(2)
        self._canvas.text_at(label, x=self._margin, font_size=size)
        self._canvas.text_right(f"${amount:.2f}", font_size=size, pad=self._right_margin)
        self._canvas.advance(3)
