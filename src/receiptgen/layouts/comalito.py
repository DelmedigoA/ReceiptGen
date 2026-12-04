"""Render the approved Comalito dine-in receipt anatomy."""

from __future__ import annotations

from PIL import ImageDraw

from ..models import ReceiptData
from ..rendering.canvas import Canvas


class ComalitoRenderer:
    """Draw the centered mark, unpaid order block, totals, and merchant footer."""

    def __init__(self, data: ReceiptData, canvas: Canvas) -> None:
        """Store the generated order and drawing surface."""
        if data.comalito is None:
            raise ValueError("Comalito rendering requires Comalito order details")
        self.data = data
        self.check = data.comalito
        self.canvas = canvas
        self.width = canvas.width
        self.margin = round(self.width * 0.071)
        self.size = 19
        self.pitch = 25
        self.canvas.y = 46

    def render(self) -> None:
        """Draw each printed zone in the approved sequence."""
        self._center("Comalito", 19, bold=True)
        self._center(f"{self.data.time}, {self.data.date}", 21)
        self.canvas.y = 117
        self._logo()
        self.canvas.y = 294
        self._center("COMALITO", 42, bold=True)
        self.canvas.y = 366
        self._left(f"Order #{self.data.receipt_id}", bold=True)
        self._right("Unpaid", bold=True)
        self.canvas.y = 391
        self._left(f"Dine in ({self.check.table})")
        self._right(f"{self.check.guests} guests")
        self._rule(420)
        self.canvas.y = 457
        for item in self.data.items:
            self._left(f"1x  {item.name}")
            self._right(f"${item.total:.2f}")
            self.canvas.y += self.pitch
        self.canvas.y = max(self.canvas.y + 40, 550)
        self._money("Subtotal", self.data.subtotal)
        self._money("Service charge", self.check.service_charge)
        self._money("GST", self.data.vat)
        self._rule(631)
        self.canvas.y = 651
        self._money("Total payable", self.data.total)
        self._rule(686)
        self.canvas.y = 729
        self._center("Comalito", 20, bold=True)
        self._center(f"UEN: {self.check.uen}", 20, bold=True)
        self.canvas.y = 806
        self._center("42 Ember Lane, Singapore", 21)
        self._center("Email: hello@comalito.example", 20)
        self.canvas.y = 874
        self._center("Ask us what's on the griddle", 20)
        self._center("next time you visit :)", 20)
        self.canvas.crop_white_borders()
        self.canvas.pad_top(0)
        self.canvas.pad_bottom(12)

    def _font(self, text: str, size: int, width: int | None = None) -> int:
        return self.canvas.fit_font_size(
            text, size, max_width=width or self.width - 2 * self.margin
        )

    def _center(self, text: str, size: int, *, bold: bool = False) -> None:
        if bold:
            size += 1
        self.canvas.text(text, x_factor=2, font_size=self._font(text, size))
        self.canvas.y += self.pitch

    def _left(self, text: str, *, bold: bool = False) -> None:
        size = self._font(text, self.size + int(bold), round(self.width * 0.7))
        self.canvas.text_at(text, x=self.margin, font_size=size, direction="ltr")

    def _right(self, text: str, *, bold: bool = False) -> None:
        size = self._font(text, self.size + int(bold), round(self.width * 0.4))
        self.canvas.text_right(text, font_size=size, pad=self.margin)

    def _money(self, label: str, amount: float) -> None:
        self._left(label)
        self._right(f"${amount:.2f}")
        self.canvas.y += self.pitch

    def _rule(self, y: int) -> None:
        self.canvas.y = y
        self.canvas.rule(font_size=self.size, pad=self.margin)

    def _logo(self) -> None:
        draw = ImageDraw.Draw(self.canvas.image)
        ink = self.canvas.ink
        left = (self.width - 168) // 2
        top = self.canvas.y
        draw.rounded_rectangle((left, top, left + 168, top + 168), radius=34, outline=ink, width=5)
        draw.rounded_rectangle(
            (left + 9, top + 9, left + 159, top + 159), radius=27, outline=ink, width=4
        )
        draw.ellipse((left + 60, top + 30, left + 108, top + 78), fill=ink)
        draw.arc((left + 36, top + 64, left + 132, top + 125), 0, 180, fill=ink, width=7)
        draw.line((left + 48, top + 122, left + 120, top + 122), fill=ink, width=4)
        draw.line((left + 49, top + 136, left + 119, top + 136), fill=ink, width=3)
        self.canvas.y += 168
