"""Typeset the measured English fuel and pump receipt."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from ..layout import Layout, Section
from ..models import ReceiptData
from ..rendering.canvas import Canvas

# Geometry measured from the reference, expressed as fractions of paper width.
_CELL = 0.0334
_PITCH = 0.0693
_LEFT = 0.195
_TOP = 0.10
_BOTTOM = 0.085
_MONEY_CELLS = 4.0
_SUPERSAMPLE = 2


class FuelRenderer:
    """Render the pump block, card authorization, and loyalty footer."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the fuel data and derive the measured grid for this width."""
        if data.fuel is None:
            raise ValueError("a fuel layout needs pump and card details")
        self._data = data
        self._fuel = data.fuel
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._cell = _CELL * self._width
        self._pitch = _PITCH * self._width
        self._left = _LEFT * self._width
        self._money_col = (self._width - _MONEY_CELLS * self._cell - self._left) / self._cell
        self._size = layout.text_size
        self._y = 0.0

    def render(self) -> None:
        """Draw the selected sections and restore the cut paper margins."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.DATE: self._date,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * _TOP))
        self._canvas.pad_bottom(round(self._width * _BOTTOM))

    def _row(self, segments: list[tuple[str, float, str, float | None]], *, gap: float) -> None:
        """Draw one row of text segments below the previous row."""
        self._y += gap * self._pitch
        for text, col, align, end_col in segments:
            self._text(text, col=col, align=align, end_col=end_col)

    def _text(
        self,
        text: str,
        *,
        col: float = 0.0,
        align: str = "left",
        end_col: float | None = None,
    ) -> None:
        """Stamp a fitted line on the measured character grid."""
        font = ImageFont.truetype(str(self._canvas.font_path), self._size * _SUPERSAMPLE)
        left, top, right, bottom = font.getbbox(text, stroke_width=1)
        if right <= left or bottom <= top:
            return
        mask = Image.new("L", (right - left, bottom - top), 0)
        ImageDraw.Draw(mask).text((-left, -top), text, fill=255, font=font, stroke_width=1)
        mask = mask.resize(
            (max(1, round(mask.width / _SUPERSAMPLE)), max(1, round(mask.height / _SUPERSAMPLE))),
            Image.Resampling.LANCZOS,
        )
        if align == "right" and end_col is not None:
            x = self._left + end_col * self._cell - mask.width
        elif align == "center" and end_col is not None:
            x = self._left + (col + end_col) / 2 * self._cell - mask.width / 2
        else:
            x = self._left + col * self._cell
        y = round(self._y)
        self._canvas._ensure_height(y + mask.height + 1)
        self._canvas.image.paste(self._canvas.ink, (round(x), y), mask)

    def _right(self, label: str, value: str, *, gap: float) -> None:
        """Print a label at the margin and a value in the price column."""
        self._row(
            [(label, 0.0, "left", None), (value, 0.0, "right", self._money_col)],
            gap=gap,
        )

    def _store(self) -> None:
        self._row(
            [
                (self._data.store.upper(), 0.0, "left", None),
                (self._fuel.store_number, 0.0, "right", 17.4),
            ],
            gap=0.0,
        )
        self._row(
            [
                (self._fuel.city, 0.0, "left", None),
                (self._fuel.region, 11.6, "left", None),
                (self._fuel.postal, 15.8, "left", None),
            ],
            gap=1.0,
        )

    def _details(self) -> None:
        self._row([(f"TRAN#: {self._data.receipt_id}", 0.0, "left", None)], gap=1.0)

    def _date(self) -> None:
        month, day, year = self._data.date.split("/")
        time = self._data.time or ""
        if time:
            hour, minute = (int(part) for part in time.split(":")[:2])
            time = f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
        self._row(
            [
                (f"{int(month)}/{int(day)}/{year}", 0.0, "left", None),
                (time, 11.6, "left", None),
            ],
            gap=1.0,
        )

    def _items(self) -> None:
        self._row(
            [("Pump", 0.0, "left", None), (self._fuel.pump, 6.4, "left", None)],
            gap=3.1,
        )
        self._row([(self._fuel.grade, 0.0, "left", None)], gap=1.0)
        volume = f"{self._fuel.gallons:.3f} @ ${self._fuel.price_per_gallon:.3f}/GAL"
        self._row([(volume, 1.2, "left", None)], gap=1.0)

    def _summary(self) -> None:
        self._right("GAS TOTAL", f"${self._data.subtotal:.2f}", gap=1.0)
        self._right("TAX", f"${self._data.vat:.2f}", gap=1.93)
        self._right("TOTAL", f"${self._data.total:.2f}", gap=1.0)

    def _payment(self) -> None:
        self._row(
            [
                (
                    f"{self._data.store.upper()} {self._data.payment_method or ''}".strip(),
                    0,
                    "left",
                    None,
                )
            ],
            gap=1.9,
        )
        masked = f"{'X' * 12}{self._fuel.card_last_four}"
        for text in (
            "Card Num :",
            masked,
            f"TERM: {self._fuel.terminal}",
            f"TRANS TYPE: {self._fuel.trans_type}",
            f"APPR#: {self._fuel.approval}",
            f"ENTRY METHOD: {self._fuel.entry_method}",
        ):
            self._row([(text, 0.0, "left", None)], gap=0.92)

    def _footer(self) -> None:
        self._row([("Fuel Rewards", 2.0, "center", 21.0)], gap=1.85)
        self._row([(f"Points Earned: {self._fuel.points_earned}", 2.0, "left", None)], gap=0.78)
        self._row([(f"New Balance: {self._fuel.points_balance}", 2.0, "left", None)], gap=0.78)
        self._row([(self._data.domain, 0.5, "left", None)], gap=1.8)
