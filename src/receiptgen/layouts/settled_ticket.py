"""Render a settled restaurant ticket with a compact print hierarchy."""

from __future__ import annotations

from ..layout import Layout, Section
from ..models import ReceiptData, SettledTicketDetails
from ..rendering.canvas import Canvas


class SettledTicketRenderer:
    """Typeset a fictional phone order as a flat English receipt."""

    _REFERENCE_WIDTH = 650
    _CONTENT_LEFT = 24
    _CONTENT_RIGHT = 626

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the receipt data and canvas for the settled-ticket renderer."""
        if data.settled_ticket is None:
            raise ValueError("a settled-ticket layout needs settled-ticket details")
        self._data = data
        self._ticket: SettledTicketDetails = data.settled_ticket
        self._layout = layout
        self._canvas = canvas
        self._scale = layout.width / self._REFERENCE_WIDTH

    def render(self) -> None:
        """Draw configured sections and trim the paper to its content."""
        sections = set(self._layout.sections)
        if Section.STORE in sections:
            self._center(self._data.store, 78, 36)
            for index, line in enumerate(self._data.address.splitlines()):
                self._center(line, 112 + index * 27, 28)
            self._center(self._data.phone, 168, 27)
        if Section.DETAILS in sections:
            self._paired_bold(
                "Server:", self._ticket.server, "Station:", str(self._ticket.station), y=207
            )
            self._rule(245)
        if Section.ORDER_NUMBER in sections:
            self._row(f"Order #: {self._ticket.order_number}", "Phone Order", 268)
            self._row("Customer Name:", self._ticket.customer_name, 296)
            self._row(f"Guests: {self._ticket.guests}", "", 324)
            self._rule(358)
        if Section.SEPARATOR in sections:
            self._center(">> SETTLED <<", 383, 37, bold=True)

        item_y = 416
        if Section.ITEMS in sections:
            for index, item in enumerate(self._data.items):
                y = item_y + index * 31
                self._left(f"{item.quantity:g}  {item.name}", y, 27)
                self._right(f"${item.total:.2f}", y, 27)

        row_extra = max(0, len(self._data.items) - 2) * 31
        summary_y = 488 + row_extra
        if Section.SUMMARY in sections:
            self._amount("SUBTOTAL:", self._data.subtotal, summary_y)
            self._amount("Tax:", self._data.vat, summary_y + 32)
            self._rule(summary_y + 55)
            self._amount("TOTAL:", self._data.total, summary_y + 78, total=True)
        if Section.PAYMENT in sections:
            payment_y = summary_y + 152
            self._amount("Cash Tendered:", self._ticket.cash_tendered, payment_y)
            self._rule(payment_y + 38)
            self._amount("CHANGE:", self._ticket.change, payment_y + 62)
        if Section.FOOTER in sections:
            footer_y = summary_y + 252
            self._center(f">> Ticket #: {self._ticket.ticket_number} <<", footer_y, 35)
            self._center(f"Created: {self._ticket.created_at}", footer_y + 49, 25)
            self._center(f"SETTLED: {self._ticket.settled_at}", footer_y + 77, 25)
            self._center("THANK YOU!", footer_y + 145, 31)
            self._canvas._ensure_height(self._at(footer_y + 190))

        self._canvas.crop_white_borders()
        self._canvas.pad_top(self._at(45))
        self._canvas.pad_bottom(self._at(45))

    def _at(self, value: int) -> int:
        return round(value * self._scale)

    def _size(self, value: int, text: str, max_width: int | None = None) -> int:
        width = (
            self._at(self._CONTENT_RIGHT - self._CONTENT_LEFT)
            if max_width is None
            else self._at(max_width)
        )
        return self._canvas.fit_font_size(text, self._at(value), max_width=width)

    def _center(self, text: str, y: int, size: int, *, bold: bool = False) -> None:
        self._canvas.y = self._at(y)
        self._canvas.text(text, x_factor=2, font_size=self._size(size, text), bold=bold)

    def _left(self, text: str, y: int, size: int, *, bold: bool = False) -> None:
        self._canvas.y = self._at(y)
        self._canvas.text_at(
            text,
            x=self._at(self._CONTENT_LEFT),
            font_size=self._size(size, text),
            direction="ltr",
            bold=bold,
        )

    def _right(
        self, text: str, y: int, size: int, *, right: int = _CONTENT_RIGHT, bold: bool = False
    ) -> None:
        self._canvas.y = self._at(y)
        self._canvas.text_right(
            text,
            font_size=self._size(size, text),
            pad=self._at(self._REFERENCE_WIDTH - right),
            bold=bold,
        )

    def _row(self, left: str, right: str, y: int) -> None:
        self._left(left, y, 27)
        if right:
            self._right(right, y, 27)

    def _paired_bold(
        self, left_label: str, left_value: str, right_label: str, right_value: str, *, y: int
    ) -> None:
        self._left(f"{left_label} {left_value}", y, 28, bold=True)
        self._right(f"{right_label} {right_value}", y, 28, bold=True)

    def _amount(self, label: str, value: float, y: int, *, total: bool = False) -> None:
        size = 40 if total else 27
        self._left(label, y, size, bold=total)
        self._right(f"${value:.2f}", y, size, bold=total)

    def _rule(self, y: int) -> None:
        self._canvas.y = self._at(y)
        self._canvas.rule(font_size=self._at(24), pad=self._at(self._CONTENT_LEFT))
