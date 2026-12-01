"""Typeset the produce-market receipt."""

from __future__ import annotations

from .canvas import Canvas
from .layout import Layout, Section
from .models import ReceiptData


class ProduceRenderer:
    """Flow a compact market header, item list, and cash closeout."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the receipt and derive the print metrics from the paper width."""
        if data.produce is None:
            raise ValueError("a produce receipt needs market checkout data")
        self._data = data
        self._checkout = data.produce
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(self._width * 0.042)
        self._type_size = layout.text_size
        self._pitch = max(round(self._width * 0.045), self._type_size)

    def render(self) -> None:
        """Render the chosen sections and fit the paper height to the printed rows."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.RECEIPT_ID: self._transaction,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        top = 0.15 if self._layout.sections[:1] == (Section.STORE,) else 0.055
        self._canvas.pad_top(round(self._width * top))
        self._canvas.pad_bottom(round(self._width * 0.055))

    def _center(self, text: str, *, size: int | None = None, fill: int | None = None) -> None:
        size = self._canvas.fit_font_size(
            text, size or self._type_size, max_width=self._width - 2 * self._margin
        )
        self._canvas.text(text, x_factor=2, font_size=size, fill=fill)
        self._canvas.y += max(size, self._pitch)

    def _left(self, text: str, *, indent: int = 0) -> None:
        x = self._margin + indent
        size = self._canvas.fit_font_size(
            text, self._type_size, max_width=self._width - x - self._margin
        )
        self._canvas.text_at(text, x=x, font_size=size)
        self._canvas.y += self._pitch

    def _store(self) -> None:
        self._center(self._data.store.upper(), size=round(self._type_size * 2.15), fill=0)
        self._canvas.y += round(self._width * 0.09)

    def _details(self) -> None:
        for line in self._data.address.splitlines():
            self._center(line)
        self._center(f"STORE #{self._data.branch} - {self._data.phone}")
        self._canvas.y += round(self._width * 0.05)
        self._center(self._checkout.hours)

    def _amount_row(self, label: str, amount: str, *, end: float, strong: bool = False) -> None:
        value_width = round(self._width * 0.22)
        right = round(self._width * end)
        text_width = right - self._margin - value_width
        label_size = self._canvas.fit_font_size(
            label,
            round(self._type_size * 1.10) if strong else self._type_size,
            max_width=text_width,
        )
        amount_size = self._canvas.fit_font_size(amount, self._type_size, max_width=value_width)
        self._canvas.text_at(
            label, x=self._margin, font_size=label_size, fill=0 if strong else None
        )
        self._canvas.text_right(amount, font_size=amount_size, pad=self._width - right)
        self._canvas.y += max(self._pitch, label_size)

    def _items(self) -> None:
        self._canvas.y += round(self._width * 0.07)
        indent = round(self._width * 0.078)
        for item in self._data.items:
            self._amount_row(item.name.upper(), f"{item.total:.2f}", end=0.84)
            if item.weighed:
                self._left(f"{item.quantity:.2f} LB @ ${item.unit_price:.2f}/LB", indent=indent)
            elif item.quantity != 1:
                self._left(f"{item.quantity:.0f} EA @ ${item.unit_price:.2f}/EA", indent=indent)

    def _summary(self) -> None:
        self._canvas.y += round(self._width * 0.06)
        self._amount_row("SUBTOTAL", f"${self._data.subtotal:.2f}", end=0.94)
        if self._data.vat:
            self._amount_row("TAX", f"${self._data.vat:.2f}", end=0.94)
        self._amount_row("TOTAL", f"${self._data.total:.2f}", end=0.94, strong=True)

    def _payment(self) -> None:
        self._amount_row(
            self._data.payment_method or "CASH",
            f"${self._checkout.cash_tendered:.2f}",
            end=0.94,
            strong=True,
        )
        self._amount_row("CHANGE", f"${self._checkout.change:.2f}", end=0.94)

    def _transaction(self) -> None:
        self._canvas.y += round(self._width * 0.06)
        self._left(f"ITEMS {self._checkout.item_count}")
        self._left(
            f"{self._data.date} {self._data.time}  "
            f"{self._data.branch} {self._data.checkout} {self._data.receipt_id}"
        )

    def _footer(self) -> None:
        self._canvas.y += round(self._width * 0.047)
        self._center("THANK YOU FOR SHOPPING AT")
        self._center(self._data.store.upper())
        self._center(self._data.domain)
