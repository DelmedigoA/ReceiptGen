"""Typeset the general merchandise checkout receipt."""

from __future__ import annotations

from math import fsum
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .canvas import Canvas
from .layout import Layout, Section
from .models import ReceiptData
from .resources import language_dir


class RetailRenderer:
    """Render a compact register slip with mirrored Hebrew columns."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        canvas: Canvas,
        *,
        barcode_font_path: Path,
        barcode_width: int,
    ) -> None:
        """Store the checkout and calculate measurements in paper units."""
        if data.retail is None:
            raise ValueError("a retail receipt needs card checkout data")
        self._data = data
        self._checkout = data.retail
        self._layout = layout
        self._canvas = canvas
        self._barcode_font_path = barcode_font_path
        self._barcode_width = barcode_width
        self._rtl = canvas.direction == "rtl"
        self._width = layout.width
        self._margin = round(layout.width * 0.072)
        self._end = layout.width - self._margin
        self._type_size = layout.text_size
        self._pitch = max(round(layout.width * 0.038), layout.text_size)
        self._currency = "₪" if self._rtl else "$"

    def render(self) -> None:
        """Render visible sections in layout order and pad the cut edges."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.RECEIPT_ID: self._register,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.BARCODE: self._barcode,
            Section.DATE: self._date,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.21))
        self._canvas.pad_bottom(round(self._width * 0.09))

    def _label(self, english: str, hebrew: str) -> str:
        return hebrew if self._rtl else english

    def _center(self, text: str, *, ltr: bool = False) -> None:
        if ltr and self._rtl:
            text = f"\u2066{text}\u2069"
        size = self._canvas.fit_font_size(text, self._type_size, max_width=self._end - self._margin)
        self._canvas.text(text, x_factor=2, font_size=size)
        self._canvas.y += self._pitch

    def _strong_center(
        self, text: str, *, size: int, max_width: int, wordmark: bool = False
    ) -> None:
        """Use the merchant's display face for its heading and the till face for totals."""
        canvas = self._canvas
        face = (
            language_dir("hebrew") / "fonts/Heebo-ExtraBold.ttf" if wordmark else canvas.font_path
        )
        font = ImageFont.truetype(str(face), size=max(6, size))
        stroke = 0 if wordmark else max(1, round(size * 0.027))
        box = font.getbbox(text, direction=canvas.direction, stroke_width=stroke)
        left, top, right, bottom = box
        if right <= left or bottom <= top:
            return
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text(
            (-left, -top),
            text,
            font=font,
            fill=255,
            direction=canvas.direction,
            stroke_width=stroke,
        )
        if mask.width > max_width:
            mask = mask.resize(
                (max_width, mask.height),
                Image.Resampling.LANCZOS,
            )
        canvas.center_mask(mask)
        canvas.advance(round(self._width * 0.023))

    def _cell(
        self,
        text: str,
        start: int,
        end: int,
        *,
        trailing: bool = False,
        ltr: bool = False,
    ) -> None:
        """Position a fitted cell by its edges in reading order."""
        size = self._canvas.fit_font_size(text, self._type_size, max_width=end - start)
        left, right = (self._width - end, self._width - start) if self._rtl else (start, end)
        if self._rtl != trailing:
            self._canvas.text_right(text, font_size=size, pad=self._width - right)
        else:
            self._canvas.text_at(text, x=left, font_size=size, direction="ltr" if ltr else None)

    def _store(self) -> None:
        name = self._data.store if self._rtl else self._data.store.upper()
        self._strong_center(
            name,
            size=round(self._width * 0.124),
            max_width=round(self._width * 0.72),
            wordmark=True,
        )
        self._strong_center(
            self._label("Everyday goods for home.", "הכול לבית, בכל יום."),
            size=round(self._width * 0.056),
            max_width=round(self._width * 0.63),
            wordmark=True,
        )
        self._canvas.y += round(self._width * 0.025)

    def _details(self) -> None:
        self._center(self._label("CUSTOMER SERVICE", "שירות לקוחות"))
        for line in self._data.address.replace(", ", "\n").splitlines():
            self._center(line if self._rtl else line.upper())
        self._center(f"{self._label('ASSOCIATE', 'נציג שירות')} {self._checkout.operator}")
        self._center(self._data.phone, ltr=True)
        self._canvas.y += round(self._width * 0.012)

    def _register(self) -> None:
        span = self._end - self._margin
        fields = (
            (self._label("ST", "סניף"), self._data.branch),
            (self._label("OP", "קופאי"), self._checkout.operator),
            (self._label("TE", "קופה"), self._data.checkout),
            (self._label("TR", "עסקה"), self._data.receipt_id),
        )
        for index, (label, value) in enumerate(fields):
            start = self._margin + round(span * index / len(fields))
            end = self._margin + round(span * (index + 1) / len(fields))
            self._cell(f"{label}# {value}", start, end - max(1, round(self._width * 0.012)))
        self._canvas.y += self._pitch

    def _items(self) -> None:
        items = self._data.items
        for index, item in enumerate(items):
            if len(items) >= 3 and index == len(items) - 1:
                self._amount(
                    self._label("SUBTOTAL", "סכום ביניים"),
                    fsum(row.total for row in items[:index]),
                )
            name = item.name if self._rtl else item.name.upper()
            self._cell(name, self._margin, round(self._width * 0.343))
            self._cell(item.code, round(self._width * 0.355), round(self._width * 0.663), ltr=True)
            self._cell(
                f"{item.total:.2f}",
                round(self._width * 0.67),
                round(self._width * 0.83),
                trailing=True,
                ltr=True,
            )
            if self._data.vat_rate:
                self._cell("X", round(self._width * 0.846), self._end)
            self._canvas.y += self._pitch

    def _amount(self, label: str, amount: float) -> None:
        self._cell(label, self._margin, round(self._width * 0.63), trailing=True)
        self._cell(
            f"{self._currency}{amount:.2f}",
            round(self._width * 0.64),
            round(self._width * 0.83),
            trailing=True,
            ltr=True,
        )
        self._canvas.y += self._pitch

    def _summary(self) -> None:
        data = self._data
        self._amount(self._label("SUBTOTAL", "סכום ביניים"), data.subtotal)
        rate = f"{data.vat_rate:.3%}".rstrip("%").rstrip("0").rstrip(".")
        self._amount(f"{self._label('TAX', 'מס')} {rate}%", data.vat)
        self._amount(self._label("TOTAL", "סה״כ"), data.total)
        self._amount(self._label(f"{data.payment_method} TEND", "תשלום בכרטיס"), data.total)

    def _payment(self) -> None:
        self._canvas.y += round(self._width * 0.035)
        card = f"{self._data.payment_method or ''} **** {self._checkout.card_last_four}".lstrip()
        if self._rtl:
            card = f"\u2066{card}\u2069"
        for text in (
            f"{self._label('CARD', 'כרטיס')} {card}",
            f"{self._label('APPROVAL', 'אישור')} {self._checkout.approval}",
            f"{self._label('TRANS ID', 'מספר עסקה')} - {self._data.receipt_id}",
            self._label("VALIDATION - OK", "אימות - תקין"),
            f"{self._label('PAYMENT SERVICE', 'שירות תשלום')} - {self._data.payment_method}",
        ):
            self._cell(text, self._margin, self._end)
            self._canvas.y += self._pitch
        self._amount(self._label("CHANGE DUE", "עודף"), 0)

    def _barcode(self) -> None:
        self._canvas.y += round(self._width * 0.042)
        count = int(sum(item.quantity for item in self._data.items))
        label = self._label("# ITEMS SOLD", "מספר פריטים")
        self._strong_center(
            f"{label} {count}",
            size=round(self._width * 0.078),
            max_width=round(self._width * 0.84),
        )
        code = self._data.barcode
        grouped = " ".join(code[i : i + 4] for i in range(0, len(code), 4))
        if self._rtl:
            grouped = f"\u2066{grouped}\u2069"
        self._center(f"{self._label('TC#', 'אסמכתה')} {grouped}")
        self._canvas.y += round(self._width * 0.012)
        self._canvas.barcode(
            self._data.barcode,
            width=min(round(self._width * 0.86), self._barcode_width),
            font_path=self._barcode_font_path,
            bars_height=max(1, round(self._width * 0.11)),
        )
        self._canvas.advance(2)
        self._center(self._label("KEEP THIS RECEIPT", "יש לשמור את הקבלה"))
        self._center(self._label("FOR RETURNS OR EXCHANGES", "להחזרות או להחלפות"))

    def _date(self) -> None:
        self._center(f"{self._data.date}   {self._data.time or ''}".rstrip(), ltr=True)

    def _footer(self) -> None:
        self._canvas.y += round(self._width * 0.033)
        self._center(self._label("*** CUSTOMER COPY ***", "*** העתק ללקוח ***"))
