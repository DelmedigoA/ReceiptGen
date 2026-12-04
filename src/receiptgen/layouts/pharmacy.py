"""Typeset the clean English pharmacy pickup slip."""

from __future__ import annotations

from pathlib import Path

from ..layout import Layout, Section
from ..models import LineItem, ReceiptData
from ..rendering.canvas import Canvas


class PharmacyRenderer:
    """Render a monospaced pharmacy slip with an insured-total summary."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        canvas: Canvas,
        *,
        barcode_font_path: Path,
        barcode_width: int,
    ) -> None:
        """Store the slip data and calculate measurements in paper units."""
        if data.pharmacy is None:
            raise ValueError("a pharmacy slip needs patient and plan data")
        self._data = data
        self._checkout = data.pharmacy
        self._layout = layout
        self._canvas = canvas
        self._barcode_font_path = barcode_font_path
        self._barcode_width = barcode_width
        self._width = layout.width
        self._margin = round(layout.width * 0.075)
        self._end = layout.width - self._margin
        self._content_width = self._end - self._margin
        self._type_size = layout.text_size
        self._small = max(7, round(layout.width * 0.034))

    def render(self) -> None:
        """Render visible sections in layout order, then pad the cut edges."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._patient,
            Section.DATE: self._date,
            Section.RECEIPT_ID: self._register,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.BARCODE: self._barcode,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.055))
        self._canvas.pad_bottom(round(self._width * 0.070))

    def _center(self, text: str, *, size: int | None = None) -> None:
        """Draw a centered line fitted to the printable width."""
        preferred = self._type_size if size is None else size
        fitted = self._canvas.fit_font_size(text, preferred, max_width=self._content_width)
        self._canvas.text(text, x_factor=2, font_size=fitted)
        self._canvas.advance(round(self._width * 0.009))

    def _pair(self, label: str, value: str, *, size: int | None = None) -> None:
        """Draw a label on the left and its value flush right."""
        chosen = self._type_size if size is None else size
        self._canvas.text_at(label, x=self._margin, font_size=chosen)
        self._canvas.text_right(value, font_size=chosen, pad=self._margin)
        self._canvas.advance(round(self._width * 0.010))

    def _rule(self, char: str = "-") -> None:
        """Draw a character rule across the printable width."""
        self._canvas.rule(font_size=self._small, char=char, pad=self._margin)
        self._canvas.advance(round(self._width * 0.010))

    def _store(self) -> None:
        """Draw the drugstore wordmark, address, and phone number."""
        name_size = self._canvas.fit_font_size(
            self._data.store,
            round(self._width * 0.108),
            max_width=self._content_width,
        )
        self._canvas.text(self._data.store, x_factor=2, font_size=name_size)
        self._canvas.advance(round(self._width * 0.030))
        self._center("PHARMACY", size=round(self._width * 0.038))
        self._canvas.advance(round(self._width * 0.014))
        for line in self._data.address.splitlines():
            self._center(line, size=self._small)
        self._center(f"TEL {self._data.phone}", size=self._small)
        self._canvas.advance(round(self._width * 0.014))
        self._rule("=")

    def _patient(self) -> None:
        """Draw the patient, insurance plan, and prescriber panel."""
        self._canvas.advance(round(self._width * 0.012))
        self._pair("PATIENT", self._checkout.patient)
        self._pair("PLAN", self._checkout.plan)
        self._pair("PRESCRIBER", self._checkout.prescriber)
        self._rule("-")

    def _date(self) -> None:
        """Draw the fill date and time on one centered row."""
        timestamp = f"{self._data.date}   {self._data.time or ''}".rstrip()
        self._center(timestamp)

    def _register(self) -> None:
        """Draw the transaction, store, and register identifiers."""
        self._center(
            f"TX {self._data.receipt_id}   STORE {self._data.branch}   REG {self._data.checkout}",
            size=self._small,
        )

    def _items(self) -> None:
        """Print one prescription per name/amount row with a detail line."""
        self._canvas.advance(round(self._width * 0.012))
        self._pair("MEDICATION", "AMOUNT", size=self._small)
        self._rule("-")
        for item in self._data.items:
            self._draw_item(item)
        self._canvas.advance(round(self._width * 0.008))

    def _draw_item(self, item: LineItem) -> None:
        """Draw the medicine name, price, and prescription detail row."""
        name_width = round(self._content_width * 0.66)
        name_size = self._canvas.fit_font_size(item.name, self._type_size, max_width=name_width)
        self._canvas.text_at(item.name, x=self._margin, font_size=name_size)
        self._canvas.text_right(f"${item.total:.2f}", font_size=name_size, pad=self._margin)
        self._canvas.advance(round(self._width * 0.009))

        details = [f"QTY {item.quantity:.0f}"]
        if item.rx_number is not None:
            details.insert(0, f"RX {item.rx_number}")
        if item.days_supply is not None:
            details.append(f"DAYS {item.days_supply}")
        if item.refills is not None:
            details.append(f"REFILLS {item.refills}")
        line = "   ".join(details)
        detail_size = self._canvas.fit_font_size(
            line,
            self._small,
            max_width=self._content_width - round(self._width * 0.02),
        )
        self._canvas.text_at(
            line,
            x=self._margin + round(self._width * 0.02),
            font_size=detail_size,
        )
        self._canvas.advance(round(self._width * 0.014))

    def _summary(self) -> None:
        """Draw the cash subtotal, plan payment, patient share, and tax."""
        self._canvas.advance(round(self._width * 0.014))
        self._pair("SUBTOTAL", f"${self._data.subtotal:.2f}")
        self._pair("INSURANCE", f"-${self._checkout.insurance_paid:.2f}")
        self._pair("PATIENT PAY", f"${self._data.total:.2f}")
        self._pair("TAX", f"${self._data.vat:.2f}")
        self._rule("-")

    def _payment(self) -> None:
        """Draw the masked card, approval code, and charged amount."""
        self._canvas.advance(round(self._width * 0.010))
        card = f"{self._data.payment_method} **** {self._checkout.card_last_four}"
        self._center(card)
        self._pair("APPROVAL", self._checkout.approval)
        self._pair("CHARGED", f"${self._data.total:.2f}")

    def _barcode(self) -> None:
        """Draw the pickup barcode and its transaction caption."""
        self._canvas.advance(round(self._width * 0.020))
        self._center("RX PICKUP", size=self._small)
        self._canvas.advance(self._small)
        self._canvas.barcode(
            self._data.barcode,
            width=min(round(self._width * 0.62), self._barcode_width),
            font_path=self._barcode_font_path,
            bars_height=max(1, round(self._width * 0.095)),
        )
        self._canvas.advance(round(self._width * 0.008))
        self._center(f"TX {self._data.receipt_id}", size=self._small)

    def _footer(self) -> None:
        """Draw the pharmacist signature block and closing notices."""
        self._canvas.advance(round(self._width * 0.016))
        self._rule("=")
        self._center(f"PHARMACIST  {self._checkout.pharmacist}", size=self._small)
        self._center("COUNSELING AVAILABLE ON REQUEST", size=self._small)
        self._center("KEEP THIS RECEIPT FOR YOUR RECORDS", size=self._small)
        self._canvas.advance(round(self._width * 0.010))
        self._center("THANK YOU")
