"""Typeset the unpaid table-service restaurant check."""

from __future__ import annotations

from ..layout import Layout, Section
from ..models import ReceiptData
from ..rendering.canvas import Canvas


class RestaurantRenderer:
    """Render the selected sections with compact, fixed-pitch rows."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the order and derive print metrics from the paper width."""
        self._data = data
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(self._width * 0.049)
        self._type_size = round(layout.text_size * 1.05)
        self._pitch = max(round(self._width * 0.050), round(layout.text_size * 1.07))

    def render(self) -> None:
        """Flow the check in section order and leave room after the last row."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.RECEIPT_ID: self._order,
            Section.SEPARATOR: self._rule,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._balance,
            Section.GRATUITY: self._gratuity,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        # Keep the output page length tied to row pitch and margins.
        planned_ink_height = self._canvas.y - round(self._pitch * 0.20)
        self._canvas.crop_white_borders()
        trailing_space = max(0, planned_ink_height - self._canvas.image.height)
        if self._layout.sections[:1] == (Section.STORE,):
            self._canvas.pad_top(round(self._width * 0.129))
        self._canvas.pad_bottom(round(self._width * 0.21) + trailing_space)

    def _size(self, text: str, width: int) -> int:
        """Fit one text segment to its allotted width."""
        return self._canvas.fit_font_size(text, self._type_size, max_width=width)

    def _center(self, line: str) -> None:
        self._canvas.text(
            line, x_factor=2, font_size=self._size(line, self._width - 2 * self._margin)
        )
        self._canvas.y += self._pitch

    def _right(self, line: str, *, end: float = 1.0, fill: int | None = None) -> None:
        pad = self._margin if end == 1.0 else round(self._width * (1 - end))
        self._canvas.text_right(
            line,
            font_size=self._size(line, self._width - pad - self._margin),
            pad=pad,
            fill=fill,
        )

    def _store(self) -> None:
        self._center(self._data.store)

    def _details(self) -> None:
        for line in (*self._data.address.splitlines(), self._data.phone, self._data.domain):
            self._center(line)
        self._canvas.y += round(self._width * 0.042)

    def _order(self) -> None:
        restaurant = self._data.restaurant
        if restaurant is None:
            return
        for line in (
            f"Order# {self._data.receipt_id}",
            f"Server: {restaurant.server}",
            f"Table: {restaurant.table}",
            f"Date: {self._data.date}, {self._data.time}",
        ):
            self._right(line)
            self._canvas.y += self._pitch

    def _rule(self) -> None:
        self._canvas.rule(font_size=self._type_size, pad=self._margin)
        self._canvas.y += round(self._pitch * 0.97)

    def _money_row(self, label: str, amount: float, *, strong: bool = False) -> None:
        self._canvas.text_at(
            label,
            x=self._margin,
            font_size=self._size(label, round(self._width * 0.64)),
        )
        value = f"${amount:.2f}"
        if strong:
            self._right(value, end=1.0 - (self._margin + 1) / self._width)
        self._right(value)
        self._canvas.y += self._pitch

    def _items(self) -> None:
        for item in self._data.items:
            self._money_row(item.name, item.total)

    def _summary(self) -> None:
        self._rule()
        self._money_row("Subtotal:", self._data.subtotal)
        self._money_row("Total Tax:", self._data.vat)
        self._rule()
        self._money_row("Total:", self._data.total, strong=True)

    def _balance(self) -> None:
        self._canvas.y += round(self._width * 0.105)
        self._money_row("Order Balance due:", self._data.total)

    def _gratuity(self) -> None:
        restaurant = self._data.restaurant
        if restaurant is None:
            return
        self._canvas.y += round(self._width * 0.159)
        self._center("Suggested Gratuity")
        self._right("%", end=0.126)
        self._right("Tip", end=0.659)
        self._right("Total")
        self._canvas.y += self._pitch

        for suggestion in restaurant.suggested_gratuity:
            label = f"{suggestion.rate:.2f}% of sale:"
            self._canvas.text_at(
                label,
                x=self._margin,
                font_size=self._size(label, round(self._width * 0.43)),
            )
            self._right(f"${suggestion.tip:.2f}", end=0.659)
            self._right("=", end=0.708)
            self._right(f"${suggestion.total:.2f}")
            self._canvas.y += self._pitch
