"""Seed and typeset the itemized seats of an unpaid restaurant check."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

from .layout import Section

if TYPE_CHECKING:
    from .canvas import Canvas
    from .config import ReceiptConfig
    from .layout import Layout
    from .models import ReceiptData

_CENT = Decimal("0.01")

_MERCHANTS = (
    ("The Willow Table", "שולחן הערבה", 417, "Orchard Lane", "סמטת הפרדס"),
    ("Clover Yard Kitchen", "מטבח חצר התלתן", 24, "Clover Walk", "שביל התלתן"),
    ("Juniper Gate Cafe", "קפה שער הערער", 86, "Juniper Row", "רחוב הערער"),
)
_SERVERS = (
    ("Morgan", "מורגן"),
    ("Robin", "רובין"),
    ("Eden", "עדן"),
)
_MENU = (
    ("Iced Tea", "תה קר", 250, False),
    ("Garden Flatbread", "מאפה ירקות", 1200, True),
    ("Side Salad", "סלט קטן", 500, False),
    ("Lemon Soda", "סודה לימון", 275, False),
    ("Grilled Sandwich", "כריך קלוי", 900, True),
    ("Mushroom Melt", "כריך פטריות", 1025, True),
    ("Sparkling Water", "מים מוגזים", 225, False),
    ("Tomato Soup", "מרק עגבניות", 625, False),
    ("Crispy Potatoes", "תפוחי אדמה פריכים", 475, False),
)


def build_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Create a fictional check with cent-accurate tax calculated per seat."""
    from .models import (
        GratuitySuggestion,
        ItemModifier,
        LineItem,
        ReceiptData,
        SplitSeat,
        SplitSeatDetails,
    )

    hebrew = config.language == "hebrew"
    language_index = int(hebrew)
    merchant_rng = random.Random(f"{seed}:split-seat:merchant")
    count_rng = random.Random(f"{seed}:split-seat:item-count")
    seat_rng = random.Random(f"{seed}:split-seat:seat-count")
    basket_rng = random.Random(f"{seed}:split-seat:basket")
    transaction_rng = random.Random(f"{seed}:split-seat:transaction")
    clock_rng = random.Random(f"{seed}:split-seat:clock")

    merchant = merchant_rng.choice(_MERCHANTS)
    address = f"{merchant[2]} {merchant[3 + language_index]}"
    city = "ברוקפילד, ניו יורק 10012" if hebrew else "Brookfield, NY 10012"
    item_count = count_rng.randint(config.min_items, config.max_items)
    seat_count = min(item_count, seat_rng.choices((2, 3, 4), weights=(8, 3, 1))[0])
    items = []
    line_totals = []
    for index in range(item_count):
        product_index = basket_rng.randrange(len(_MENU))
        product = _MENU[product_index]
        price = Decimal(product[2]) / 100
        modifier_rng = random.Random(f"{seed}:split-seat:modifier:{index}")
        extra_cheese = product[3] and modifier_rng.randrange(3) == 0
        modifiers = (
            (ItemModifier(name="תוספת גבינה" if hebrew else "Extra Cheese", total=1.0),)
            if extra_cheese
            else ()
        )
        items.append(
            LineItem(
                code=f"{product_index + 1:04d}",
                name=product[language_index],
                quantity=1,
                unit_price=float(price),
                total=float(price),
                weighed=False,
                modifiers=modifiers,
            )
        )
        line_totals.append(price + int(extra_cheese))

    rows_per_seat, remainder = divmod(item_count, seat_count)
    tax_rate = Decimal(str(config.vat_rate))
    subtotal = sum(line_totals, Decimal(0))
    total_tax = Decimal(0)
    seats = []
    offset = 0
    for index in range(seat_count):
        rows = rows_per_seat + int(index < remainder)
        seat_subtotal = sum(line_totals[offset : offset + rows], Decimal(0))
        tax = (seat_subtotal * tax_rate).quantize(_CENT, rounding=ROUND_HALF_UP)
        seats.append(
            SplitSeat(
                number=index + 1,
                item_count=rows,
                subtotal=float(seat_subtotal),
                tax=float(tax),
                total=float(seat_subtotal + tax),
            )
        )
        total_tax += tax
        offset += rows

    stamp = datetime(2025, 1, 1, 11) + timedelta(
        days=clock_rng.randrange(730), minutes=clock_rng.randrange(660)
    )
    total = subtotal + total_tax
    tips = [
        (rate, (subtotal * rate / 100).quantize(_CENT, rounding=ROUND_HALF_UP))
        for rate in (18, 20, 22)
    ]
    return ReceiptData(
        store=merchant[language_index],
        date=stamp.strftime("%m/%d/%Y"),
        receipt_id=f"{transaction_rng.randrange(10000, 100000)}",
        branch="",
        checkout="",
        phone=f"(212) 555-01{merchant_rng.randrange(100):02d}",
        fax="",
        address=f"{address}\n{city}",
        email="",
        domain="",
        items=tuple(items),
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(total_tax),
        total=float(total),
        barcode="",
        time=stamp.strftime("%I:%M %p"),
        split_seat=SplitSeatDetails(
            server=transaction_rng.choice(_SERVERS)[language_index],
            table=f"{transaction_rng.randrange(1, 31)}/{transaction_rng.randrange(1, 3)}",
            seats=tuple(seats),
            suggested_gratuity=tuple(
                GratuitySuggestion(rate=rate, tip=float(tip), total=float(total + tip))
                for rate, tip in tips
            ),
        ),
    )


