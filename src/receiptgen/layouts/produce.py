"""Typeset the produce-market receipt."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from ..layout import Layout, Section
from ..models import ReceiptData
from ..rendering.canvas import Canvas


def _produce_crate(height: int) -> Image.Image:
    """Draw an original market mark sized for a compact receipt header."""
    mark = Image.new("L", (64, 76))
    draw = ImageDraw.Draw(mark)
    draw.ellipse((9, 21, 37, 52), fill=255)
    draw.ellipse((25, 18, 55, 52), fill=255)
    draw.line(((26, 29), (23, 13)), fill=255, width=4)
    draw.line(((41, 29), (42, 12)), fill=255, width=4)
    draw.ellipse((11, 5, 28, 15), fill=255)
    draw.ellipse((39, 3, 56, 14), fill=255)
    draw.polygon(((2, 43), (61, 43), (55, 73), (8, 73)), fill=255)
    draw.line(((4, 53), (59, 53)), fill=0, width=4)
    draw.line(((6, 64), (57, 64)), fill=0, width=4)
    return mark.resize((round(height * mark.width / mark.height), height), Image.Resampling.LANCZOS)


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
        self._type_size = round(layout.text_size * 1.08)
        self._pitch = max(round(self._width * 0.043), round(self._type_size * 0.88))
        self._detail_pitch = max(round(self._width * 0.036), round(self._type_size * 0.72))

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

    def _center(self, text: str) -> None:
        size = self._canvas.fit_font_size(
            text, self._type_size, max_width=self._width - 2 * self._margin
        )
        self._canvas.text(text, x_factor=2, font_size=size)
        self._canvas.y += self._pitch

    def _left(self, text: str, *, detail: bool = False) -> None:
        x = self._margin + round(self._width * 0.058) if detail else self._margin
        preferred_size = round(self._type_size * 0.80) if detail else self._type_size
        size = self._canvas.fit_font_size(
            text, preferred_size, max_width=self._width - x - self._margin
        )
        self._canvas.text_at(text, x=x, font_size=size)
        self._canvas.y += self._detail_pitch if detail else self._pitch

    def _store(self) -> None:
        crate = _produce_crate(round(self._width * 0.168))
        name = self._data.store.upper()
        pad = round(self._width * 0.018)
        font = ImageFont.truetype(str(self._canvas.font_path), size=round(self._width * 0.093))
        stroke = max(1, round(self._width * 0.0045))
        left, top, right, bottom = font.getbbox(name, stroke_width=stroke)
        wordmark = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(wordmark).text((-left, -top), name, fill=255, font=font, stroke_width=stroke)
        name_width = min(wordmark.width, self._width - 2 * self._margin - crate.width - pad)
        wordmark = wordmark.resize((name_width, wordmark.height), Image.Resampling.LANCZOS)
        header = Image.new("L", (crate.width + pad + name_width, crate.height))
        header.paste(crate, (0, 0))
        header.paste(wordmark, (crate.width + pad, (crate.height - wordmark.height) * 2 // 3))
        self._canvas.center_mask(header)
        self._canvas.y += header.height + round(self._width * 0.05)

    def _details(self) -> None:
        for line in self._data.address.splitlines():
            self._center(line)
        self._center(f"Store #{self._data.branch} - {self._data.phone}")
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
        if strong:
            self._canvas.text_at(label, x=self._margin + 1, font_size=label_size, fill=0)
        self._canvas.text_at(label, x=self._margin, font_size=label_size)
        self._canvas.text_right(amount, font_size=amount_size, pad=self._width - right)
        self._canvas.y += self._pitch + (1 if strong else 0)

    def _items(self) -> None:
        self._canvas.y += round(self._width * 0.07)
        for item in self._data.items:
            self._amount_row(item.name.upper(), f"{item.total:.2f}", end=0.84)
            if item.weighed:
                self._left(f"{item.quantity:.2f}LB @ {item.unit_price:.2f}/LB", detail=True)
            elif item.quantity != 1:
                unit = "EA" if item.category == "produce" else ""
                rate = f"/{unit}" if unit else ""
                self._left(f"{item.quantity:.0f}{unit} @ {item.unit_price:.2f}{rate}", detail=True)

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
        count = f"ITEMS {self._checkout.item_count}"
        count_size = self._canvas.fit_font_size(count, self._type_size, max_width=self._width // 2)
        self._canvas.text_at(count, x=self._margin, font_size=count_size)
        cashier = self._checkout.cashier
        if cashier is not None:
            cashier_size = self._canvas.fit_font_size(
                cashier, self._type_size, max_width=round(self._width * 0.42)
            )
            self._canvas.text_right(cashier, font_size=cashier_size, pad=round(self._width * 0.06))
        self._canvas.y += self._pitch
        self._left(
            f"{self._data.date} {self._data.time}  "
            f"{self._data.branch} {self._data.checkout} {self._data.receipt_id}"
        )

    def _footer(self) -> None:
        self._canvas.y += round(self._width * 0.047)
        self._center("THANK YOU FOR SHOPPING AT")
        self._center(self._data.store.upper())
        self._center(f"www.{self._data.domain}")
