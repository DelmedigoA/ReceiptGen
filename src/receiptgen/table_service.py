"""Typeset a paid restaurant check with table details and a discount."""

from __future__ import annotations

from PIL import ImageDraw

from .canvas import Canvas
from .layout import Layout, Section
from .models import ReceiptData


class TableServiceRenderer:
    """Render the approved restaurant-check geometry with localized content."""

    _REFERENCE_WIDTH = 530

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store receipt data and drawing context."""
        if data.table_service is None:
            raise ValueError("a table-service layout needs table-service details")
        self._data = data
        self._check = data.table_service
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._scale = self._width / self._REFERENCE_WIDTH
        self._rtl = canvas.direction == "rtl"
        self._currency = "₪" if self._rtl else "$"

    def render(self) -> None:
        """Draw the fixed receipt anatomy and retain the reference paper size."""
        sections = set(self._layout.sections)
        extra_rows = max(0, len(self._data.items) - 3) if Section.ITEMS in sections else 0
        content_shift = extra_rows * 34
        if Section.STORE in sections:
            self._logo()
            self._center(self._data.store, 252, 21)
        if Section.DETAILS in sections:
            address = self._data.address.splitlines()
            lines = (
                (*address, self._data.phone, "חשבון עסקה")
                if self._rtl
                else (*address, self._data.phone, f"{self._data.fax} (Fax)")
            )
            for y, text in zip((281, 309, 337, 365), lines, strict=False):
                self._center(text, y, 21)
            self._rule(398)
        if Section.ORDER_NUMBER in sections:
            if self._rtl:
                order_lines = (
                    (412, f"שולחן {self._check.table}", 20),
                    (440, f"הזמנה {self._check.order_number}", 22),
                    (470, f"{self._check.guests} סועדים", 20),
                )
            else:
                order_lines = (
                    (412, f"TABLE {self._check.table}", 20),
                    (440, f"ORDER #{self._check.order_number}", 22),
                    (470, f"{self._check.guests} Guests", 20),
                )
            for y, text, size in order_lines:
                self._center(text, y, size)
            self._rule(503)
        if Section.RECEIPT_ID in sections or Section.DATE in sections:
            self._invoice()
            self._rule(565)
        if Section.ITEMS in sections:
            self._items()
            self._rule(680 + content_shift)
        if Section.SUMMARY in sections:
            self._summary(content_shift)
        if Section.FOOTER in sections:
            saved = (
                f"חסכת היום {self._currency}{self._check.saved:.2f}"
                if self._rtl
                else f"You have saved : {self._currency}{self._check.saved:.2f}"
            )
            self._center(saved, 873 + content_shift, 23)

    def _at(self, value: int) -> int:
        return round(value * self._scale)

    def _font_size(self, size: int, text: str, width: int) -> int:
        return self._canvas.fit_font_size(text, self._at(size), max_width=self._at(width))

    def _center(self, text: str, y: int, size: int, *, max_width: int = 494) -> None:
        self._canvas.y = self._at(y)
        self._canvas.text(
            text,
            x_factor=2,
            font_size=self._font_size(size, text, max_width),
        )

    def _left(self, text: str, y: int, size: int, *, x: int = 20) -> None:
        font_size = self._font_size(size, text, self._width - self._at(x) * 2)
        self._canvas.y = self._at(y)
        self._canvas.text_at(text, x=self._at(x), font_size=font_size, direction="ltr")

    def _right(self, text: str, y: int, size: int, *, edge: int = 510, rtl: bool = False) -> None:
        font_size = self._font_size(size, text, edge - 20)
        width = self._canvas._font(font_size).getlength(text)
        self._canvas.y = self._at(y)
        self._canvas.text_at(
            text,
            x=self._at(edge) - round(width),
            font_size=font_size,
            direction="rtl" if rtl else "ltr",
        )

    def _logo(self) -> None:
        """Draw the approved original leaf mark, separate from the wordmark."""

        def point(x: int, y: int) -> tuple[int, int]:
            return self._at(x), self._at(y)

        draw = ImageDraw.Draw(self._canvas.image)
        ink = self._canvas.ink
        draw.ellipse((point(170, 53), point(360, 243)), fill=ink)
        draw.ellipse((point(186, 69), point(344, 227)), outline=255, width=max(1, self._at(4)))
        leaf = [
            (265, 92),
            (237, 118),
            (229, 151),
            (242, 177),
            (265, 190),
            (288, 177),
            (301, 151),
            (293, 118),
        ]
        draw.polygon([point(x, y) for x, y in leaf], fill=255)
        draw.line([point(265, 182), point(265, 115)], fill=ink, width=max(1, self._at(4)))
        draw.line([point(265, 154), point(245, 136)], fill=ink, width=max(1, self._at(3)))
        draw.line([point(265, 143), point(282, 127)], fill=ink, width=max(1, self._at(3)))

    def _rule(self, y: int) -> None:
        left, right = self._at(18), self._at(512)
        self._canvas._ensure_height(self._at(y + 5))
        draw = ImageDraw.Draw(self._canvas.image)
        draw.line((left, self._at(y), right, self._at(y)), fill=90, width=1)
        draw.line((left, self._at(y + 3), right, self._at(y + 3)), fill=185, width=1)

    def _invoice(self) -> None:
        datetime = f"{self._data.date} {self._data.time or ''}".strip()
        invoice = (
            f"חשבונית מספר {self._check.invoice}"
            if self._rtl
            else f"Invoice #{self._check.invoice}"
        )
        if self._rtl:
            self._right(invoice, 515, 16, rtl=True)
            self._left(datetime, 515, 16)
            self._right(f"מלצרית: {self._check.server}", 538, 17, rtl=True)
        else:
            self._left(invoice, 515, 16)
            self._right(datetime, 515, 16)
            self._left(self._check.server, 538, 17)

    def _items(self) -> None:
        for index, item in enumerate(self._data.items):
            y = 578 + index * 34
            amount = f"{self._currency}{item.total:.2f}"
            if self._rtl:
                self._left(amount, y, 21)
                self._right(f"{item.quantity:g}", y, 21, rtl=True)
                self._right(item.name, y, 21, edge=472, rtl=True)
            else:
                self._left(f"{item.quantity:g}", y, 21, x=18)
                self._left(item.name, y, 22, x=48)
                self._right(amount, y, 22)

    def _amount(self, label: str, amount: float, y: int) -> None:
        size = 23
        value = (
            f"-{self._currency}{abs(amount):.2f}" if amount < 0 else f"{self._currency}{amount:.2f}"
        )
        if self._rtl:
            self._left(value, y, size)
            self._right(label, y, size, rtl=True)
        else:
            self._right(label, y, size, edge=365, rtl=False)
            self._right(value, y, size, edge=510, rtl=False)

    def _summary(self, offset: int = 0) -> None:
        discount_label = (
            f"הנחת צהריים {self._check.discount_rate}%"
            if self._rtl
            else f"LUNCH DISCOUNT {self._check.discount_rate}% OFF :"
        )
        self._amount(
            "סכום ביניים" if self._rtl else "SUBTOTAL :", self._data.subtotal, 694 + offset
        )
        self._amount(discount_label, -self._check.discount, 729 + offset)
        if self._rtl:
            self._amount("לתשלום", self._data.total, 764 + offset)
            self._amount(f"כולל מע״מ {self._data.vat_rate:.0%}", self._data.vat, 799 + offset)
        else:
            self._amount("TAX :", self._data.vat, 764 + offset)
            self._amount("TOTAL :", self._data.total, 799 + offset)
