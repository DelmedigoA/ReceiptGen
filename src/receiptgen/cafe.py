"""Render a dense café point-of-sale receipt."""

from __future__ import annotations

from .canvas import Canvas
from .layout import Layout, Section
from .models import ReceiptData


class CafeRenderer:
    """Draw aligned quantity, rate, and amount columns with cash rounding."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Set up the receipt data and drawing context."""
        self.data = data
        self.layout = layout
        self.canvas = canvas
        self.width = layout.width
        self.margin = round(self.width * 0.145)
        self.rule_margin = round(self.width * 0.145)
        self.size = layout.text_size
        self.pitch = round(self.size * 1.12)

    def render(self) -> None:
        """Render all configured receipt sections."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.RECEIPT_ID: self._identity,
            Section.DATE: self._times,
            Section.SEPARATOR: self._rule,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.FOOTER: self._footer,
        }
        for section in self.layout.sections:
            handler = handlers.get(section)
            if handler:
                handler()
        self.canvas.crop_white_borders()
        self.canvas.pad_top(round(self.width * 0.025))
        self.canvas.pad_bottom(round(self.width * 0.08))

    def _center(self, value: str, *, size: int | None = None) -> None:
        self.canvas.text(value, x_factor=2, font_size=size or self.size)
        self.canvas.y += self.pitch

    def _left(self, value: str, x: int | None = None) -> None:
        self.canvas.text_at(value, x=self.margin if x is None else x, font_size=self.size)

    def _right(self, value: str, x: int | None = None) -> None:
        self.canvas.text_right(value, font_size=self.size, pad=self.margin if x is None else x)

    def _rule(self) -> None:
        self.canvas.rule(font_size=self.size, pad=self.rule_margin)
        self.canvas.y += round(self.pitch * 0.75)

    def _store(self) -> None:
        self._center(self.data.store, size=round(self.size * 1.35))

    def _details(self) -> None:
        for part in self.data.address.splitlines():
            self._center(part)
        self._center(
            f"GST No: SG-{self.data.receipt_id[-6:]}"
            if self.canvas.direction == "ltr"
            else f"עוסק: {self.data.receipt_id[-6:]}"
        )
        self._center(self.data.phone)
        self._center("Receipt" if self.canvas.direction == "ltr" else "קבלה")
        self._rule()

    def _identity(self) -> None:
        if self.canvas.direction == "rtl":
            self._center(f"קבלה {self.data.receipt_id}")
            self._center(f"קופאי: {self.data.cafe_cashier}")
            self._center(f"מלצר: {self.data.cafe_waiter}")
            self._rule()
            return
        self.canvas.text_at(
            f"Check No:{self.data.receipt_id}",
            x=round(self.width * 0.045),
            font_size=round(self.size * 0.82),
        )
        self.canvas.text_right(
            f"Order Time:{self.data.cafe_order_time}",
            font_size=round(self.size * 0.82),
            pad=self.margin,
        )
        self.canvas.y += self.pitch
        self._left("Terminal:Server", round(self.width * 0.045))
        self._right(f"Cashier:{self.data.cafe_cashier}")
        self.canvas.y += self.pitch

    def _times(self) -> None:
        if self.canvas.direction == "rtl":
            self._center(f"תאריך: {self.data.date} {self.data.time}")
            return
        self._center(f"Date:{self.data.date} {self.data.time}")
        self._center(f"Waiter:{self.data.cafe_waiter}")

    def _items(self) -> None:
        if self.canvas.direction == "rtl":
            self.canvas.text_right("שם פריט", font_size=self.size, pad=round(self.width * 0.05))
            self._left("סה״כ", round(self.width * 0.05))
            self._left("מחיר", round(self.width * 0.19))
            self._left("כמות", round(self.width * 0.32))
            self.canvas.y += self.pitch
            self._rule()
            for item in self.data.items:
                self.canvas.text_right(item.name, font_size=self.size, pad=round(self.width * 0.05))
                self._left(f"{item.total:.2f}", round(self.width * 0.05))
                self._left(f"{item.unit_price:.2f}", round(self.width * 0.19))
                self._left(str(int(item.quantity)), round(self.width * 0.32))
                self.canvas.y += self.pitch
            self._rule()
            return
        self.rule_margin = round(self.width * 0.045)
        self._left("NAME", round(self.width * 0.045))
        self._right("AMT")
        self._right("RATE", round(self.width * 0.27))
        self._right("QTY", round(self.width * 0.43))
        self.canvas.y += self.pitch
        self._rule()
        for item in self.data.items:
            quantity = int(item.quantity)
            self._left(item.name[:18], round(self.width * 0.07))
            self._right(f"{item.total:.2f}")
            self._right(f"{item.unit_price:.2f}", round(self.width * 0.27))
            self._right(str(quantity), round(self.width * 0.43))
            self.canvas.y += self.pitch
        self._rule()

    def _money(self, label: str, cents: int, *, bold_size: int | None = None) -> None:
        if self.canvas.direction == "rtl":
            self.canvas.text_right(label, font_size=self.size, pad=self.margin)
            self.canvas.text_at(
                f"{cents / 100:.2f}",
                x=self.margin,
                font_size=bold_size or self.size,
            )
            self.canvas.y += self.pitch
            return
        self._left(label)
        if bold_size:
            self.canvas.text_right(f"S$ {cents / 100:.2f}", font_size=bold_size, pad=self.margin)
        else:
            self._right(f"{cents / 100:.2f}")
        self.canvas.y += self.pitch

    def _summary(self) -> None:
        if self.canvas.direction == "rtl":
            self._money("סה״כ ביניים:", round(self.data.subtotal * 100))
            self._money("עיגול+", max(self.data.cafe_rounding_cents or 0, 0))
            self._money("עיגול-", min(self.data.cafe_rounding_cents or 0, 0))
            self._money("מע״מ 9%", self.data.cafe_tax_cents or 0)
            self._money("סה״כ:", round(self.data.total * 100), bold_size=round(self.size * 1.55))
            self._rule()
            return
        self._money("Sub Total:", round(self.data.subtotal * 100))
        self._money("Round+", max(self.data.cafe_rounding_cents or 0, 0))
        self._money("Round-", min(self.data.cafe_rounding_cents or 0, 0))
        self._money("Tax: GST 9%", self.data.cafe_tax_cents or 0)
        self._money("Total:", round(self.data.total * 100), bold_size=round(self.size * 1.55))
        self._rule()

    def _payment(self) -> None:
        if self.canvas.direction == "rtl":
            self._money("תשלום", self.data.cafe_tender_cents or 0)
            self._rule()
            return
        self._money(self.data.payment_method or "NETS", self.data.cafe_tender_cents or 0)
        self._rule()

    def _footer(self) -> None:
        if self.canvas.direction == "rtl":
            self._money("שולם:", self.data.cafe_tender_cents or 0)
            self._money("עודף:", self.data.cafe_change_cents or 0)
            return
        self._money("Tendered :", self.data.cafe_tender_cents or 0)
        self._money("Change   :", self.data.cafe_change_cents or 0)
