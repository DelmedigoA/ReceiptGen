"""Typeset a self-order kiosk ticket and its card terminal slip."""

from __future__ import annotations

from .canvas import Canvas
from .layout import Layout, LayoutPreset, Section
from .models import ReceiptData


class KioskRenderer:
    """Render the queue number, order, totals, and terminal authorization block."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Derive print metrics from the paper width and selected language."""
        self._data = data
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._hebrew = layout.preset is LayoutPreset.KIOSK_HEBREW
        self._margin = round(self._width * 0.045)
        self._content = self._width - 2 * self._margin
        self._size = max(6, round(layout.text_size * 0.95))
        self._pitch = max(round(self._width * 0.055), round(self._size * 1.65))
        self._buzz_size = round(self._size * 1.7)

    def render(self) -> None:
        """Draw the ticket in section order, then crop to the printed content."""
        handlers = {
            Section.ORDER_NUMBER: self._order_number,
            Section.STORE: self._store,
            Section.RECEIPT_ID: self._receipt_id,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.CARD_SLIP: self._card_slip,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.030))
        self._canvas.pad_bottom(round(self._width * 0.050))

    def _advance(self, factor: float = 1.0) -> None:
        """Move below the previous line by a fraction of the row pitch."""
        self._canvas.y += round(self._pitch * factor)

    def _center(self, text: str, *, size: int | None = None) -> None:
        """Draw one centered line and advance."""
        font_size = self._canvas.fit_font_size(
            text,
            self._size if size is None else size,
            max_width=self._content,
        )
        self._canvas.text(text, x_factor=2, font_size=font_size)
        self._advance()

    def _start(self, text: str, *, size: int | None = None, indent: int = 0) -> None:
        """Draw one line at the reading edge and advance."""
        font_size = self._canvas.fit_font_size(
            text,
            self._size if size is None else size,
            max_width=self._content - indent,
        )
        if self._hebrew:
            self._canvas.text_right(text, font_size=font_size, pad=self._margin + indent)
        else:
            self._canvas.text_at(text, x=self._margin + indent, font_size=font_size)
        self._advance()

    def _row(
        self,
        label: str,
        value: str,
        *,
        indent: int = 0,
        value_fraction: float = 0.22,
    ) -> None:
        """Draw a label and its amount on one line, mirrored for Hebrew."""
        value_width = round(self._width * value_fraction)
        label_size = self._canvas.fit_font_size(
            label,
            self._size,
            max_width=self._content - value_width - round(self._width * 0.02),
        )
        value_size = self._canvas.fit_font_size(
            value,
            self._size,
            max_width=value_width,
        )
        if self._hebrew:
            self._canvas.text_right(label, font_size=label_size, pad=self._margin + indent)
            self._canvas.text_at(
                value,
                x=self._margin,
                font_size=value_size,
                direction="ltr" if value.isascii() else None,
            )
        else:
            self._canvas.text_at(label, x=self._margin + indent, font_size=label_size)
            self._canvas.text_right(value, font_size=value_size, pad=self._margin)
        self._advance()

    def _dash(self) -> None:
        """Draw the dashed rule that separates major kiosk blocks."""
        self._advance(0.35)
        self._canvas.dashed_rule(
            pad=self._margin,
            dash=max(5, self._width // 55),
            gap=max(4, self._width // 75),
        )
        self._advance(0.55)

    def _double(self) -> None:
        """Draw the double rule that ends a kiosk block."""
        self._canvas.double_rule(pad=self._margin, gap=max(2, self._width // 150))
        self._advance(0.65)

    def _order_number(self) -> None:
        """Print the queue number framed by dashed rules."""
        kiosk = self._data.kiosk
        if kiosk is None:
            return
        self._canvas.y += round(self._width * 0.018)
        self._dash()
        buzz = f"מספר תור: {kiosk.buzz_number}" if self._hebrew else f"Buzz No: {kiosk.buzz_number}"
        self._center(buzz, size=self._buzz_size)
        self._dash()
        self._center(f"({kiosk.order_type})")
        self._dash()

    def _store(self) -> None:
        """Print the merchant name and single-line address."""
        self._canvas.y += round(self._width * 0.010)
        self._center(self._data.store)
        self._center(self._data.address)
        self._double()

    def _receipt_id(self) -> None:
        """Print the kiosk timestamp, kiosk reference, and receipt number."""
        kiosk = self._data.kiosk
        if kiosk is None:
            return
        timestamp = f"{self._data.date} {self._data.time} at Kiosk {self._data.checkout}"
        reference = f"Kiosk Ref. No: {kiosk.kiosk_ref}"
        receipt = f"Receipt No: {self._data.receipt_id}"
        if self._hebrew:
            timestamp = f"{self._data.date} {self._data.time} בקיוסק {self._data.checkout}"
            reference = f"מספר קיוסק: {kiosk.kiosk_ref}"
            receipt = f"מספר קבלה: {self._data.receipt_id}"
        self._start(timestamp, size=round(self._size * 0.92))
        self._start(reference, size=round(self._size * 0.92))
        self._start(receipt, size=round(self._size * 0.92))
        self._double()

    def _items(self) -> None:
        """Print quantity-prefixed item rows and indented modifier rows."""
        for item in self._data.items:
            quantity = f"{item.quantity:.0f}"
            label = f"{quantity} x {item.name}"
            self._row(label, f"{item.total:.2f}")
            for modifier in item.modifiers:
                amount = "" if modifier.total is None else f"{modifier.total:.2f}"
                self._row(modifier.name, amount, indent=round(self._width * 0.045))

    def _summary(self) -> None:
        """Print the inclusive-tax summary and the grand total."""
        rate = f"{self._data.vat_rate * 100:.0f}%"
        self._dash()
        tax_label = f"כולל מע״מ {rate}:" if self._hebrew else f"Inc. {rate} GST:"
        total_label = "סה״כ לתשלום:" if self._hebrew else "Grand Total :"
        self._row(tax_label, f"{self._data.vat:.2f}")
        self._row(total_label, f"{self._data.total:.2f}")
        self._double()

    def _payment(self) -> None:
        """Print the settled card amount before the terminal block."""
        label = "כרטיס אשראי:" if self._hebrew else "CreditCard :"
        self._row(label, f"{self._data.total:.2f}")
        self._double()

    def _card_slip(self) -> None:
        """Print the card terminal authorization fields."""
        kiosk = self._data.kiosk
        if kiosk is None:
            return
        if self._hebrew:
            rows = (
                ("תאריך ושעה", f"{self._data.date} {self._data.time}"),
                ("קוד אישור:", kiosk.approval),
                ("סטטוס:", "מאושר"),  # noqa: RUF001
                ("מספר בית עסק:", kiosk.merchant_id),
                ("מספר מסוף:", kiosk.terminal_id),
                ("סוג כרטיס:", kiosk.card_brand),
                ("מספר כרטיס:", f"************{kiosk.card_last4}"),
                ("סכום עסקה:", f"{self._data.total:.2f}"),
                ("סוג עסקה:", kiosk.transaction_type),
            )
        else:
            rows = (
                ("Date & Time", f"{self._data.date} {self._data.time}"),
                ("Approval Code :", kiosk.approval),
                ("Status :", "APPROVAL"),
                ("Merchant ID :", kiosk.merchant_id),
                ("Terminal ID :", kiosk.terminal_id),
                ("Card Name :", kiosk.card_brand),
                ("Card Number :", f"************{kiosk.card_last4}"),
                ("Trans Amount :", f"{self._data.total:.2f}"),
                ("Transaction Type :", kiosk.transaction_type),
            )
        for label, value in rows:
            self._row(label, value, value_fraction=0.62)
        self._dash()

    def _footer(self) -> None:
        """Print the closing courtesy line."""
        self._center(
            "תודה. נא לשמור את הקבלה." if self._hebrew else "Thank you. Please keep this receipt."
        )
