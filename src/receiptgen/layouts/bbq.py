"""Four-column cash restaurant receipt."""

from __future__ import annotations

from ..layout import Layout
from ..models import ReceiptData
from ..rendering.canvas import Canvas
from .retail import RetailRenderer


class BbqRenderer(RetailRenderer):
    """Render a compact English cash receipt."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Set up the printable area and line spacing."""
        self._data = data
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(layout.width * 0.08)
        self._end = layout.width - self._margin
        self._type_size = layout.text_size
        self._pitch = max(round(layout.width * 0.048), self._type_size + 4)
        self._currency = "$"

    def render(self) -> None:
        """Draw header, four-column order, tax, and cash settlement."""
        c = self._canvas
        for value in (self._data.store, *self._data.address.split(", "), self._data.phone):
            self._center(value)
        c.y += round(self._width * 0.065)
        for label, value in (
            ("Receipt:", self._data.receipt_id),
            ("Date:", f"{self._data.date} {self._data.time or ''}"),
            ("Served by:", "Manager"),
        ):
            self._row(label, value)
        c.y += round(self._width * 0.06)
        self._columns(
            "Item",
            "Price",
            "Qty",
            "Value",
        )
        self._rule()
        for item in self._data.items:
            self._columns(
                item.name, f"${item.unit_price:.2f}", f"x{item.quantity:g}", f"${item.total:.2f}"
            )
        self._rule()
        self._row(
            "Items count:",
            str(int(sum(item.quantity for item in self._data.items))),
        )
        c.y += round(self._width * 0.06)
        self._row("Subtotal:", f"${self._data.subtotal:.2f}")
        rate = f"{self._data.vat_rate * 100:g}%"
        self._row(f"CA Tax {rate}:", f"${self._data.vat:.2f}")
        c.y += round(self._width * 0.04)
        size = self._type_size
        self._type_size = round(size * 1.55)
        self._row("Total", f"${self._data.total:.2f}")
        self._type_size = size
        c.y += round(self._width * 0.08)
        self._row("Cash", "")
        self._row("Tendered:", f"${self._data.total:.2f}")
        self._row("Change:", "$0.00")
        c.crop_white_borders()
        c.pad_top(round(self._width * 0.11))
        c.pad_bottom(round(self._width * 0.05))

    def _row(self, label: str, value: str) -> None:
        self._cell(label, self._margin, round(self._width * 0.52))
        self._cell(value, round(self._width * 0.53), self._end, trailing=True)
        self._canvas.y += max(self._pitch, self._type_size + 3)

    def _columns(self, *values: str) -> None:
        boundaries = (0.08, 0.43, 0.61, 0.75, 0.92)
        for i, value in enumerate(values):
            self._cell(
                value,
                round(self._width * boundaries[i]),
                round(self._width * boundaries[i + 1]) - 3,
                trailing=i > 0,
            )
        self._canvas.y += self._pitch

    def _rule(self) -> None:
        self._canvas.rule(font_size=self._type_size, char="-", pad=self._margin)
        self._canvas.advance(round(self._width * 0.008))