class SplitSeatRenderer:
    """Draw long asterisk rules and retain separate seat and check totals."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Set receipt geometry and locale."""
        if data.split_seat is None:
            raise ValueError("a split-seat layout needs seat details")
        self._data = data
        self._details = data.split_seat
        self._canvas = canvas
        self._sections = layout.sections
        self._rtl = canvas.direction == "rtl"
        self._scale = layout.width / 500
        self._body = min(layout.text_size, self._px(25))
        self._step = max(self._px(24), self._body + self._px(4))
        self._margin = self._px(38)

    def render(self) -> None:
        """Draw merchant, transaction, seat blocks, balance, and gratuity."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._transaction,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.FOOTER: self._footer,
        }
        for section in self._sections:
            if handler := handlers.get(section):
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(self._px(28))
        self._canvas.pad_bottom(self._px(56))

    def _store(self) -> None:
        data = self._data
        for text in (data.store, *data.address.splitlines()):
            self._center(text)
            self._canvas.y += self._step
        self._center(data.phone, direction="ltr")
        self._canvas.y += self._step + self._px(22)

    def _transaction(self) -> None:
        data = self._data
        self._row(self._label("Server: ", "שרת/ית: ") + self._details.server, data.date)
        self._row(self._label("Table ", "שולחן ") + self._details.table, data.time or "")
        guest_count = len(self._details.seats)
        self._row(self._label("Guests: ", "סועדים: ") + str(guest_count), data.receipt_id)
        self._canvas.y += self._px(27)

    def _items(self) -> None:
        subtotal = self._label("Subtotal", "סכום ביניים")
        tax = self._label("Tax", "מס")
        total = self._label("Total", "סה״כ")
        offset = 0
        for seat in self._details.seats:
            self._row(self._label("Seat ", "מושב ") + str(seat.number), "")
            self._canvas.rule(char="*", font_size=self._px(16), pad=self._margin - self._px(2))
            self._canvas.y += self._px(19)
            for item in self._data.items[offset : offset + seat.item_count]:
                self._row(item.name, f"{item.total:.2f}")
                for modifier in item.modifiers:
                    self._row(modifier.name, f"{modifier.total or 0:.2f}", indent=18)
            offset += seat.item_count
            self._canvas.y += self._px(10)
            self._row(subtotal, f"{seat.subtotal:.2f}", inner=True)
            self._row(tax, f"{seat.tax:.2f}", inner=True)
            self._row(total, f"{seat.total:.2f}", inner=True)
            self._canvas.y += self._px(31)

    def _summary(self) -> None:
        data = self._data
        self._row(self._label("Subtotal", "סכום ביניים"), f"{data.subtotal:.2f}")
        self._row(self._label("Tax", "מס"), f"{data.vat:.2f}")
        self._canvas.y += self._px(18)
        self._row(self._label("Total", "סה״כ"), f"{data.total:.2f}")
        self._canvas.y += self._px(26)
        self._row(self._label("Balance Due", "יתרה לתשלום"), f"{data.total:.2f}", bold=True)
        self._canvas.y += self._px(34)

    def _footer(self) -> None:
        self._center(self._label("Thank you for dining with us!", "תודה שסעדתם אצלנו!"))
        self._canvas.y += self._step
        self._center(self._label("SUGGESTED GRATUITY:", "תשר מוצע:"))
        self._canvas.y += self._step
        self._center(
            "  |  ".join(
                f"{suggestion.rate}% {suggestion.tip:.2f}"
                for suggestion in self._details.suggested_gratuity
            ),
            direction="ltr",
        )

    def _px(self, value: int) -> int:
        return max(1, round(self._scale * value))

    def _label(self, english: str, hebrew: str) -> str:
        return hebrew if self._rtl else english

    def _center(self, text: str, *, direction: str | None = None) -> None:
        canvas = self._canvas
        size = canvas.fit_font_size(text, self._body, max_width=canvas.width - 2 * self._margin)
        canvas.text(text, x_factor=2, font_size=size, direction=direction)

    def _row(
        self, label: str, value: str, *, indent: int = 0, inner: bool = False, bold: bool = False
    ) -> None:
        canvas = self._canvas
        size = self._body + (self._px(5) if bold else 0)
        left = self._margin + (self._px(indent) if indent else 0)
        end = self._px(225) if inner else canvas.width - self._px(118)
        label_size = canvas.fit_font_size(label, size, max_width=end - left - self._px(4))
        if self._rtl == inner:
            canvas.text_at(
                label, x=left if not inner else canvas.width - end, font_size=label_size, bold=bold
            )
        else:
            pad = canvas.width - end if inner else left
            canvas.text_right(label, pad=pad, font_size=label_size, bold=bold)
        if value:
            value_size = canvas.fit_font_size(value, size, max_width=self._px(109))
            if self._rtl:
                canvas.text_at(
                    value, x=self._margin, font_size=value_size, direction="ltr", bold=bold
                )
            else:
                canvas.text_right(value, pad=self._margin, font_size=value_size, bold=bold)
        canvas.y += self._step + (self._px(5) if bold else 0)
